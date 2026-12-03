#ifndef QFLI_TOOLCHAIN_STRICT_JSON_H
#define QFLI_TOOLCHAIN_STRICT_JSON_H

#include <cstdint>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>

namespace qfli {
struct JsonError : std::runtime_error { using std::runtime_error::runtime_error; };
struct Json {
    enum class Kind { null_value, boolean, number, string, array, object };
    Kind kind = Kind::null_value;
    bool boolean = false;
    std::string number_lexeme;
    std::string string;
    std::vector<Json> array;
    std::map<std::string, Json> object;
    const Json& at(const std::string& key) const;
};
// JSON syntax is preserved independently from request-schema number validation.
// Number tokens remain exact strings; integer-only fields validate them later.
Json parse_json(const std::string& bytes);
bool valid_utf8(const std::string& bytes);
std::string json_quote(const std::string& value);
}  // namespace qfli
#endif
