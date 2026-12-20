#include "toolchain_common.h"
#include <algorithm>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <limits.h>
#include <string>
#include <unistd.h>

namespace qfli {
namespace {
constexpr std::size_t kDiagnosticLimit=4096;
[[noreturn]] void fail(int code,const char* message) {
    const auto line=std::string("qfli-python: ")+message+"\n";
    try {write_all(STDERR_FILENO,line.data(),std::min(line.size(),kDiagnosticLimit));} catch(...) {}
    exit(code);
}
std::string script(const std::string& project,const std::string& entry) {
    // A launch may pass the absolute entry; it must still resolve inside cwd.
    if(entry.empty() || entry[0]!='/') return entry;
    if(!inside(entry,project) || entry==project) fail(2,"Script must stay inside the project cwd");
    return entry.substr(project=="/"?1:project.size()+1);
}
// argv[0] is the command, argv[1] the script and argv[2:] its program arguments.
void execute_command(char** argv) {
    if(argv[1]==nullptr || argv[1][0]=='-' ||
       (!has_extension(argv[1],".py") && !has_extension(argv[1],".mpy")))
        fail(2,"Usage: python <file.py|file.mpy> [args...] or python --version");
    char cwd[PATH_MAX];
    if(!getcwd(cwd,sizeof(cwd))) fail(2,"Cannot determine project cwd");
    Request r;
    r.action="run";r.project=canonical_directory(cwd);
    r.project_fd=open_directory(r.project);
    r.entry=script(r.project,argv[1]);
    if(!relative_path(r.entry)) fail(2,"Expected a canonical relative script path");
    r.entry_fd=open_relative_file(r.project_fd.get(),r.entry,O_RDONLY);
    struct stat st{};
    if(fstat(r.entry_fd.get(),&st)<0 || st.st_size<0 ||
       static_cast<std::uint64_t>(st.st_size)>kSourceLimit)
        fail(2,"Script exceeds 33554432 bytes");
    r.bytecode=has_extension(r.entry,".mpy");
    if(!r.bytecode) r.source=read_bounded(r.entry_fd.get(),kSourceLimit);
    for(int i=2;argv[i];++i) r.args.emplace_back(argv[i]);
    validate_args(r.args);
    // Only the CLI selects its lease through this required owner variable.
    const char* assets=std::getenv("QFLI_PYFLOW_ASSETS_ROOT");
    if(!assets) fail(2,"QFLI_PYFLOW_ASSETS_ROOT must name the verified leased data root");
    r.assets=leased_assets(assets);
    // The CLI borrows its program stdout/stderr directly and reports loss.
    RawSink sink;
    auto result=execute_runtime(r,read_stdin(Clock::now()+std::chrono::seconds(120)),-1,sink);
    const int code=process_exit_code(result.exit_code);
    qfli_py_result_free(&result);
    // Callback bytes already reached the real streams. The legacy capture and
    // its truncation flag do not apply here, so no notice is invented.
    if(sink.failed) fail(1,"Program output write failed");
    exit(code);
}
}  // namespace
}  // namespace qfli

int main(int argc,char** argv) {
    using namespace qfli;
    std::signal(SIGPIPE,SIG_IGN);
    try {
        if(argc==2 && std::strcmp(argv[1],"--version")==0) {
            const char* version=qfli_py_version();
            if(!version || !version[0]) fail(1,"Runtime version is unavailable");
            const auto line=std::string("MicroPython ")+version+"\n";
            write_all(STDOUT_FILENO,line.data(),line.size());return 0;
        }
        execute_command(argv);
    } catch(const Failure& failure) {
        fail(failure.exit_code,failure.what());
    } catch(const std::exception&) {
        fail(1,"unexpected command failure");
    }
}
