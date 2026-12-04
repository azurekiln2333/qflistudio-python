#include "strict_json.h"
#include "sha256.h"
#include <algorithm>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>

namespace {
void require(bool condition,const char* label) {
    if(!condition) throw std::runtime_error(label);
}
std::string hash(const std::string& bytes,std::size_t chunk) {
    qfli::Sha256 hash;
    for(std::size_t i=0;i<bytes.size();i+=chunk)
        hash.update(reinterpret_cast<const unsigned char*>(bytes.data()+i),
            std::min(chunk,bytes.size()-i));
    return hash.finish();
}
void invalid(const std::string& input) {
    try {(void)qfli::parse_json(input);} catch(const qfli::JsonError&) {return;}
    throw std::runtime_error("Invalid JSON was accepted");
}
}
int main(int argc,char** argv) {
    try {
        // Hosted Python cross-checks boundary lengths against hashlib independently.
        if(argc==3 && std::string(argv[1])=="--hash-a") {
            char* end=nullptr;
            const auto size=std::strtoul(argv[2],&end,10);
            if(!end || *end || size>1048576) return 2;
            std::cout<<hash(std::string(size,'a'),7)<<'\n';return 0;
        }
        require(argc==1,"Unknown primitive test option");
        struct Vector {std::string input;const char* digest;};
        const Vector vectors[]{
            {"","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},
            {"abc","ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"},
            {"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
                "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"},
            {std::string(1000000,'a'),"cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0"}};
        for(const auto& vector:vectors)
            for(const auto chunk:{std::size_t(1),std::size_t(7),std::size_t(55),std::size_t(56),
                std::size_t(63),std::size_t(64),std::size_t(65),std::size_t(16384)})
                require(hash(vector.input,chunk)==vector.digest,"NIST SHA-256 vector mismatch");
        const auto value=qfli::parse_json("{\"n\":9223372036854775807,\"m\":-9223372036854775808,"
            "\"s\":\"\\ud83d\\ude00\\u0000\",\"a\":[true,false,null,1]}");
        require(value.at("n").kind==qfli::Json::Kind::number &&
            value.at("n").number_lexeme=="9223372036854775807","Signed max token");
        require(value.at("m").kind==qfli::Json::Kind::number &&
            value.at("m").number_lexeme=="-9223372036854775808","Signed min token");
        require(value.at("s").string==std::string("\xf0\x9f\x98\x80\0",5),"Unicode pair and NUL");
        require(qfli::parse_json(qfli::json_quote(value.at("s").string)).string==value.at("s").string,
            "JSON Unicode round trip");
        const std::string huge_integer(4096,'9');
        for(const auto& lexeme:{std::string("0"),std::string("-0"),std::string("1"),
            std::string("-1"),std::string("9223372036854775807"),
            std::string("-9223372036854775808"),std::string("9223372036854775808"),
            std::string("-9223372036854775809"),std::string("1.0"),
            std::string("-0.0"),std::string("1e3"),std::string("1E+3"),
            std::string("1e-3"),std::string("1000.5"),huge_integer}) {
            const auto number=qfli::parse_json(lexeme);
            require(number.kind==qfli::Json::Kind::number,"JSON number kind");
            require(number.number_lexeme==lexeme,"Exact JSON number lexeme");
        }
        // Numbers nested in a request-shaped envelope keep their exact tokens.
        const auto envelope=qfli::parse_json(
            "{\"timeoutMs\":1000.5,\"lease\":{\"longVersionCode\":\"9223372036854775807\"},"
            "\"argv\":[1e3,-0]}");
        require(envelope.at("timeoutMs").number_lexeme=="1000.5","Fractional token kept");
        require(envelope.at("lease").at("longVersionCode").string=="9223372036854775807",
            "Version stays a string");
        require(envelope.at("argv").array.at(0).number_lexeme=="1e3" &&
            envelope.at("argv").array.at(1).number_lexeme=="-0","Nested tokens kept");
        for(const auto* input:{"{\"a\":1,\"a\":2}","{\"a\":1,\"\\u0061\":2}",
            "{\"x\":{\"a\":1,\"a\":2}}","{\"x\":{\"a\":1,\"\\u0061\":2}}",
            "\"\\ud800\"","\"\\udc00\"", "\"\\ud800\\u0041\"",
            "01","-01","+1","-","1.",".5","0.e1","--1","0x10","1e","1e+",
            "NaN","Infinity","-Infinity",
            "{\"x\":1,}","[1,]","{}{}","\"raw\nnewline\""}) invalid(input);
        invalid(std::string("\"\xc0\xaf\"",4));
        invalid(std::string("\"\xed\xa0\x80\"",5));
        invalid(std::string("\"\xf4\x90\x80\x80\"",6));
        invalid(std::string("\xef\xbb\xbf{}",5));
        invalid(std::string(34,'[')+"0"+std::string(34,']'));
        invalid(std::string(65537,' '));
        std::cout<<"Strict JSON and SHA-256 vectors passed\n";
        return 0;
    } catch(const std::exception& error) {
        std::cerr<<error.what()<<'\n';return 1;
    }
}
