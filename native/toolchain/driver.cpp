#include "toolchain_common.h"
#include "sha256.h"
#include <algorithm>
#include <array>
#include <cerrno>
#include <csignal>
#include <climits>
#include <cstring>
#include <fcntl.h>
#include <iostream>
#include <poll.h>
#include <sys/wait.h>
#include <unistd.h>

namespace qfli {
namespace {
constexpr std::size_t kRetained=131072;
constexpr std::size_t kChunk=4096;
constexpr std::size_t kTransport=1048576;
constexpr std::size_t kEvents=8192;
constexpr unsigned char kMpyVersion=6;
constexpr unsigned char kMpyFeatureByteWithoutNative=0;
static_assert(CHAR_BIT==8,"MicroPython bytecode headers use 8-bit bytes");
static_assert(sizeof(void*)==8,"Toolchain packages only 64-bit MicroPython runtimes");
// native/port/mpconfigport.h uses pointer-width mp_int_t and leaves
// MICROPY_OBJ_REPR at upstream default A; smallint.h therefore pins W-1 bits.
constexpr unsigned char kMpySmallIntBits=63;
static_assert(sizeof(void*)*CHAR_BIT-1==kMpySmallIntBits,
    "Pinned MicroPython MP_SMALL_INT_BITS must match the 64-bit port");
class Events {
public:
    explicit Events(const Request& r):session_(r.session) {
        emit("accepted",",\"lease\":"+r.lease_json);
    }
    void emit(const std::string& event,const std::string& fields) {
        if(terminal_) throw Failure("protocol_error","Attempted post-terminal output");
        const auto line="{\"protocol\":\"qfli-toolchain/1\",\"sessionId\":"+json_quote(session_)+
            ",\"seq\":"+std::to_string(sequence_+1)+",\"event\":"+json_quote(event)+fields+"}\n";
        if(line.size()>65536 || line.size()>kTransport-transport_ || sequence_>=kEvents)
            throw Failure("output_limit","Protocol transport limit reached");
        write_all(STDOUT_FILENO,line.data(),line.size());
        transport_+=line.size();++sequence_;
        if(event=="done" || event=="error") terminal_=true;
    }
    bool append_text(std::string& pending,const std::string& character) {
        if(dropping_) return false;
        if(character.size()>kRetained-retained_) {truncated_=true;dropping_=true;return false;}
        pending+=character;retained_+=character.size();
        return true;
    }
    void text(const char* kind,std::string& pending) {
        if(pending.empty()) return;
        // Reserve room for the artifact and exactly one terminal; never drop them.
        if(sequence_>=kEvents-3 || transport_+pending.size()*6+1024>kTransport-4096) {
            pending.clear();truncated_=true;dropping_=true;limit_=true;return;
        }
        emit(kind,",\"text\":"+json_quote(pending));pending.clear();
    }
    void terminal(int code,const std::string& error_code={},const std::string& message={}) {
        std::string diagnostic=message;
        if(diagnostic.size()>kRetained-retained_) {
            diagnostic.resize(kRetained-retained_);
            while(!valid_utf8(diagnostic) && !diagnostic.empty()) diagnostic.pop_back();
            truncated_=true;
        }
        retained_+=diagnostic.size();
        const auto fields=",\"exitCode\":"+std::to_string(code)+",\"outputTruncated\":"+
            ((truncated_)?"true":"false");
        if(error_code.empty()) emit("done",fields);
        else emit("error",",\"code\":"+json_quote(error_code)+",\"text\":"+json_quote(diagnostic)+fields);
    }
    void truncated() {truncated_=true;}
    bool limit() const {return limit_;}
private:
    std::string session_;
    std::size_t sequence_=0,transport_=0,retained_=0;
    bool truncated_=false,dropping_=false,terminal_=false,limit_=false;
};
class Utf8Stream {
public:
    Utf8Stream(Events& events,const char* kind):events_(events),kind_(kind) {}
    void bytes(const unsigned char* data,std::size_t size) {
        for(std::size_t i=0;i<size;++i) feed(data[i]);
        flush();
    }
    void finish() {
        if(!sequence_.empty()) {put("\xef\xbf\xbd");sequence_.clear();}
        flush();
    }
private:
    Events& events_;
    const char* kind_;
    std::string sequence_,chunk_;
    unsigned expected_=0;
    void put(const std::string& cp) {
        if(chunk_.size()+cp.size()>kChunk) flush();
        events_.append_text(chunk_,cp);
    }
    void flush() {events_.text(kind_,chunk_);}
    void feed(unsigned char c) {
        if(sequence_.empty()) {
            if(c<0x80) put(std::string(1,static_cast<char>(c)));
            else if(c>=0xc2 && c<=0xf4) {
                expected_=c<0xe0?2:(c<0xf0?3:4);
                sequence_+=static_cast<char>(c);
            } else put("\xef\xbf\xbd");
            return;
        }
        const auto first=static_cast<unsigned char>(sequence_[0]);
        const bool second=sequence_.size()==1;
        if(c<0x80 || c>0xbf || (second &&
            ((first==0xe0 && c<0xa0) || (first==0xed && c>0x9f) ||
             (first==0xf0 && c<0x90) || (first==0xf4 && c>0x8f)))) {
            put("\xef\xbf\xbd");sequence_.clear();feed(c);return;
        }
        sequence_+=static_cast<char>(c);
        if(sequence_.size()==expected_) {put(sequence_);sequence_.clear();}
    }
};
struct Pipes {
    Fd read_end,write_end;
    Pipes() {
        int descriptors[2];
        if(pipe(descriptors)<0) throw Failure("internal","Cannot create worker pipe");
        read_end.reset(descriptors[0]);write_end.reset(descriptors[1]);
        if(fcntl(read_end.get(),F_SETFD,FD_CLOEXEC)<0 ||
           fcntl(write_end.get(),F_SETFD,FD_CLOEXEC)<0)
            throw Failure("internal","Cannot protect worker pipe");
    }
};
struct WorkerStatus {int exit_code;int truncated;int transport_failed;};
class Child {
public:
    explicit Child(pid_t pid):pid_(pid) {}
    ~Child() {
        if(pid_>0) {kill(pid_,SIGKILL);int status;while(waitpid(pid_,&status,0)<0 && errno==EINTR) {}}
    }
    bool poll(int& status) {
        if(pid_<=0) return true;
        const auto result=waitpid(pid_,&status,WNOHANG);
        if(result==pid_) {pid_=-1;return true;}
        if(result<0 && errno!=EINTR) throw Failure("internal","Cannot reap runtime worker");
        return false;
    }
    void stop() {if(pid_>0) kill(pid_,SIGKILL);}
private:
    pid_t pid_;
};
struct Artifact {
    Fd fd;
    int directory;
    bool keep=false;
    explicit Artifact(int directory,bool compile):directory(directory) {
        if(!compile) return;
        fd.reset(openat(directory,"program.mpy",O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600));
        if(fd.get()<0) throw Failure("compile_failed","Cannot create a fresh program.mpy");
    }
    ~Artifact() {
        if(fd.get()<0 || keep) return;
        struct stat opened{},named{};
        if(fstat(fd.get(),&opened)==0 && fstatat(directory,"program.mpy",&named,AT_SYMLINK_NOFOLLOW)==0 &&
           opened.st_dev==named.st_dev && opened.st_ino==named.st_ino)
            unlinkat(directory,"program.mpy",0);
    }
    std::string descriptor() {
        struct stat opened{},named{};
        if(fstat(fd.get(),&opened)<0 || fstatat(directory,"program.mpy",&named,AT_SYMLINK_NOFOLLOW)<0 ||
            !S_ISREG(opened.st_mode) || opened.st_uid!=geteuid() || (opened.st_mode&07777)!=0600 ||
            opened.st_nlink!=1 || opened.st_dev!=named.st_dev || opened.st_ino!=named.st_ino ||
            opened.st_size<4 || static_cast<std::uint64_t>(opened.st_size)>kArtifactLimit)
            throw Failure("compile_failed","Compiled output identity is invalid");
        unsigned char header[4]{};
        std::size_t header_size=0;
        while(header_size<sizeof(header)) {
            const auto count=pread(fd.get(),header+header_size,sizeof(header)-header_size,
                static_cast<off_t>(header_size));
            if(count<0 && errno==EINTR) continue;
            if(count<=0) throw Failure("compile_failed","Compiler produced a truncated MicroPython header");
            header_size+=static_cast<std::size_t>(count);
        }
        if(header[0]!='M' || header[1]!=kMpyVersion ||
           header[2]!=kMpyFeatureByteWithoutNative || header[3]!=kMpySmallIntBits)
            throw Failure("compile_failed","Compiler produced an incompatible bytecode header");
        int synced;
        do {synced=fsync(fd.get());} while(synced<0 && errno==EINTR);
        if(synced<0) throw Failure("compile_failed","Cannot finish compiled output");
        const auto digest=sha256_fd(fd.get(),static_cast<std::uint64_t>(opened.st_size));
        struct stat completed{};
        if(fstat(fd.get(),&completed)<0 || completed.st_size!=opened.st_size ||
            completed.st_mtim.tv_sec!=opened.st_mtim.tv_sec || completed.st_mtim.tv_nsec!=opened.st_mtim.tv_nsec)
            throw Failure("compile_failed","Compiled output changed before promotion");
        return "{\"id\":\"program\",\"path\":\"program.mpy\",\"type\":\"micropython-bytecode\",\"size\":"+
            std::to_string(opened.st_size)+",\"sha256\":"+json_quote(digest)+",\"abi\":\"none\",\"runMode\":\"vm\"}";
    }
};
void nonblocking(int fd) {
    const auto flags=fcntl(fd,F_GETFL);
    if(flags<0 || fcntl(fd,F_SETFL,flags|O_NONBLOCK)<0)
        throw Failure("internal","Cannot configure worker pipe");
}
int execute(Request& request,Events& events,Deadline deadline) {
    const auto input=read_stdin(deadline);
    if(!request.stdin_present && !input.empty())
        throw Failure("bad_request","stdinPresent=false requires zero request bytes");
    // run explicitly uses request-only input; analyze/compile use none. Neither
    // policy reads project input.txt or infers input presence from byte length.
    if(request.action!="run" && !input.empty())
        throw Failure("bad_request","Analyze and compile do not accept stdin");
    if(Clock::now()>=deadline) throw Failure("timeout","Deadline expired before native launch",124);
    Artifact artifact(request.output_fd.get(),request.action=="compile");
    Pipes out,err,result;
    const auto pid=fork();
    if(pid<0) throw Failure("internal","Cannot start runtime worker");
    if(pid==0) {
        out.read_end.reset();err.read_end.reset();result.read_end.reset();
        if(dup2(out.write_end.get(),STDOUT_FILENO)<0 || dup2(err.write_end.get(),STDERR_FILENO)<0) _exit(125);
        out.write_end.reset();err.write_end.reset();
        // stdin was consumed to finite bytes. No VM/native code may steal protocol input.
        Fd empty(open("/dev/null",O_RDONLY|O_CLOEXEC));
        if(empty.get()<0 || dup2(empty.get(),STDIN_FILENO)<0) _exit(125);
        RawSink sink;
        auto native=execute_runtime(request,input,artifact.fd.get(),sink);
        WorkerStatus status{process_exit_code(native.exit_code),native.truncated,sink.failed?1:0};
        qfli_py_result_free(&native);
        try {write_all(result.write_end.get(),&status,sizeof(status));} catch(...) {_exit(125);}
        _exit(status.exit_code);
    }
    Child child(pid);
    out.write_end.reset();err.write_end.reset();result.write_end.reset();
    nonblocking(out.read_end.get());nonblocking(err.read_end.get());nonblocking(result.read_end.get());
    Utf8Stream stdout_stream(events,"stdout"),stderr_stream(events,"stderr");
    std::array<unsigned char,sizeof(WorkerStatus)> report{};
    std::size_t report_size=0;
    int wait_status=0;
    bool exited=false,expired=false;
    auto drain_deadline=deadline;
    while(out.read_end.get()>=0 || err.read_end.get()>=0 || result.read_end.get()>=0 || !exited) {
        const auto now=Clock::now();
        if(!expired && (now>=deadline || events.limit())) {
            expired=true;child.stop();drain_deadline=now+std::chrono::seconds(2);
        }
        if(expired && now>=drain_deadline) {
            out.read_end.reset();err.read_end.reset();result.read_end.reset();
            break;
        }
        std::array<pollfd,3> fds{{{out.read_end.get(),POLLIN,0},
            {err.read_end.get(),POLLIN,0},{result.read_end.get(),POLLIN,0}}};
        const int rc=poll(fds.data(),fds.size(),20);
        if(rc<0 && errno==EINTR) continue;
        if(rc<0) throw Failure("internal","Cannot poll runtime output");
        for(std::size_t i=0;i<fds.size();++i) {
            if(fds[i].fd<0 || !(fds[i].revents&(POLLIN|POLLHUP|POLLERR))) continue;
            unsigned char bytes[4096];
            // Bound each drain turn so an endless writer cannot starve deadline checks.
            const auto count=read(fds[i].fd,bytes,sizeof(bytes));
            if(count<0 && (errno==EINTR || errno==EAGAIN)) continue;
            if(count<0) throw Failure("internal","Cannot drain runtime output");
            if(count==0) {
                if(i==0) {stdout_stream.finish();out.read_end.reset();}
                else if(i==1) {stderr_stream.finish();err.read_end.reset();}
                else result.read_end.reset();
            } else if(i==0) stdout_stream.bytes(bytes,static_cast<std::size_t>(count));
            else if(i==1) stderr_stream.bytes(bytes,static_cast<std::size_t>(count));
            else {
                if(static_cast<std::size_t>(count)>report.size()-report_size)
                    throw Failure("protocol_error","Invalid private worker result size");
                std::memcpy(report.data()+report_size,bytes,static_cast<std::size_t>(count));
                report_size+=static_cast<std::size_t>(count);
            }
        }
        if(!exited) exited=child.poll(wait_status);
    }
    stdout_stream.finish();stderr_stream.finish();
    if(events.limit()) throw Failure("output_limit","Protocol event or byte limit reached");
    if(expired) throw Failure("timeout","Runtime deadline exceeded",124);
    if(!exited || !WIFEXITED(wait_status) || report_size!=sizeof(WorkerStatus))
        throw Failure("run_failed","Runtime worker exited without a complete result");
    WorkerStatus status{};std::memcpy(&status,report.data(),sizeof(status));
    if(status.exit_code<0 || status.exit_code>255 || WEXITSTATUS(wait_status)!=status.exit_code || status.transport_failed)
        throw Failure("protocol_error","Worker exit and result disagree");
    if(status.truncated) events.truncated();
    if(request.action=="compile" && status.exit_code!=0)
        throw Failure("compile_failed","MicroPython compilation failed",status.exit_code);
    if(request.action=="compile") {
        const auto descriptor=artifact.descriptor();
        events.emit("artifact",",\"artifact\":"+descriptor);
        artifact.keep=true;
    }
    return status.exit_code;
}
}  // namespace
}  // namespace qfli

