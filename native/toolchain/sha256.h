#ifndef QFLI_TOOLCHAIN_SHA256_H
#define QFLI_TOOLCHAIN_SHA256_H
#include <array>
#include <cstddef>
#include <cstdint>
#include <string>
namespace qfli {
class Sha256 {
public:
    void update(const unsigned char* bytes, std::size_t length);
    std::string finish();
private:
    void block(const unsigned char* bytes);
    std::array<std::uint32_t, 8> state_{{0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
        0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19}};
    std::array<unsigned char, 64> buffer_{};
    std::size_t buffered_ = 0;
    std::uint64_t bytes_ = 0;
    bool finished_ = false;
};
std::string sha256_fd(int fd, std::uint64_t size);
}
#endif
