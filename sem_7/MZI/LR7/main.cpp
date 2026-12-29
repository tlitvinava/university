#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <cstdint>
#include <iomanip>
#include <sstream>
#include <random>
#include <filesystem>
#include <algorithm>
#include <cctype>

using Bytes = std::vector<uint8_t>;

namespace fs = std::filesystem;

static uint64_t mod_add(uint64_t a, uint64_t b, uint64_t m) {
    return (a + b) % m;
}

static uint64_t mod_sub(uint64_t a, uint64_t b, uint64_t m) {
    return (a + m - (b % m)) % m;
}

static uint64_t mod_mul(uint64_t a, uint64_t b, uint64_t m) {
    return (a * b) % m;
}

static uint64_t mod_pow(uint64_t base, uint64_t exp, uint64_t mod) {
    uint64_t result = 1;
    base %= mod;
    while (exp > 0) {
        if (exp & 1) result = mod_mul(result, base, mod);
        base = mod_mul(base, base, mod);
        exp >>= 1;
    }
    return result;
}

static uint64_t mod_inv(uint64_t a, uint64_t m) {
    return mod_pow(a, m - 2, m);
}

struct ECPoint {
    uint64_t x;
    uint64_t y;
    bool infinity;
};

static const uint64_t EC_P = 1000003ULL;
static const uint64_t EC_A = 2ULL;
static const uint64_t EC_B = 3ULL;
static const uint64_t EC_Q = 100003ULL;
static const uint64_t EC_GX = 3ULL;
static const uint64_t EC_GY = 6ULL;

static ECPoint ec_infinity() {
    ECPoint r{};
    r.x = 0;
    r.y = 0;
    r.infinity = true;
    return r;
}

static ECPoint ec_generator() {
    ECPoint g{};
    g.x = EC_GX;
    g.y = EC_GY;
    g.infinity = false;
    return g;
}

static bool ec_is_on_curve(const ECPoint& pt) {
    if (pt.infinity) return true;
    uint64_t left = mod_mul(pt.y, pt.y, EC_P);
    uint64_t right = mod_add(mod_add(mod_mul(mod_mul(pt.x, pt.x, EC_P), pt.x, EC_P),
                                     mod_mul(EC_A, pt.x, EC_P), EC_P),
                             EC_B, EC_P);
    return left == right;
}

static ECPoint ec_add(const ECPoint& p1, const ECPoint& p2) {
    if (p1.infinity) return p2;
    if (p2.infinity) return p1;
    if (p1.x == p2.x && (p1.y + p2.y) % EC_P == 0) return ec_infinity();
    uint64_t lambda;
    if (p1.x == p2.x && p1.y == p2.y) {
        uint64_t num = mod_add(mod_mul(3, mod_mul(p1.x, p1.x, EC_P), EC_P), EC_A, EC_P);
        uint64_t den = mod_inv(mod_mul(2, p1.y, EC_P), EC_P);
        lambda = mod_mul(num, den, EC_P);
    } else {
        uint64_t num = mod_sub(p2.y, p1.y, EC_P);
        uint64_t den = mod_inv(mod_sub(p2.x, p1.x, EC_P), EC_P);
        lambda = mod_mul(num, den, EC_P);
    }
    ECPoint r{};
    r.x = mod_sub(mod_sub(mod_mul(lambda, lambda, EC_P), p1.x, EC_P), p2.x, EC_P);
    r.y = mod_sub(mod_mul(lambda, mod_sub(p1.x, r.x, EC_P), EC_P), p1.y, EC_P);
    r.infinity = false;
    return r;
}

static ECPoint ec_mul(uint64_t k, const ECPoint& pt) {
    ECPoint result = ec_infinity();
    ECPoint addend = pt;
    while (k > 0) {
        if (k & 1) result = ec_add(result, addend);
        addend = ec_add(addend, addend);
        k >>= 1;
    }
    return result;
}

