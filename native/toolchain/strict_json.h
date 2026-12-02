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
    enum class Kind { null_value, boolean, integer, string, array, object };
    Kind kind = Kind::null_value;
    bool boolean = false;
    std::int64_t integer = 0;
    std::string string;
    std::vector<Json> array;
    std::map<std::string, Json> object;
    const Json& at(const std::string& key) const;
};
// Closed protocol decoder: no float coercion, duplicate keys, BOM or invalid UTF-8.
Json parse_json(const std::string& bytes);
bool valid_utf8(const std::string& bytes);
std::string json_quote(const std::string& value);
}  // namespace qfli
#endif
