#include "toolchain_common.h"
#include <csignal>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <limits.h>
#include <unistd.h>

int main(int argc,char** argv) {
    using namespace qfli;
    std::signal(SIGPIPE,SIG_IGN);
    try {
        if(argc==2 && std::strcmp(argv[1],"--version")==0) {
            const char* version=qfli_py_version();
            if(!version || !version[0]) throw Failure("toolchain_unavailable","Runtime version is unavailable");
            const auto line=std::string("MicroPython ")+version+"\n";
            write_all(STDOUT_FILENO,line.data(),line.size());return 0;
        }
        if(argc<2 || argv[1][0]=='-' ||
           (!has_extension(argv[1],".py") && !has_extension(argv[1],".mpy")))
            throw Failure("bad_request","Usage: python <file.py|file.mpy> [args...] or python --version",2);
        char cwd[PATH_MAX];
        if(!getcwd(cwd,sizeof(cwd))) throw Failure("bad_request","Cannot determine project cwd",2);
        Request r;
        r.action="run";r.project=canonical_directory(cwd);
        r.project_fd=open_directory(r.project);
        r.entry=argv[1];
        if(!r.entry.empty() && r.entry[0]=='/') {
            if(!inside(r.entry,r.project) || r.entry==r.project)
                throw Failure("bad_request","Script must stay inside the project cwd",2);
            r.entry=r.entry.substr(r.project=="/"?1:r.project.size()+1);
        }
        if(!relative_path(r.entry)) throw Failure("bad_request","Expected a canonical relative script path",2);
        r.entry_fd=open_relative_file(r.project_fd.get(),r.entry,O_RDONLY);
        struct stat st{};
        if(fstat(r.entry_fd.get(),&st)<0 || st.st_size<0 ||
           static_cast<std::uint64_t>(st.st_size)>kSourceLimit)
            throw Failure("payload_too_large","Script exceeds 33554432 bytes",2);
        r.bytecode=has_extension(r.entry,".mpy");
        if(!r.bytecode) r.source=read_bounded(r.entry_fd.get(),kSourceLimit);
        for(int i=2;i<argc;++i) r.args.emplace_back(argv[i]);
        validate_args(r.args);
        const char* assets=std::getenv("QFLI_PYFLOW_ASSETS_ROOT");
        if(!assets) throw Failure("bad_request","QFLI_PYFLOW_ASSETS_ROOT must name the verified leased data root",2);
        r.assets=leased_assets(assets);
        const auto input=read_stdin(Clock::now()+std::chrono::seconds(120));
        RawSink sink;
        auto result=execute_runtime(r,input,-1,sink);
        const int code=process_exit_code(result.exit_code);
        const bool truncated=result.truncated!=0;
        qfli_py_result_free(&result);
        if(sink.failed) throw Failure("internal","Program output write failed");
        if(truncated) {
            static const char notice[]="qfli-python: runtime output was truncated\n";
            write_all(STDERR_FILENO,notice,sizeof(notice)-1);
        }
        return code;
    } catch(const Failure& failure) {
        const auto line=std::string("qfli-python: ")+failure.what()+"\n";
        try {write_all(STDERR_FILENO,line.data(),line.size());} catch(...) {}
        return failure.exit_code;
    } catch(const std::exception&) {
        static const char line[]="qfli-python: unexpected command failure\n";
        try {write_all(STDERR_FILENO,line,sizeof(line)-1);} catch(...) {}
        return 1;
    }
}
