#include "strict_json.h"


namespace qfli {
namespace {
bool continuation(unsigned char c) { return c >= 0x80 && c <= 0xbf; }
std::size_t utf8_width(const std::string& s, std::size_t i) {
    const auto c = static_cast<unsigned char>(s[i]);
    if (c < 0x80) return 1;
    const auto left = s.size() - i;
    if (c >= 0xc2 && c <= 0xdf && left >= 2 && continuation(s[i + 1])) return 2;
    if (c >= 0xe0 && c <= 0xef && left >= 3 && continuation(s[i + 1]) &&
        continuation(s[i + 2]) && (c != 0xe0 || static_cast<unsigned char>(s[i + 1]) >= 0xa0) &&
        (c != 0xed || static_cast<unsigned char>(s[i + 1]) <= 0x9f)) return 3;
    if (c >= 0xf0 && c <= 0xf4 && left >= 4 && continuation(s[i + 1]) &&
        continuation(s[i + 2]) && continuation(s[i + 3]) &&
        (c != 0xf0 || static_cast<unsigned char>(s[i + 1]) >= 0x90) &&
        (c != 0xf4 || static_cast<unsigned char>(s[i + 1]) <= 0x8f)) return 4;
    return 0;
}
void append_utf8(std::string& out, unsigned cp) {
    if (cp < 0x80) out += static_cast<char>(cp);
    else if (cp < 0x800) {
        out += static_cast<char>(0xc0 | (cp >> 6));
        out += static_cast<char>(0x80 | (cp & 63));
    } else if (cp < 0x10000) {
        out += static_cast<char>(0xe0 | (cp >> 12));
        out += static_cast<char>(0x80 | ((cp >> 6) & 63));
        out += static_cast<char>(0x80 | (cp & 63));
    } else {
        out += static_cast<char>(0xf0 | (cp >> 18));
        out += static_cast<char>(0x80 | ((cp >> 12) & 63));
        out += static_cast<char>(0x80 | ((cp >> 6) & 63));
        out += static_cast<char>(0x80 | (cp & 63));
    }
}
class Parser {
public:
    explicit Parser(const std::string& bytes) : bytes_(bytes) {}
    Json parse() {
        if (bytes_.size() > 65536 || !valid_utf8(bytes_)) fail();
        Json value = read_value(0);
        whitespace();
        if (position_ != bytes_.size()) fail();
        return value;
    }
private:
    const std::string& bytes_;
    std::size_t position_ = 0;
    unsigned nodes_ = 0;
    [[noreturn]] static void fail() { throw JsonError("Invalid bounded request JSON"); }
    void whitespace() {
        while (position_ < bytes_.size() && (bytes_[position_] == ' ' ||
            bytes_[position_] == '\t' || bytes_[position_] == '\r' || bytes_[position_] == '\n'))
            ++position_;
    }
    bool take(char c) {
        if (position_ < bytes_.size() && bytes_[position_] == c) { ++position_; return true; }
        return false;
    }
    unsigned hex4() {
        unsigned n = 0;
        for (unsigned j = 0; j < 4; ++j) {
            if (position_ == bytes_.size()) fail();
            const char c = bytes_[position_++];
            n <<= 4;
            if (c >= '0' && c <= '9') n |= c - '0';
            else if (c >= 'a' && c <= 'f') n |= c - 'a' + 10;
            else if (c >= 'A' && c <= 'F') n |= c - 'A' + 10;
            else fail();
        }
        return n;
    }
    std::string read_string() {
        if (!take('"')) fail();
        std::string out;
        while (position_ < bytes_.size()) {
            const unsigned char c = bytes_[position_++];
            if (c == '"') return out;
            if (c < 0x20) fail();
            if (c != '\\') { out += static_cast<char>(c); continue; }
            if (position_ == bytes_.size()) fail();
            switch (bytes_[position_++]) {
            case '"': out += '"'; break;
            case '\\': out += '\\'; break;
            case '/': out += '/'; break;
            case 'b': out += '\b'; break;
            case 'f': out += '\f'; break;
            case 'n': out += '\n'; break;
            case 'r': out += '\r'; break;
            case 't': out += '\t'; break;
            case 'u': {
                unsigned cp = hex4();
                if (cp >= 0xd800 && cp <= 0xdbff) {
                    if (!take('\\') || !take('u')) fail();
                    const unsigned low = hex4();
                    if (low < 0xdc00 || low > 0xdfff) fail();
                    cp = 0x10000 + ((cp - 0xd800) << 10) + low - 0xdc00;
                } else if (cp >= 0xdc00 && cp <= 0xdfff) fail();
                append_utf8(out, cp);
                break;
            }
            default: fail();
            }
        }
        fail();
    }
    std::string read_number() {
        const std::size_t start = position_;
        take('-');
        if (take('0')) {
            // A leading zero cannot be followed by another integer digit.
        } else {
            if (position_ == bytes_.size() || bytes_[position_] < '1' || bytes_[position_] > '9') fail();
            while (position_ < bytes_.size() && bytes_[position_] >= '0' && bytes_[position_] <= '9') ++position_;
        }
        if (take('.')) {
            const auto fraction_start = position_;
            while (position_ < bytes_.size() && bytes_[position_] >= '0' && bytes_[position_] <= '9') ++position_;
            if (position_ == fraction_start) fail();
        }
        if (position_ < bytes_.size() && (bytes_[position_] == 'e' || bytes_[position_] == 'E')) {
            ++position_;
            if (position_ < bytes_.size() && (bytes_[position_] == '+' || bytes_[position_] == '-')) ++position_;
            const auto exponent_start = position_;
            while (position_ < bytes_.size() && bytes_[position_] >= '0' && bytes_[position_] <= '9') ++position_;
            if (position_ == exponent_start) fail();
        }
        return bytes_.substr(start, position_ - start);
    }
    Json read_value(unsigned depth) {
        if (depth > 32 || ++nodes_ > 8192) fail();
        whitespace();
        if (position_ == bytes_.size()) fail();
        Json value;
        const char c = bytes_[position_];
        if (c == '"') { value.kind = Json::Kind::string; value.string = read_string(); }
        else if (take('{')) {
            value.kind = Json::Kind::object;
            whitespace();
            if (take('}')) return value;
            for (;;) {
                whitespace();
                std::string key = read_string();
                whitespace();
                if (!take(':')) fail();
                Json child = read_value(depth + 1);
                if (!value.object.emplace(std::move(key), std::move(child)).second) fail();
                whitespace();
                if (take('}')) break;
                if (!take(',')) fail();
            }
        } else if (take('[')) {
            value.kind = Json::Kind::array;
            whitespace();
            if (take(']')) return value;
            for (;;) {
                value.array.push_back(read_value(depth + 1));
                whitespace();
                if (take(']')) break;
                if (!take(',')) fail();
            }
        } else if (c == '-' || (c >= '0' && c <= '9')) {
            value.kind = Json::Kind::number;
            value.number_lexeme = read_number();
        } else {
            bool matched = false;
            for (const auto* literal : {"null", "true", "false"}) {
                const std::string token(literal);
                if (bytes_.compare(position_, token.size(), token) == 0) {
                    position_ += token.size();
                    value.kind = token == "null" ? Json::Kind::null_value : Json::Kind::boolean;
                    value.boolean = token == "true";
                    matched = true;
                    break;
                }
            }
            if (!matched) fail();
        }
        return value;
    }
};
}  // namespace

bool valid_utf8(const std::string& bytes) {
    for (std::size_t i = 0; i < bytes.size();) {
        const auto width = utf8_width(bytes, i);
        if (width == 0) return false;
        i += width;
    }
    return true;
}
Json parse_json(const std::string& bytes) { return Parser(bytes).parse(); }
const Json& Json::at(const std::string& key) const {
    if (kind != Kind::object) throw JsonError("Expected an object");
    const auto found = object.find(key);
    if (found == object.end()) throw JsonError("Missing request field");
    return found->second;
}
std::string json_quote(const std::string& value) {
    if (!valid_utf8(value)) throw JsonError("Cannot encode invalid UTF-8");
    static const char digits[] = "0123456789abcdef";
    std::string out = "\"";
    for (unsigned char c : value) {
        if (c == '"' || c == '\\') { out += '\\'; out += static_cast<char>(c); }
        else if (c < 0x20) {
            out += "\\u00";
            out += digits[c >> 4]; out += digits[c & 15];
        } else out += static_cast<char>(c);
    }
    out += '"';
    return out;
}
}  // namespace qfli