static uint64_t derive_stream_key(const ECPoint& shared) {
    uint64_t h = 1469598103934665603ULL;
    uint64_t v = shared.x;
    for (int i = 0; i < 8; ++i) {
        h ^= (v >> (8 * i)) & 0xFF;
        h *= 1099511628211ULL;
    }
    v = shared.y;
    for (int i = 0; i < 8; ++i) {
        h ^= (v >> (8 * i)) & 0xFF;
        h *= 1099511628211ULL;
    }
    return h;
}

static uint64_t xorshift64(uint64_t& state) {
    uint64_t x = state;
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    state = x;
    return x;
}

static Bytes stream_xor(const Bytes& data, uint64_t seed) {
    Bytes out(data.size());
    uint64_t state = seed;
    for (size_t i = 0; i < data.size(); ++i) {
        if (i % 8 == 0) xorshift64(state);
        out[i] = data[i] ^ uint8_t(state >> (8 * (i % 8)));
    }
    return out;
}

static std::string trim(const std::string& s) {
    size_t a = s.find_first_not_of(" \t\r\n");
    if (a == std::string::npos) return "";
    size_t b = s.find_last_not_of(" \t\r\n");
    return s.substr(a, b - a + 1);
}

static bool read_file_bytes(const std::string& name, Bytes& out) {
    std::ifstream f(name, std::ios::binary);
    if (!f) return false;
    f.seekg(0, std::ios::end);
    std::streamsize sz = f.tellg();
    f.seekg(0, std::ios::beg);
    out.resize(size_t(sz));
    if (sz > 0) f.read(reinterpret_cast<char*>(out.data()), sz);
    return true;
}

static bool write_file_bytes(const std::string& name, const Bytes& data) {
    std::ofstream f(name, std::ios::binary);
    if (!f) return false;
    if (!data.empty()) f.write(reinterpret_cast<const char*>(data.data()), std::streamsize(data.size()));
    return true;
}

static std::string to_lower(std::string s) {
    for (auto& c : s) c = char(std::tolower(static_cast<unsigned char>(c)));
    return s;
}

static std::vector<std::string> find_txt_files(const std::string& dir) {
    std::vector<std::string> names;
    std::error_code ec;
    fs::directory_iterator it(dir, ec);
    const fs::directory_iterator end;
    for (; !ec && it != end; it.increment(ec)) {
        if (!it->is_regular_file(ec)) continue;
        if (to_lower(it->path().extension().string()) == ".txt") {
            names.push_back(it->path().filename().string());
        }
    }
    std::sort(names.begin(), names.end());
    return names;
}

static bool parse_positive_index(const std::string& s, size_t& out) {
    if (s.empty()) return false;
    for (char c : s) {
        if (!std::isdigit(static_cast<unsigned char>(c))) return false;
    }
    try {
        unsigned long long v = std::stoull(s);
        if (v == 0) return false;
        out = static_cast<size_t>(v);
        return true;
    } catch (...) {
        return false;
    }
}

