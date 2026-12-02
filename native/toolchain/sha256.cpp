#include "sha256.h"
#include <algorithm>
#include <cerrno>
#include <cstring>
#include <stdexcept>
#include <unistd.h>

namespace qfli {
namespace {
constexpr std::uint32_t k[64] = {
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
std::uint32_t rotate(std::uint32_t v, unsigned n) { return (v >> n) | (v << (32 - n)); }
}
void Sha256::block(const unsigned char* bytes) {
    std::uint32_t w[64];
    for (unsigned i = 0; i < 16; ++i)
        w[i] = (std::uint32_t(bytes[4*i]) << 24) | (std::uint32_t(bytes[4*i+1]) << 16) |
            (std::uint32_t(bytes[4*i+2]) << 8) | bytes[4*i+3];
    for (unsigned i = 16; i < 64; ++i) {
        const auto s0 = rotate(w[i-15],7) ^ rotate(w[i-15],18) ^ (w[i-15] >> 3);
        const auto s1 = rotate(w[i-2],17) ^ rotate(w[i-2],19) ^ (w[i-2] >> 10);
        w[i] = w[i-16] + s0 + w[i-7] + s1;
    }
    auto a=state_[0], b=state_[1], c=state_[2], d=state_[3];
    auto e=state_[4], f=state_[5], g=state_[6], h=state_[7];
    for (unsigned i=0; i<64; ++i) {
        const auto s1=rotate(e,6)^rotate(e,11)^rotate(e,25);
        const auto ch=(e&f)^(~e&g);
        const auto t1=h+s1+ch+k[i]+w[i];
        const auto s0=rotate(a,2)^rotate(a,13)^rotate(a,22);
        const auto maj=(a&b)^(a&c)^(b&c);
        h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+s0+maj;
    }
    state_[0]+=a; state_[1]+=b; state_[2]+=c; state_[3]+=d;
    state_[4]+=e; state_[5]+=f; state_[6]+=g; state_[7]+=h;
}
void Sha256::update(const unsigned char* bytes, std::size_t length) {
    if (finished_) throw std::logic_error("SHA-256 already finalized");
    bytes_ += length;
    while (length) {
        const auto count=std::min(length, buffer_.size()-buffered_);
        std::memcpy(buffer_.data()+buffered_, bytes, count);
        buffered_+=count; bytes+=count; length-=count;
        if (buffered_==64) {block(buffer_.data()); buffered_=0;}
    }
}
std::string Sha256::finish() {
    if (finished_) throw std::logic_error("SHA-256 already finalized");
    const std::uint64_t bits=bytes_*8;
    unsigned char padding[128]{};
    padding[0]=0x80;
    const auto pad=buffered_<56 ? 56-buffered_ : 120-buffered_;
    update(padding,pad);
    unsigned char length[8];
    for(unsigned i=0;i<8;++i) length[7-i]=static_cast<unsigned char>(bits>>(i*8));
    update(length,8); finished_=true;
    static const char hex[]="0123456789abcdef";
    std::string out;
    for(auto word:state_) for(int shift=28;shift>=0;shift-=4) out+=hex[(word>>shift)&15];
    return out;
}
std::string sha256_fd(int fd, std::uint64_t size) {
    Sha256 hash;
    unsigned char bytes[16384];
    std::uint64_t offset=0;
    while(offset<size) {
        const auto want=static_cast<std::size_t>(std::min<std::uint64_t>(sizeof(bytes),size-offset));
        const auto count=pread(fd,bytes,want,static_cast<off_t>(offset));
        if(count<0 && errno==EINTR) continue;
        if(count<=0) throw std::runtime_error("Cannot hash completed artifact");
        hash.update(bytes,static_cast<std::size_t>(count));
        offset+=static_cast<std::uint64_t>(count);
    }
    unsigned char extra;
    ssize_t probe;
    do {probe=pread(fd,&extra,1,static_cast<off_t>(size));} while(probe<0 && errno==EINTR);
    if(probe!=0) throw std::runtime_error("Artifact changed while hashing");
    return hash.finish();
}
}
