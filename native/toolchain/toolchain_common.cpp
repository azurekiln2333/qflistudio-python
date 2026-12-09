#include "toolchain_common.h"
#include <algorithm>
#include <cerrno>
#include <charconv>
#include <climits>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <poll.h>
#include <set>
#include <unistd.h>

namespace qfli {
Fd::~Fd() {reset();}
Fd::Fd(Fd&& other) noexcept:fd_(other.release()) {}
Fd& Fd::operator=(Fd&& other) noexcept {if(this!=&other) reset(other.release());return *this;}
int Fd::release() {int result=fd_;fd_=-1;return result;}
void Fd::reset(int fd) {if(fd_>=0) close(fd_);fd_=fd;}
void write_all(int fd,const void* bytes,std::size_t size) {
    const auto* p=static_cast<const unsigned char*>(bytes);
    while(size) {
        const auto n=write(fd,p,size);
        if(n<0 && errno==EINTR) continue;
        if(n<=0) throw Failure("internal","Output pipe write failed");
        p+=n;size-=static_cast<std::size_t>(n);
    }
}
std::string read_bounded(int fd,std::size_t limit) {
    std::string data;
    char buffer[16384];
    for(;;) {
        const auto n=read(fd,buffer,sizeof(buffer));
        if(n<0 && errno==EINTR) continue;
        if(n<0) throw Failure("bad_request","Cannot read input file");
        if(n==0) return data;
        if(static_cast<std::size_t>(n)>limit-data.size())
            throw Failure("payload_too_large","Input exceeds the byte limit");
        data.append(buffer,static_cast<std::size_t>(n));
    }
}
std::string read_stdin(Deadline deadline) {
    std::string input;
    char buffer[16384];
    bool hung_up=false;
    for(;;) {
        const auto left=std::chrono::duration_cast<std::chrono::milliseconds>(deadline-Clock::now()).count();
        if(left<=0) throw Failure("timeout","Finite stdin did not reach EOF before the deadline",124);
        // A registered handler above EPIPE keeps a hung-up pipe readable for the
        // final buffered bytes; once it reports EOF the poll is never repeated.
        if(!hung_up) {
            pollfd p{STDIN_FILENO,POLLIN,0};
            const int rc=poll(&p,1,static_cast<int>(std::min<std::int64_t>(left,100)));
            if(rc<0 && errno==EINTR) continue;
            if(rc<0) throw Failure("bad_request","Cannot poll finite stdin");
            if(rc==0) continue;
            if(p.revents&POLLNVAL) throw Failure("bad_request","Finite stdin descriptor is invalid");
            if(!(p.revents&(POLLIN|POLLHUP|POLLERR))) continue;
            hung_up=(p.revents&POLLHUP)!=0;
        }
        const auto n=read(STDIN_FILENO,buffer,sizeof(buffer));
        if(n<0 && (errno==EINTR || errno==EAGAIN)) continue;
        // A failed read ends the finite stream; it never becomes an endless poll.
        if(n<0) return input;
        if(n==0) return input;
        if(static_cast<std::size_t>(n)>kStdinLimit-input.size())
            throw Failure("payload_too_large","Finite stdin exceeds 1048576 bytes");
        input.append(buffer,static_cast<std::size_t>(n));
    }
}
namespace {
bool clean_text(const std::string& s) {
    if(!valid_utf8(s)) return false;
    for(unsigned char c:s) if(c<0x20 || c==0x7f) return false;
    return true;
}
void keys(const Json& value,const std::set<std::string>& required,
    const std::set<std::string>& optional={}) {
    if(value.kind!=Json::Kind::object) throw JsonError("Expected a closed object");
    for(const auto& pair:value.object)
        if(!required.count(pair.first) && !optional.count(pair.first)) throw JsonError("Unknown object field");
    for(const auto& key:required) (void)value.at(key);
}
std::string text(const Json& v) {
    if(v.kind!=Json::Kind::string) throw JsonError("Expected a string");
    return v.string;
}
std::int64_t integer(const Json& v) {
    if(v.kind!=Json::Kind::number || v.number_lexeme.empty())
        throw JsonError("Expected an integer");
    const auto& token=v.number_lexeme;
    std::size_t digit=token[0]=='-'?1:0;
    if(digit==token.size()) throw JsonError("Expected an integer");
    if(token[digit]=='0') {
        if(digit+1!=token.size()) throw JsonError("Expected an integer");
    } else {
        if(token[digit]<'1' || token[digit]>'9') throw JsonError("Expected an integer");
        for(std::size_t i=digit+1;i<token.size();++i)
            if(token[i]<'0' || token[i]>'9') throw JsonError("Expected an integer");
    }
    std::int64_t value=0;
    const auto parsed=std::from_chars(token.data(),token.data()+token.size(),value);
    if(parsed.ec!=std::errc() || parsed.ptr!=token.data()+token.size())
        throw JsonError("Integer outside the supported range");
    return value;
}
bool hex(const std::string& s,std::size_t length) {
    return s.size()==length && s.find_first_not_of("0123456789abcdef")==std::string::npos;
}
bool version(const std::string& value) {
    if(value.empty() || value.size()>19 || value[0]<'1' || value[0]>'9' ||
       value.find_first_not_of("0123456789")!=std::string::npos) return false;
    return value.size()<19 || value<="9223372036854775807";
}
bool package_name(const std::string& value) {
    if(value.size()<3 || value.size()>223) return false;
    const auto letter=[](unsigned char c) {
        return (c>='A' && c<='Z') || (c>='a' && c<='z');
    };
    const auto continuation=[&](unsigned char c) {
        return letter(c) || (c>='0' && c<='9') || c=='_';
    };
    std::size_t position=0;
    std::size_t segments=0;
    for(;;) {
        if(position==value.size() || !letter(static_cast<unsigned char>(value[position]))) return false;
        ++position;
        while(position<value.size() && continuation(static_cast<unsigned char>(value[position]))) ++position;
        ++segments;
        if(position==value.size()) return segments>=2;
        if(value[position]!='.') return false;
        ++position;
    }
}
void require_envelope_keys(const Json& value) {
    if(value.kind!=Json::Kind::object) throw JsonError("Expected a request object");
    const std::set<std::string> allowed{
        "protocol","sessionId","action","language","projectRoot","entry","outputDir",
        "assetsRoot","timeoutMs","stdinPresent","argv","lease","options"};
    for(const auto& pair:value.object)
        if(!allowed.count(pair.first)) throw JsonError("Unknown request field");
    for(const auto* key:{"protocol","sessionId","lease"})
        if(value.object.find(key)==value.object.end()) throw JsonError("Missing envelope field");
}
std::pair<std::string,std::string> parent_and_name(const std::string& path) {
    if(path.empty() || path[0]!='/' || path.size()>4096 || !clean_text(path))
        throw Failure("bad_request","Expected a canonical absolute path");
    const auto pos=path.find_last_of('/');
    const std::string name=path.substr(pos+1);
    if(name.empty() || name=="." || name==".." || name.find('\\')!=std::string::npos)
        throw Failure("bad_request","Invalid request filename");
    return {pos==0?"/":path.substr(0,pos),name};
}
}
bool relative_path(const std::string& path) {
    if(path.empty() || path.size()>kEntryLimit || path[0]=='/' || !clean_text(path) ||
       path.find('\\')!=std::string::npos || path.find(':')!=std::string::npos) return false;
    std::size_t begin=0;
    do {
        const auto end=path.find('/',begin);
        const auto part=path.substr(begin,end==std::string::npos?end:end-begin);
        if(part.empty() || part=="." || part=="..") return false;
        if(end==std::string::npos) break;
        begin=end+1;
    } while(true);
    return true;
}
bool inside(const std::string& path,const std::string& root) {
    return path==root || (root=="/" && !path.empty() && path[0]=='/') ||
        (path.size()>root.size() && path.compare(0,root.size(),root)==0 && path[root.size()]=='/');
}
std::string canonical_directory(const std::string& path) {
    if(path.empty() || path.size()>4096 || path[0]!='/' || !clean_text(path))
        throw Failure("bad_request","Expected a canonical directory");
    char resolved[PATH_MAX];
    if(!realpath(path.c_str(),resolved) || path!=resolved)
        throw Failure("bad_request","Directory is absent or not canonical");
    auto fd=open_directory(path);
    return path;
}
Fd open_directory(const std::string& path) {
    if(path.empty() || path[0]!='/') throw Failure("bad_request","Expected an absolute directory");
    // Android app-private paths have search-only ancestors. Directory handles
    // are used for traversal/fstat, not listing; regular files still open for I/O.
    Fd directory(open("/",O_PATH|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC));
    if(directory.get()<0) throw Failure("bad_request","Cannot open root directory");
    if(path=="/") return directory;
    std::size_t begin=1;
    while(begin<path.size()) {
        const auto end=path.find('/',begin);
        const auto component=path.substr(begin,end==std::string::npos?end:end-begin);
        if(component.empty() || component=="." || component=="..")
            throw Failure("bad_request","Noncanonical directory component");
        Fd next(openat(directory.get(),component.c_str(),O_PATH|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC));
        if(next.get()<0) throw Failure("bad_request","Directory path follows a link or is inaccessible");
        directory=std::move(next);
        if(end==std::string::npos) break;
        begin=end+1;
    }
    return directory;
}
Fd open_relative_file(int directory,const std::string& relative,int flags) {
    if(!relative_path(relative)) throw Failure("bad_request","Invalid relative entry path");
    Fd parent(fcntl(directory,F_DUPFD_CLOEXEC,3));
    if(parent.get()<0) throw Failure("bad_request","Cannot retain project directory");
    std::size_t begin=0;
    for(;;) {
        const auto end=relative.find('/',begin);
        const auto part=relative.substr(begin,end==std::string::npos?end:end-begin);
        if(end==std::string::npos) {
            Fd file(openat(parent.get(),part.c_str(),flags|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK));
            struct stat st{};
            if(file.get()<0 || fstat(file.get(),&st)<0 || !S_ISREG(st.st_mode))
                throw Failure("bad_request","Entry must be a no-follow regular file");
            return file;
        }
        Fd next(openat(parent.get(),part.c_str(),O_PATH|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC));
        if(next.get()<0) throw Failure("bad_request","Entry directory must not follow links");
        parent=std::move(next);begin=end+1;
    }
}
void require_private_directory(int fd) {
    struct stat st{};
    if(fstat(fd,&st)<0 || !S_ISDIR(st.st_mode) || st.st_uid!=geteuid() ||
       (st.st_mode&07777)!=0700) throw Failure("bad_request","Session directory requires caller ownership and mode 0700");
}
std::string leased_assets(const std::string& requested) {
    const auto root=canonical_directory(requested);
    (void)leased_modules(root);
    return root;
}
std::string leased_modules(const std::string& root) {
    const auto modules=canonical_directory(root+(root=="/"?"":"/")+"stdlib");
    if(!inside(modules,root) || modules==root)
        throw Failure("bad_request","Python modules must stay inside the leased root");
    return modules;
}
void validate_args(const std::vector<std::string>& args) {
    if(args.size()>kArgumentLimit) throw Failure("bad_request","Too many program arguments");
    std::size_t bytes=0;
    for(const auto& arg:args) {
        if(!valid_utf8(arg) || arg.size()>4096 || arg.find('\0')!=std::string::npos || arg.size()>16384-bytes)
            throw Failure("bad_request","Program arguments exceed UTF-8 byte limits");
        bytes+=arg.size();
    }
}
bool has_extension(const std::string& path,const char* extension) {
    const std::string suffix(extension);
    return path.size()>suffix.size() && path.compare(path.size()-suffix.size(),suffix.size(),suffix)==0;
}
std::string read_request(const std::string& path) {
    const auto parts=parent_and_name(path);
    const auto parent=canonical_directory(parts.first);
    auto directory=open_directory(parent);
    require_private_directory(directory.get());
    Fd file(openat(directory.get(),parts.second.c_str(),O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC));
    struct stat before{},after{};
    if(file.get()<0 || fstat(file.get(),&before)<0 || !S_ISREG(before.st_mode) ||
       before.st_uid!=geteuid() || (before.st_mode&07777)!=0600 || before.st_nlink!=1)
        throw Failure("bad_request","Request requires a single caller-owned mode-0600 regular file");
    if(before.st_size<0 || before.st_size>65536) throw Failure("payload_too_large","Request exceeds 65536 bytes");
    auto bytes=read_bounded(file.get(),65536);
    if(fstat(file.get(),&after)<0 || before.st_dev!=after.st_dev || before.st_ino!=after.st_ino ||
       before.st_size!=after.st_size || bytes.size()!=static_cast<std::size_t>(before.st_size) ||
       before.st_mtim.tv_sec!=after.st_mtim.tv_sec || before.st_mtim.tv_nsec!=after.st_mtim.tv_nsec)
        throw Failure("bad_request","Request changed during its single read");
    return bytes;
}
Request validate_envelope(const Json& json) {
    require_envelope_keys(json);
    Request r;
    if(text(json.at("protocol"))!="qfli-toolchain/1") throw JsonError("Unsupported protocol");
    r.session=text(json.at("sessionId"));
    if(!hex(r.session,32)) throw JsonError("Invalid sessionId");
    const auto& lease=json.at("lease");
    keys(lease,{"packageName","longVersionCode","abi","manifestSha256"});
    const auto package=text(lease.at("packageName"));
    const auto release=text(lease.at("longVersionCode"));
    const auto abi=text(lease.at("abi"));
    const auto digest=text(lease.at("manifestSha256"));
    if(!package_name(package) || !version(release) ||
       abi!=QFLI_TOOLCHAIN_ABI || !hex(digest,64)) throw JsonError("Invalid pinned lease identity");
    r.lease_json="{\"packageName\":"+json_quote(package)+",\"longVersionCode\":"+json_quote(release)+
        ",\"abi\":"+json_quote(abi)+",\"manifestSha256\":"+json_quote(digest)+"}";
    return r;
}
Request validate_request(const Json& json) {
    // Correlation precedes semantics: a required envelope field that is missing
    // or wrong-typed is reported instead of a later semantic field.
    Request r=validate_envelope(json);
    const std::set<std::string> semantic{
        "action","language","projectRoot","entry","outputDir","assetsRoot",
        "timeoutMs","stdinPresent","argv","protocol","sessionId","lease"};
    keys(json,semantic,{"options"});
    const auto& stdin_present=json.at("stdinPresent");
    if(stdin_present.kind!=Json::Kind::boolean) throw JsonError("stdinPresent must be a boolean");
    r.stdin_present=stdin_present.boolean;
    r.action=text(json.at("action"));
    if(r.action!="run" && r.action!="analyze" && r.action!="compile")
        throw Failure("unsupported_action","Python supports run, analyze and compile only");
    if(text(json.at("language"))!="python") throw Failure("unsupported_language","Expected python language");
    const auto options=json.object.find("options");
    if(options!=json.object.end()) keys(options->second,{});
    r.project=canonical_directory(text(json.at("projectRoot")));
    r.project_fd=open_directory(r.project);
    char cwd[PATH_MAX];
    if(!getcwd(cwd,sizeof(cwd)) || r.project!=cwd)
        throw Failure("bad_request","Driver cwd must equal canonical projectRoot");
    r.entry=text(json.at("entry"));
    // A decoded NUL cannot be a canonical relative path; it is a semantic
    // failure after accepted, unlike NUL in protocol/session/lease.
    if(!relative_path(r.entry)) throw JsonError("Invalid entry path");
    r.bytecode=has_extension(r.entry,".mpy");
    if((!has_extension(r.entry,".py") && !r.bytecode) || (r.bytecode && r.action!="run"))
        throw Failure("unsupported_action","Analyze and compile require .py; run accepts .py or .mpy");
    r.entry_fd=open_relative_file(r.project_fd.get(),r.entry,O_RDONLY);
    struct stat entry{};
    if(fstat(r.entry_fd.get(),&entry)<0 || entry.st_size<0 || static_cast<std::uint64_t>(entry.st_size)>kSourceLimit)
        throw Failure("payload_too_large","Entry exceeds 33554432 bytes");
    if(!r.bytecode) {
        r.source=read_bounded(r.entry_fd.get(),kSourceLimit);
        struct stat after{};
        if(fstat(r.entry_fd.get(),&after)<0 || entry.st_size!=after.st_size ||
           r.source.size()!=static_cast<std::size_t>(entry.st_size) ||
           entry.st_mtim.tv_sec!=after.st_mtim.tv_sec || entry.st_mtim.tv_nsec!=after.st_mtim.tv_nsec)
            throw Failure("bad_request","Entry changed during its single read");
    }
    r.output=canonical_directory(text(json.at("outputDir")));
    r.output_fd=open_directory(r.output);
    require_private_directory(r.output_fd.get());
    r.assets=leased_assets(text(json.at("assetsRoot")));
    if(inside(r.output,r.project) || inside(r.project,r.output) || inside(r.output,r.assets) || inside(r.assets,r.output))
        throw Failure("bad_request","Session output must be separate from project and leased assets");
    const auto timeout=integer(json.at("timeoutMs"));
    if(timeout<1000 || timeout>120000) throw JsonError("timeoutMs outside 1000..120000");
    r.timeout_ms=static_cast<int>(timeout);
    const auto& argv=json.at("argv");
    if(argv.kind!=Json::Kind::array) throw JsonError("argv must be an array");
    for(const auto& arg:argv.array) r.args.push_back(text(arg));
    validate_args(r.args);
    return r;
}
void raw_output(int which,const unsigned char* bytes,std::size_t length,void* opaque) noexcept {
    auto& sink=*static_cast<RawSink*>(opaque);
    if(which!=QFLI_PY_OUTPUT_STDOUT && which!=QFLI_PY_OUTPUT_STDERR) {sink.failed=true;return;}
    const int fd=which==QFLI_PY_OUTPUT_STDOUT?sink.out:sink.err;
    while(length) {
        const auto n=write(fd,bytes,length);
        if(n<0 && errno==EINTR) continue;
        if(n<=0) {sink.failed=true;return;}
        bytes+=n;length-=static_cast<std::size_t>(n);
    }
}
QfliPyRunResult execute_runtime(const Request& r,const std::string& input,int artifact,RawSink& sink) {
    std::vector<const char*> argv;
    for(const auto& arg:r.args) argv.push_back(arg.c_str());
    const std::string absolute=r.project+(r.project=="/"?"":"/")+r.entry;
    const std::string modules=leased_modules(r.assets);
    QfliPyExecutionOptions options{};
    // Empty source still needs a non-NULL pointer; bytecode input is FD-only.
    options.source=r.bytecode?nullptr:(r.source.empty()?"":r.source.data());
    options.source_size=r.source.size();
    // An empty request has no borrowable bytes; NULL with size zero is the contract.
    options.stdin_data=input.empty()?nullptr:
        reinterpret_cast<const unsigned char*>(input.data());
    options.stdin_size=input.size();
    options.project_dir=r.project.c_str();options.entry_file=absolute.c_str();
    options.compile_only=r.action!="run";options.bytecode_file=nullptr;
    options.argv_count=argv.size();options.argv=argv.data();
    options.leased_module_root=modules.c_str();
    options.artifact_fd=artifact;options.artifact_byte_limit=kArtifactLimit;
    options.output_callback=raw_output;options.output_opaque=&sink;
    options.bytecode_fd=r.bytecode?r.entry_fd.get():-1;
    // Run mode has no supervisor cancellation token; Next owns supervised stop.
    auto result=qfli_py_execute_options(&options);
    // Pre-VM validation/cancellation still returns legacy text, never duplicate callbacks.
    if(result.output && result.output[0]) raw_output(QFLI_PY_OUTPUT_STDOUT,
        reinterpret_cast<const unsigned char*>(result.output),std::strlen(result.output),&sink);
    if(result.error && result.error[0]) raw_output(QFLI_PY_OUTPUT_STDERR,
        reinterpret_cast<const unsigned char*>(result.error),std::strlen(result.error),&sink);
    return result;
}
int process_exit_code(int native) {return static_cast<unsigned>(native)&255U;}
}  // namespace qfli
