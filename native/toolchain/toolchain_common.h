#ifndef QFLI_TOOLCHAIN_COMMON_H
#define QFLI_TOOLCHAIN_COMMON_H
#include "qfli_py_bridge.h"
#include "strict_json.h"
#include <chrono>
#include <cstdint>
#include <stdexcept>
#include <string>
#include <vector>
#include <sys/stat.h>

namespace qfli {
constexpr std::size_t kStdinLimit=1048576;
constexpr std::size_t kEntryLimit=240;
constexpr std::size_t kArgumentLimit=64;
constexpr std::size_t kArtifactLimit=33554432;
constexpr std::size_t kSourceLimit=33554432;
struct Failure : std::runtime_error {
    std::string code;
    int exit_code;
    Failure(std::string code, const std::string& message, int exit_code=1)
        : std::runtime_error(message),code(std::move(code)),exit_code(exit_code) {}
};
class Fd {
public:
    explicit Fd(int fd=-1):fd_(fd) {}
    ~Fd();
    Fd(const Fd&)=delete;
    Fd& operator=(const Fd&)=delete;
    Fd(Fd&& other) noexcept;
    Fd& operator=(Fd&& other) noexcept;
    int get() const {return fd_;}
    int release();
    void reset(int fd=-1);
private:
    int fd_;
};
using Clock=std::chrono::steady_clock;
using Deadline=Clock::time_point;
void write_all(int fd,const void* bytes,std::size_t size);
std::string read_bounded(int fd,std::size_t limit);
std::string read_stdin(Deadline deadline);
std::string canonical_directory(const std::string& path);
Fd open_directory(const std::string& canonical);
Fd open_relative_file(int directory,const std::string& relative,int flags);
bool relative_path(const std::string& path);
bool inside(const std::string& path,const std::string& root);
void require_private_directory(int fd);
// Validate the selected lease layout, independently of CLI environment selection.
std::string leased_assets(const std::string& assets_root);
std::string leased_modules(const std::string& assets_root);
void validate_args(const std::vector<std::string>& args);
bool has_extension(const std::string& path,const char* extension);
std::string read_request(const std::string& path);
struct Request {
    std::string session,action,project,entry,output,assets,source,lease_json;
    std::vector<std::string> args;
    int timeout_ms=0;
    Fd project_fd,entry_fd,output_fd;
    bool bytecode=false;
    bool stdin_present=false;
};
Request validate_envelope(const Json& json);
Request validate_request(const Json& json);
// Never throws through the borrowed C callback; the caller checks failed.
struct RawSink {int out=1;int err=2;bool failed=false;};
void raw_output(int sink,const unsigned char* bytes,std::size_t length,void* opaque) noexcept;
QfliPyRunResult execute_runtime(const Request& request,const std::string& input,
    int artifact_fd,RawSink& sink);
int process_exit_code(int native_code);
}  // namespace qfli
#endif