int main() {
    std::cout << "=== ElGamal on Elliptic Curves ===\n";

    std::mt19937_64 rng(std::random_device{}());
    const uint64_t PRIVATE_KEY = 1 + (rng() % (EC_Q - 1));
    ECPoint G = ec_generator();
    ECPoint PUBLIC_KEY = ec_mul(PRIVATE_KEY, G);

    while (true) {
        std::cout << "\n=== Menu ===\n";
        std::cout << "1 - Encrypt file\n";
        std::cout << "2 - Decrypt file\n";
        std::cout << "0 - Exit\n";
        std::cout << "Select option (0-2): ";

        std::string mode;
        if (!std::getline(std::cin, mode)) break;
        mode = trim(mode);

        if (mode == "0") break;

        if (mode == "1") {
            std::vector<std::string> files = find_txt_files(".");
            std::string in_name;

            if (files.empty()) {
                std::cout << "No .txt files found in the current directory.\n";
            } else {
                std::cout << "\nAvailable .txt files:\n";
                for (size_t i = 0; i < files.size(); ++i) {
                    std::cout << "  " << (i + 1) << " - " << files[i] << "\n";
                }
            }

            std::cout << "Select file number (or type a filename): ";
            std::string choice;
            if (!std::getline(std::cin, choice)) break;
            choice = trim(choice);

            size_t idx = 0;
            if (parse_positive_index(choice, idx) && idx <= files.size()) {
                in_name = files[idx - 1];
            } else {
                in_name = choice;
            }

            if (in_name.empty()) {
                std::cout << "No file selected.\n";
                continue;
            }

            std::cout << "Output file name (Enter for 'encrypted_" << in_name << "'): ";
            std::string out_name;
            if (!std::getline(std::cin, out_name)) break;
            out_name = trim(out_name);
            if (out_name.empty()) {
                out_name = "encrypted_" + in_name;
            }

            Bytes message;
            if (!read_file_bytes(in_name, message)) {
                std::cout << "Error reading file: " << in_name << "\n";
                continue;
            }

            uint64_t k = 1 + (rng() % (EC_Q - 1));
            ECPoint C1 = ec_mul(k, G);
            ECPoint shared = ec_mul(k, PUBLIC_KEY);
            uint64_t stream_key = derive_stream_key(shared);
            Bytes cipher = stream_xor(message, stream_key);

            std::ostringstream header;
            header << std::hex << std::setfill('0')
                   << std::setw(16) << C1.x
                   << std::setw(16) << C1.y
                   << std::setw(16) << message.size();

            std::string header_text = header.str();
            Bytes out_bytes(header_text.begin(), header_text.end());
            out_bytes.push_back('\n');
            out_bytes.insert(out_bytes.end(), cipher.begin(), cipher.end());

            if (!write_file_bytes(out_name, out_bytes)) {
                std::cout << "Error writing file: " << out_name << "\n";
                continue;
            }

            std::cout << "Ciphertext saved to " << out_name << "\n";
            continue;
        }

        if (mode == "2") {
            std::cout << "Input ciphertext file: ";
            std::string in_name;
            if (!std::getline(std::cin, in_name)) break;
            in_name = trim(in_name);

            std::cout << "Output file name: ";
            std::string out_name;
            if (!std::getline(std::cin, out_name)) break;
            out_name = trim(out_name);

            Bytes raw;
            if (!read_file_bytes(in_name, raw)) {
                std::cout << "Error reading file: " << in_name << "\n";
                continue;
            }

            size_t nl = 0;
            for (size_t i = 0; i < raw.size(); ++i) {
                if (raw[i] == '\n') { nl = i; break; }
            }
            if (nl == 0 || nl < 48) {
                std::cout << "Invalid ciphertext format.\n";
                continue;
            }

            std::string header(reinterpret_cast<char*>(raw.data()), nl);
            if (header.size() < 48) {
                std::cout << "Invalid ciphertext format.\n";
                continue;
            }

            ECPoint C1{};
            C1.x = std::stoull(header.substr(0, 16), nullptr, 16);
            C1.y = std::stoull(header.substr(16, 16), nullptr, 16);
            C1.infinity = false;
            uint64_t orig_len = std::stoull(header.substr(32, 16), nullptr, 16);

            if (!ec_is_on_curve(C1)) {
                std::cout << "C1 is not on curve.\n";
                continue;
            }

            Bytes cipher(raw.begin() + nl + 1, raw.end());
            if (cipher.size() != orig_len) {
                std::cout << "Ciphertext length mismatch.\n";
                continue;
            }

            ECPoint shared = ec_mul(PRIVATE_KEY, C1);
            uint64_t stream_key = derive_stream_key(shared);
            Bytes plain = stream_xor(cipher, stream_key);

            if (!write_file_bytes(out_name, plain)) {
                std::cout << "Error writing file: " << out_name << "\n";
                continue;
            }

            std::cout << "Decrypted file saved to " << out_name << "\n";
            continue;
        }

        std::cout << "Invalid selection.\n";
    }

    return 0;
}