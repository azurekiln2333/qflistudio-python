#include "toolchain_common.h"
#include "sha256.h"
#include <algorithm>
#include <array>
#include <cerrno>
#include <chrono>
#include <csignal>
#include <climits>
#include <cstring>
#include <fcntl.h>
#include <memory>
#include <poll.h>
#include <string>
#include <sys/wait.h>
#include <unistd.h>

namespace qfli {
namespace {
constexpr std::size_t kRetained=131072;
constexpr std::size_t kChunk=4096;
constexpr std::size_t kTransport=1048576;
constexpr std::size_t kLine=65536;
constexpr std::size_t kEvents=8192;
// Text frames keep room for the artifact plus one terminal.
constexpr std::size_t kReservedFrames=4;
constexpr std::size_t kReservedBytes=32768;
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
        const auto line=frame(event,fields);
        if(sequence_>=kEvents || line.size()>kLine || line.size()>kTransport-transport_)
            throw Failure("output_limit","Protocol transport limit reached");
        write_all(STDOUT_FILENO,line.data(),line.size());
        transport_+=line.size();++sequence_;
        if(event=="done" || event=="error") terminal_=true;
    }
    // Exact bytes are cheap to build; every emission rechecks them.
    std::string frame(const std::string& event,const std::string& fields) const {
        return "{\"protocol\":\"qfli-toolchain/1\",\"sessionId\":"+json_quote(session_)+
            ",\"seq\":"+std::to_string(sequence_+1)+",\"event\":"+json_quote(event)+fields+"}\n";
    }
    bool room(const std::string& line) const {
        // A text frame leaves room for the program's single terminal line. The
        // artifact is small and also covered by the reserved bytes.
        return sequence_+kReservedFrames<kEvents && line.size()<=kLine &&
            line.size()+kReservedBytes<=kTransport-transport_;
    }
    // Accepts only bytes this driver will emit: the budget counts accepted text,
    // and accepted text always reaches a frame before the terminal is written.
    bool append_text(std::string& pending,const std::string& character) {
        if(retained_+character.size()>kRetained) {truncated_=true;return false;}
        pending+=character;retained_+=character.size();
        return true;
    }
    // Returns false once text stopped; the program itself keeps running.
    bool text(const char* kind,std::string& pending) {
        if(pending.empty()) return true;
        if(!room(frame(kind,",\"text\":"+json_quote(pending)))) {
            // Sizing above makes this unreachable. Should it happen, the bytes are
            // never emitted, so the budget stops counting them.
            retained_-=pending.size();pending.clear();truncated_=true;return false;
        }
        emit(kind,",\"text\":"+json_quote(pending));
        pending.clear();
        return retained_<kRetained;
    }
    // A size-fitting UTF-8 prefix of the diagnostic; never invent a shorter code.
    std::string diagnostic(const std::string& message) const {
        std::string text=message;
        if(text.size()>kRetained-retained_) {
            text.resize(kRetained-retained_);
            // Trim only the bytes needed to end on a complete UTF-8 boundary.
            while(!text.empty() && !valid_utf8(text)) text.pop_back();
        }
        auto fits=[&](const std::string& candidate) {
            if(!valid_utf8(candidate)) return false;
            // Only the reserved slot has to hold the terminal; text already stopped.
            const auto size=frame("error",",\"text\":"+json_quote(candidate)).size();
            return size<=kLine && size+transport_<=kTransport;
        };
        while(!text.empty() && !fits(text)) {
            // Trim one complete UTF-8 sequence per step, never half of one.
            std::size_t width=1;
            while(width<text.size() && width<4 &&
                (static_cast<unsigned char>(text[text.size()-width])&0xc0)==0x80) ++width;
            text.resize(text.size()-width);
        }
        return text;
    }
    void terminal(int code,const std::string& error_code={},const std::string& message={}) {
        const std::size_t original=message.size();
        if(!error_code.empty()) message_=diagnostic(message);
        if(message_.size()<original) truncated_=true;
        retained_+=message_.size();
        auto fields=",\"exitCode\":"+std::to_string(code)+",\"outputTruncated\":"+
            (truncated_?"true":"false");
        if(!error_code.empty()) fields=",\"code\":"+json_quote(error_code)+
            ",\"text\":"+json_quote(message_)+fields;
        // The reservation above guarantees this last line fits its own limits.
        emit(error_code.empty()?"done":"error",fields);
    }
    // A worker-side dropped tail still marks the terminal as truncated.
    void truncated() {truncated_=true;}
private:
    std::string session_,message_;
    std::size_t sequence_=0,transport_=0,retained_=0;
    bool truncated_=false,terminal_=false;
};
class Utf8Stream {
public:
    Utf8Stream(Events& events,const char* kind):events_(events),kind_(kind) {}
    // Bytes past the retained budget are not decoded; the program keeps running.
    void bytes(const unsigned char* data,std::size_t size) {
        for(std::size_t i=0;i<size && !full_;++i) feed(data[i]);
    }
    void finish() {
        if(full_) return;
        // An unfinished multi-byte prefix becomes exactly one replacement.
        if(!sequence_.empty()) {put("\xef\xbf\xbd");sequence_.clear();}
        stream();
    }
private:
    Events& events_;
    const char* kind_;
    std::string sequence_,chunk_;
    unsigned expected_=0;
    bool full_=false;
    void put(const std::string& cp) {
        // Flush first when this character would overflow the frame, so every text
        // frame stays within one chunk's worth of encoded bytes.
        if(chunk_.size()+cp.size()>kChunk) stream();
        if(full_) return;
        if(!events_.append_text(chunk_,cp)) {
            // Emit the accepted bytes before stopping, so the budget never counts
            // text that no frame carries.
            stream();full_=true;return;
        }
    }
    void stream() {
        if(chunk_.empty()) return;
        if(!events_.text(kind_,chunk_)) full_=true;
    }
    void feed(unsigned char c) {
        if(sequence_.empty()) {
            if(c<0x80) put(std::string(1,static_cast<char>(c)));
            else if(c>=0xc2 && c<=0xf4) {
                expected_=c<0xe0?2:(c<0xf0?3:4);
                sequence_+=static_cast<char>(c);
            } else put("\xef\xbf\xbd");
            return;
        }
        // Overlong, surrogate and out-of-range lead bytes reject on every check.
        const auto first=static_cast<unsigned char>(sequence_[0]);
        if(c<0x80 || c>0xbf || (sequence_.size()==1 &&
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
    // A stdin error is reported only after the accepted envelope exists.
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
        // The report, not the process status, names a Python-level exit.
        try {write_all(result.write_end.get(),&status,sizeof(status));} catch(...) {_exit(125);}
        _exit(0);
    }
    Child child(pid);
    out.write_end.reset();err.write_end.reset();result.write_end.reset();
    nonblocking(out.read_end.get());nonblocking(err.read_end.get());nonblocking(result.read_end.get());
    Utf8Stream stdout_stream(events,"stdout"),stderr_stream(events,"stderr");
    std::array<unsigned char,sizeof(WorkerStatus)> report{};
    std::size_t report_size=0;
    int wait_status=0;
    bool exited=false,stopped=false,expired=false;
    // The report names the VM's own status even for a Python exception.
    WorkerStatus status{};
    auto drain_deadline=deadline;
    while(out.read_end.get()>=0 || err.read_end.get()>=0 || result.read_end.get()>=0 || !exited) {
        const auto now=Clock::now();
        if(!stopped && now>=deadline) {
            expired=true;stopped=true;child.stop();
            drain_deadline=now+std::chrono::seconds(2);
        }
        // Bytes written before the stop are still framed; a killed worker's
        // own status is rejected below rather than reported as a result.
        if(stopped && now>=drain_deadline) {
            out.read_end.reset();err.read_end.reset();result.read_end.reset();
            break;
        }
        std::array<pollfd,3> fds{{{out.read_end.get(),POLLIN,0},
            {err.read_end.get(),POLLIN,0},{result.read_end.get(),POLLIN,0}}};
        const int rc=poll(fds.data(),fds.size(),20);
        if(rc<0 && errno==EINTR) continue;
        if(rc<0) throw Failure("internal","Cannot poll runtime output");
        for(std::size_t i=0;i<fds.size();++i) {
            // Every descriptor is drained even after a stream stops emitting, so
            // a truncating writer cannot block on a full pipe.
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
            } else if(i==0) {
                stdout_stream.bytes(bytes,static_cast<std::size_t>(count));
            } else if(i==1) {
                stderr_stream.bytes(bytes,static_cast<std::size_t>(count));
            } else {
                if(static_cast<std::size_t>(count)>report.size()-report_size)
                    throw Failure("protocol_error","Invalid private worker result size");
                std::memcpy(report.data()+report_size,bytes,static_cast<std::size_t>(count));
                report_size+=static_cast<std::size_t>(count);
            }
        }
        if(!exited) exited=child.poll(wait_status);
    }
    if(!exited || WIFSIGNALED(wait_status) || !WIFEXITED(wait_status) ||
        report_size!=sizeof(WorkerStatus)) {
        // The stop above kills the worker, so its exit is not a program status.
        if(expired) throw Failure("timeout","Runtime deadline exceeded",124);
        throw Failure("run_failed","Runtime worker exited without a complete result");
    }
    if(expired) throw Failure("timeout","Runtime deadline exceeded",124);
    // Every descriptor reached EOF, so any pending text frame can still be sent.
    stdout_stream.finish();stderr_stream.finish();
    std::memcpy(&status,report.data(),sizeof(status));
    if(status.transport_failed)
        throw Failure("protocol_error","Worker could not deliver every program byte");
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
[[noreturn]] void finish(Events& events,int code,const std::string& error_code={},
    const std::string& message={}) {
    try {events.terminal(code,error_code,message);}
    catch(const Failure&) {
        // The reservation makes this unreachable; never invent a second terminal.
    }
    exit(code);
}
[[noreturn]] void untrusted() {
    // The envelope is untrusted: never reflect paths, JSON or supplied identity.
    static const char message[]="qfli-python: invalid request envelope\n";
    try {write_all(STDERR_FILENO,message,sizeof(message)-1);} catch(...) {}
    exit(2);
}
void run(int argc,char** argv) {
    if(argc!=3 || std::strcmp(argv[1],"--qfli-request")!=0)
        throw Failure("bad_request","Usage: libqfli_toolchain.so --qfli-request <request.json>");
    const auto started=Clock::now();
    const auto bytes=read_request(argv[2]);
    // A body with invalid JSON syntax has no accepted envelope and no session.
    Json json;
    try {json=parse_json(bytes);} catch(const JsonError&) {untrusted();}
    Request envelope;
    try {envelope=validate_envelope(json);} catch(const JsonError&) {untrusted();}
    // A failed accepted frame leaves no session, so it reports only a status.
    std::unique_ptr<Events> scope;
    try {scope=std::make_unique<Events>(envelope);} catch(const std::exception&) {exit(1);}
    Events& events=*scope;
    try {
        auto request=validate_request(json);
        const auto code=execute(request,events,started+std::chrono::milliseconds(request.timeout_ms));
        finish(events,code);
    } catch(const JsonError&) {
        finish(events,1,"bad_request","Request fields violate the closed schema");
    } catch(const Failure& failure) {
        finish(events,failure.exit_code,failure.code,failure.what());
    } catch(const std::exception&) {
        finish(events,1,"internal","Unexpected driver failure");
    }
}
}  // namespace
}  // namespace qfli

int main(int argc,char** argv) {
    using namespace qfli;
    std::signal(SIGPIPE,SIG_IGN);
    try {run(argc,argv);} catch(const std::exception&) {untrusted();}
}