int main(int argc,char** argv) {
    using namespace qfli;
    std::signal(SIGPIPE,SIG_IGN);
    // Before a trusted valid request exists there is no session identity to invent.
    try {
        if(argc!=3 || std::strcmp(argv[1],"--qfli-request")!=0)
            throw Failure("bad_request","Usage: libqfli_toolchain.so --qfli-request <request.json>");
        const auto started=Clock::now();
        const auto bytes=read_request(argv[2]);
        const auto json=parse_json(bytes);
        auto envelope=validate_envelope(json);
        Events events(envelope);
        try {
            auto request=validate_request(json);
            const auto code=execute(request,events,started+std::chrono::milliseconds(request.timeout_ms));
            events.terminal(code);return code;
        } catch(const JsonError&) {
            events.terminal(1,"bad_request","Request fields violate the closed schema");return 1;
        } catch(const Failure& failure) {
            events.terminal(failure.exit_code,failure.code,failure.what());return failure.exit_code;
        } catch(const std::exception&) {
            events.terminal(1,"internal","Unexpected driver failure");return 1;
        }
    } catch(const std::exception&) {
        // The envelope is untrusted: never reflect paths, JSON or supplied identity.
        static const char message[]="qfli-python: invalid request envelope\n";
        try {write_all(STDERR_FILENO,message,sizeof(message)-1);} catch(...) {}
        return 2;
    }
}
