#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <cstdint>
#include <iomanip>
#include <sstream>
#include <array>
#include <filesystem>
#include <algorithm>
#include <cctype>

namespace fs = std::filesystem;

using Bytes = std::vector<uint8_t>;

static int hex_value(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static bool hexToBytes(const std::string& hex, Bytes& out) {
    out.clear();
    if (hex.size() % 2 != 0) return false;
    out.reserve(hex.size() / 2);
    for (size_t i = 0; i < hex.size(); i += 2) {
        int h = hex_value(hex[i]);
        int l = hex_value(hex[i + 1]);
        if (h < 0 || l < 0) return false;
        out.push_back(uint8_t((h << 4) | l));
    }
    return true;
}

static uint32_t rotl32(uint32_t x, int n) {
    return (x << n) | (x >> (32 - n));
}

static void sha1_process_block(const uint8_t block[64], uint32_t h[5]) {
    uint32_t w[80];
    for (int i = 0; i < 16; ++i)
        w[i] = (uint32_t(block[i * 4]) << 24) | (uint32_t(block[i * 4 + 1]) << 16) |
               (uint32_t(block[i * 4 + 2]) << 8) | uint32_t(block[i * 4 + 3]);
    for (int i = 16; i < 80; ++i)
        w[i] = rotl32(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1);

    uint32_t a = h[0], b = h[1], c = h[2], d = h[3], e = h[4];
    for (int t = 0; t < 80; ++t) {
        uint32_t f, k;
        if (t < 20) {
            f = (b & c) | (~b & d);
            k = 0x5A827999u;
        } else if (t < 40) {
            f = b ^ c ^ d;
            k = 0x6ED9EBA1u;
        } else if (t < 60) {
            f = (b & c) | (b & d) | (c & d);
            k = 0x8F1BBCDCu;
        } else {
            f = b ^ c ^ d;
            k = 0xCA62C1D6u;
        }
        uint32_t temp = rotl32(a, 5) + f + e + k + w[t];
        e = d;
        d = c;
        c = rotl32(b, 30);
        b = a;
        a = temp;
    }
    h[0] += a;
    h[1] += b;
    h[2] += c;
    h[3] += d;
    h[4] += e;
}

static std::string sha1(const Bytes& message) {
    Bytes data = message;
    uint64_t bit_len = uint64_t(message.size()) * 8;
    data.push_back(0x80);
    while (data.size() % 64 != 56) data.push_back(0x00);
    for (int i = 7; i >= 0; --i) data.push_back(uint8_t(bit_len >> (8 * i)));

    uint32_t h[5] = {0x67452301u, 0xEFCDAB89u, 0x98BADCFEu, 0x10325476u, 0xC3D2E1F0u};
    for (size_t i = 0; i < data.size(); i += 64)
        sha1_process_block(&data[i], h);

    std::ostringstream ss;
    for (int i = 0; i < 5; ++i)
        ss << std::hex << std::setfill('0') << std::setw(8) << h[i];
    return ss.str();
}

struct Gost512 {
    uint8_t b[64];
};

static const uint8_t GOST_PI[256] = {
        0xfc, 0xee, 0xdd, 0x11, 0xcf, 0x6e, 0x31, 0x16, 0xfb, 0xc4, 0xfa, 0xda, 0x23, 0xc5, 0x04, 0x4d,
        0xe9, 0x77, 0xf0, 0xdb, 0x93, 0x2e, 0x99, 0xba, 0x17, 0x36, 0xf1, 0xbb, 0x14, 0xcd, 0x5f, 0xc1,
        0xf9, 0x18, 0x65, 0x5a, 0xe2, 0x5c, 0xef, 0x21, 0x81, 0x1c, 0x3c, 0x42, 0x8b, 0x01, 0x8e, 0x4f,
        0x05, 0x84, 0x02, 0xae, 0xe3, 0x6a, 0x8f, 0xa0, 0x06, 0x0b, 0xed, 0x98, 0x7f, 0xd4, 0xd3, 0x1f,
        0xeb, 0x34, 0x2c, 0x51, 0xea, 0xc8, 0x48, 0xab, 0xf2, 0x2a, 0x68, 0xa2, 0xfd, 0x3a, 0xce, 0xcc,
        0xb5, 0x70, 0x0e, 0x56, 0x08, 0x0c, 0x76, 0x12, 0xbf, 0x72, 0x13, 0x47, 0x9c, 0xb7, 0x5d, 0x87,
        0x15, 0xa1, 0x96, 0x29, 0x10, 0x7b, 0x9a, 0xc7, 0xf3, 0x91, 0x78, 0x6f, 0x9d, 0x9e, 0xb2, 0xb1,
        0x32, 0x75, 0x19, 0x3d, 0xff, 0x35, 0x8a, 0x7e, 0x6d, 0x54, 0xc6, 0x80, 0xc3, 0xbd, 0x0d, 0x57,
        0xdf, 0xf5, 0x24, 0xa9, 0x3e, 0xa8, 0x43, 0xc9, 0xd7, 0x79, 0xd6, 0xf6, 0x7c, 0x22, 0xb9, 0x03,
        0xe0, 0x0f, 0xec, 0xde, 0x7a, 0x94, 0xb0, 0xbc, 0xdc, 0xe8, 0x28, 0x50, 0x4e, 0x33, 0x0a, 0x4a,
        0xa7, 0x97, 0x60, 0x73, 0x1e, 0x00, 0x62, 0x44, 0x1a, 0xb8, 0x38, 0x82, 0x64, 0x9f, 0x26, 0x41,
        0xad, 0x45, 0x46, 0x92, 0x27, 0x5e, 0x55, 0x2f, 0x8c, 0xa3, 0xa5, 0x7d, 0x69, 0xd5, 0x95, 0x3b,
        0x07, 0x58, 0xb3, 0x40, 0x86, 0xac, 0x1d, 0xf7, 0x30, 0x37, 0x6b, 0xe4, 0x88, 0xd9, 0xe7, 0x89,
        0xe1, 0x1b, 0x83, 0x49, 0x4c, 0x3f, 0xf8, 0xfe, 0x8d, 0x53, 0xaa, 0x90, 0xca, 0xd8, 0x85, 0x61,
        0x20, 0x71, 0x67, 0xa4, 0x2d, 0x2b, 0x09, 0x5b, 0xcb, 0x9b, 0x25, 0xd0, 0xbe, 0xe5, 0x6c, 0x52,
        0x59, 0xa6, 0x74, 0xd2, 0xe6, 0xf4, 0xb4, 0xc0, 0xd1, 0x66, 0xaf, 0xc2, 0x39, 0x4b, 0x63, 0xb6
};

static const int GOST_TAU[64] = {
        0, 8, 16, 24, 32, 40, 48, 56,
        1, 9, 17, 25, 33, 41, 49, 57,
        2, 10, 18, 26, 34, 42, 50, 58,
        3, 11, 19, 27, 35, 43, 51, 59,
        4, 12, 20, 28, 36, 44, 52, 60,
        5, 13, 21, 29, 37, 45, 53, 61,
        6, 14, 22, 30, 38, 46, 54, 62,
        7, 15, 23, 31, 39, 47, 55, 63
};

static const uint64_t GOST_A[64] = {
        0x8e20faa72ba0b470ULL, 0x47107ddd9b505a38ULL, 0xad08b0e0c3282d1cULL, 0xd8045870ef14980eULL,
        0x6c022c38f90a4c07ULL, 0x3601161cf205268dULL, 0x1b8e0b0e798c13c8ULL, 0x83478b07b2468764ULL,
        0xa011d380818e8f40ULL, 0x5086e740ce47c920ULL, 0x2843fd2067adea10ULL, 0x14aff010bdd87508ULL,
        0x0ad97808d06cb404ULL, 0x05e23c0468365a02ULL, 0x8c711e02341b2d01ULL, 0x46b60f011a83988eULL,
        0x90dab52a387ae76fULL, 0x486dd4151c3dfdb9ULL, 0x24b86a840e90f0d2ULL, 0x125c354207487869ULL,
        0x092e94218d243cbaULL, 0x8a174a9ec8121e5dULL, 0x4585254f64090fa0ULL, 0xaccc9ca9328a8950ULL,
        0x9d4df05d5f661451ULL, 0xc0a878a0a1330aa6ULL, 0x60543c50de970553ULL, 0x302a1e286fc58ca7ULL,
        0x18150f14b9ec46ddULL, 0x0c84890ad27623e0ULL, 0x0642ca05693b9f70ULL, 0x0321658cba93c138ULL,
        0x86275df09ce8aaa8ULL, 0x439da0784e745554ULL, 0xafc0503c273aa42aULL, 0xd960281e9d1d5215ULL,
        0xe230140fc0802984ULL, 0x71180a8960409a42ULL, 0xb60c05ca30204d21ULL, 0x5b068c651810a89eULL,
        0x456c34887a3805b9ULL, 0xac361a443d1c8cd2ULL, 0x561b0d22900e4669ULL, 0x2b838811480723baULL,
        0x9bcf4486248d9f5dULL, 0xc3e9224312c8c1a0ULL, 0xeffa11af0964ee50ULL, 0xf97d86d98a327728ULL,
        0xe4fa2054a80b329cULL, 0x727d102a548b194eULL, 0x39b008152acb8227ULL, 0x9258048415eb419dULL,
        0x492c024284fbaec0ULL, 0xaa16012142f35760ULL, 0x550b8e9e21f7a530ULL, 0xa48b474f9ef5dc18ULL,
        0x70a6a56e2440598eULL, 0x3853dc371220a247ULL, 0x1ca76e95091051adULL, 0x0edd37c48a08a6d8ULL,
        0x07e095624504536cULL, 0x8d70c431ac02a736ULL, 0xc83862965601dd1bULL, 0x641c314b2b8ee083ULL
};

static const char* GOST_C_HEX =
        "b1085bda1ecadae9ebcb2f81c0657c1f2f6a76432e45d016714eb88d7585c4fc4b7ce09192676901a2422a08a460d31505767436cc744d23dd806559f2a64507"
        "6fa3b58aa99d2f1a4fe39d460f70b5d7f3feea720a232b9861d55e0f16b501319ab5176b12d699585cb561c2db0aa7ca55dda21bd7cbcd56e679047021b19bb7"
        "f574dcac2bce2fc70a39fc286a3d843506f15e5f529c1f8bf2ea7514b1297b7bd3e20fe490359eb1c1c93a376062db09c2b6f443867adb31991e96f50aba0ab2"
        "ef1fdfb3e81566d2f948e1a05d71e4dd488e857e335c3c7d9d721cad685e353fa9d72c82ed03d675d8b71333935203be3453eaa193e837f1220cbebc84e3d12e"
        "4bea6bacad4747999a3f410c6ca923637f151c1f1686104a359e35d7800fffbdbfcd1747253af5a3dfff00b723271a167a56a27ea9ea63f5601758fd7c6cfe57"
        "ae4faeae1d3ad3d96fa4c33b7a3039c02d66c4f95142a46c187f9ab49af08ec6cffaa6b71c9ab7b40af21f66c2bec6b6bf71c57236904f35fa68407a46647d6e"
        "f4c70e16eeaac5ec51ac86febf240954399ec6c7e6bf87c9d3473e33197a93c90992abc52d822c3706476983284a05043517454ca23c4af38886564d3a14d493"
        "9b1f5b424d93c9a703e7aa020c6e41414eb7f8719c36de1e89b4443b4ddbc49af4892bcb929b069069d18d2bd1a5c42f36acc2355951a8d9a47f0dd4bf02e71e"
        "378f5a541631229b944c9ad8ec165fde3a7d3a1b258942243cd955b7e00d0984800a440bdbb2ceb17b2b8a9aa6079c540e38dc92cb1f2a607261445183235adb"
        "abbedea680056f52382ae548b2e4f3f38941e71cff8a78db1fffe18a1b3361039fe76702af69334b7a1e6c303b7652f43698fad1153bb6c374b4c7fb98459ced"
        "7bcd9ed0efc889fb3002c6cd635afe94d8fa6bbbebab076120018021148466798a1d71efea48b9caefbacd1d7d476e98dea2594ac06fd85d6bcaa4cd81f32d1b"
        "378ee767f11631bad21380b00449b17acda43c32bcdf1d77f82012d430219f9b5d80ef9d1891cc86e71da4aa88e12852faf417d5d9b21b9948bc924af11bd720";

static Gost512 xor512(const Gost512& a, const Gost512& b) {
    Gost512 r;
    for (int i = 0; i < 64; ++i) r.b[i] = a.b[i] ^ b.b[i];
    return r;
}

static Gost512 add512(const Gost512& a, const Gost512& b) {
    Gost512 r;
    unsigned carry = 0;
    for (int i = 0; i < 64; ++i) {
        unsigned s = unsigned(a.b[i]) + unsigned(b.b[i]) + carry;
        r.b[i] = uint8_t(s);
        carry = s >> 8;
    }
    return r;
}

static Gost512 from_u64(uint64_t v) {
    Gost512 r{};
    for (int i = 0; i < 8; ++i) r.b[i] = uint8_t(v >> (8 * i));
    return r;
}

static Gost512 S_transform(const Gost512& x) {
    Gost512 r;
    for (int i = 0; i < 64; ++i) r.b[i] = GOST_PI[x.b[i]];
    return r;
}

static Gost512 P_transform(const Gost512& x) {
    Gost512 r;
    for (int i = 0; i < 64; ++i) r.b[i] = x.b[GOST_TAU[i]];
    return r;
}

static Gost512 L_transform(const Gost512& x) {
    Gost512 r;
    for (int k = 0; k < 8; ++k) {
        uint64_t val = 0;
        for (int j = 0; j < 8; ++j) val |= uint64_t(x.b[8 * k + j]) << (8 * j);
        uint64_t out = 0;
        for (int i = 0; i < 64; ++i)
            if ((val >> i) & 1ULL) out ^= GOST_A[63 - i];
        for (int j = 0; j < 8; ++j) r.b[8 * k + j] = uint8_t(out >> (8 * j));
    }
    return r;
}

static Gost512 LPS(const Gost512& x) {
    return L_transform(P_transform(S_transform(x)));
}

static const std::array<Gost512, 12>& gost_constants() {
    static const std::array<Gost512, 12> c = [] {
        std::array<Gost512, 12> res{};
        Bytes raw;
        hexToBytes(GOST_C_HEX, raw);
        for (int i = 0; i < 12; ++i)
            for (int j = 0; j < 64; ++j)
                res[i].b[j] = raw[i * 64 + 63 - j];
        return res;
    }();
    return c;
}

static Gost512 E(const Gost512& K, const Gost512& m) {
    const std::array<Gost512, 12>& c = gost_constants();
    Gost512 state = m;
    Gost512 kcur = K;
    for (int i = 1; i <= 13; ++i) {
        state = xor512(state, kcur);
        if (i < 13) {
            state = LPS(state);
            kcur = LPS(xor512(kcur, c[i - 1]));
        }
    }
    return state;
}

static Gost512 g(const Gost512& N, const Gost512& m, const Gost512& h) {
    Gost512 K = LPS(xor512(h, N));
    Gost512 t = E(K, m);
    t = xor512(t, h);
    t = xor512(t, m);
    return t;
}

static Gost512 gost_block(const Bytes& msg, size_t off) {
    Gost512 m;
    for (int i = 0; i < 64; ++i) m.b[i] = msg[off + 63 - i];
    return m;
}

static Gost512 gost_hash_value(const Bytes& message, const Gost512& iv) {
    Gost512 h = iv;
    Gost512 N{};
    Gost512 epsilon{};

    size_t pos = message.size();
    while (pos >= 64) {
        pos -= 64;
        Gost512 m = gost_block(message, pos);
        h = g(N, m, h);
        N = add512(N, from_u64(512));
        epsilon = add512(epsilon, m);
    }

    Gost512 m{};
    for (size_t i = 0; i < pos; ++i) m.b[pos - 1 - i] = message[i];
    m.b[pos] = 0x01;

    h = g(N, m, h);
    N = add512(N, from_u64(uint64_t(pos) * 8));
    epsilon = add512(epsilon, m);

    Gost512 zero{};
    h = g(zero, N, h);
    h = g(zero, epsilon, h);
    return h;
}

static std::string gost512_to_hex(const Gost512& v) {
    std::ostringstream ss;
    for (int i = 63; i >= 0; --i)
        ss << std::hex << std::setfill('0') << std::setw(2) << int(v.b[i]);
    return ss.str();
}

static std::string gost_hash512(const Bytes& message) {
    Gost512 iv{};
    return gost512_to_hex(gost_hash_value(message, iv));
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

static bool write_file_text(const std::string& name, const std::string& text) {
    std::ofstream f(name, std::ios::binary);
    if (!f) return false;
    f.write(text.data(), std::streamsize(text.size()));
    return true;
}

// ---- directory / file selection helpers ----

// Returns .txt files from a directory, sorted by path.
static std::vector<fs::path> list_files(const fs::path& dir) {
    std::vector<fs::path> files;
    try {
        for (const auto& entry : fs::directory_iterator(dir)) {
            if (!entry.is_regular_file())
                continue;
            std::string ext = entry.path().extension().string();
            for (char& c : ext)
                c = char(std::tolower(static_cast<unsigned char>(c)));
            if (ext == ".txt")
                files.push_back(entry.path());
        }
    } catch (...) {
        // Directory is missing/unreadable; return whatever was collected.
    }
    std::sort(files.begin(), files.end());
    return files;
}

// Shows a numbered list of files and lets the user pick one either by
// number or by typing a file name/path. Returns false on cancel/EOF.
static bool pick_file(const std::vector<fs::path>& files,
                      const fs::path& dir,
                      const std::string& prompt,
                      const std::string& hint,
                      fs::path& chosen) {
    if (files.empty()) {
        std::cout << prompt << "\n  (no files in directory; type a file name) ";
    } else {
        std::cout << prompt << "\n";
        for (size_t i = 0; i < files.size(); ++i)
            std::cout << "  [" << (i + 1) << "] " << files[i].filename().string() << "\n";
        std::cout << hint;
    }

    std::string line;
    if (!std::getline(std::cin, line)) return false;
    line = trim(line);
    if (line.empty()) return false;

    bool all_digits = true;
    for (char c : line)
        if (c < '0' || c > '9') { all_digits = false; break; }

    if (all_digits) {
        try {
            unsigned long long idx = std::stoull(line);
            if (idx >= 1 && idx <= files.size()) {
                chosen = files[idx - 1];
                return true;
            }
        } catch (...) {}
        std::cout << "Invalid number.\n";
        return false;
    }

    fs::path p(line);
    if (p.is_absolute())
        chosen = p;
    else
        chosen = dir / p;
    return true;
}

int main() {
    std::cout << "=== Message Integrity Control ===\n";

    fs::path dir = fs::current_path();
    std::cout << "\nWorking directory: " << dir.string() << "\n";
    std::cout << "Directory to scan (Enter = current): ";
    std::string dir_input;
    if (std::getline(std::cin, dir_input)) {
        dir_input = trim(dir_input);
        if (!dir_input.empty()) {
            fs::path p(dir_input);
            if (!p.is_absolute()) p = dir / p;
            std::error_code ec;
            if (fs::is_directory(p, ec) && !ec) {
                dir = p;
            } else {
                std::cout << "Directory not found: " << dir_input << "\n";
            }
        }
    }

    std::vector<fs::path> files = list_files(dir);
    std::cout << "Files found: " << files.size() << "\n";

    while (true) {
        std::cout << "\n=== Menu ===\n";
        std::cout << "1 - SHA-1\n";
        std::cout << "2 - GOST 34.11-2012 (512-bit)\n";
        std::cout << "3 - Rescan files in directory\n";
        std::cout << "0 - Exit\n";
        std::cout << "Select option (0-3): ";

        std::string mode;
        if (!std::getline(std::cin, mode)) break;
        mode = trim(mode);

        if (mode == "0") break;

        if (mode == "3") {
            files = list_files(dir);
            std::cout << "Files found: " << files.size() << "\n";
            continue;
        }

        if (mode == "1" || mode == "2") {
            fs::path in_path, out_path;

            if (!pick_file(files, dir, "Select input file:",
                           "Enter a number, or type a file name/path: ", in_path)) {
                std::cout << "Cancelled.\n";
                continue;
            }

            if (!pick_file(files, dir, "Select output file:",
                           "Enter a number (to overwrite) or a new file name: ", out_path)) {
                std::cout << "Cancelled.\n";
                continue;
            }

            Bytes message;
            if (!read_file_bytes(in_path.string(), message)) {
                std::cout << "Error reading file: " << in_path.string() << "\n";
                continue;
            }

            std::string hash = (mode == "1") ? sha1(message) : gost_hash512(message);
            if (!write_file_text(out_path.string(), hash + "\n")) {
                std::cout << "Error writing file: " << out_path.string() << "\n";
                continue;
            }
            std::cout << "Hash saved to " << out_path.string() << "\n";
            continue;
        }

        std::cout << "Invalid selection.\n";
    }

    return 0;
}
