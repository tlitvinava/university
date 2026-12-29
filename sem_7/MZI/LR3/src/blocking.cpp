#include "blocking.hpp"
#include "rabin.hpp"

#include <algorithm>
#include <ostream>
#include <string>

namespace {

std::string to_hex(const BigInt& x) {
    auto b = x.to_bytes_be();
    std::string s;
    const char* hex = "0123456789ABCDEF";
    for (unsigned char c : b) {
        s.push_back(hex[(c >> 4) & 0x0F]);
        s.push_back(hex[c & 0x0F]);
    }
    if (s.empty()) s = "00";
    return s;
}

// размер блока в байтах (общий для шифрования и расшифрования)
// m = маркер(1 байт) || payload(bb-1 байт) < 2^(8*bb) <= 2^(bitlen(n)-1) <= n
size_t block_bytes_for(const BigInt& n) {
    int nbl = n.bit_length();
    if (nbl <= 8) return 1;
    size_t bb = (size_t)((nbl - 1) / 8);   // floor((bitlen-1)/8)
    return bb == 0 ? 1 : bb;
}

} // namespace

std::vector<BigInt> encrypt_bytes(const std::vector<unsigned char>& data, const BigInt& n,
                                  unsigned char marker, std::ostream* log) {
    std::vector<BigInt> blocks;
    size_t block_bytes = block_bytes_for(n);
    size_t payload_len = block_bytes - 1;
    if (payload_len == 0) {
        // крайне маленький n: шифруем по одному байту (без гарантии m < n)
        payload_len = 1;
    }
    for (size_t i = 0; i < data.size(); i += payload_len) {
        std::vector<unsigned char> mbytes;
        mbytes.push_back(marker);
        size_t take = std::min(payload_len, data.size() - i);
        for (size_t j = 0; j < take; ++j)
            mbytes.push_back(data[i + j]);
        // последний блок дополняется нулями сзади (стандартный padding),
        // обрезка до исходной длины выполняется при расшифровании
        while (mbytes.size() < block_bytes)
            mbytes.push_back(0);
        BigInt m(mbytes);
        BigInt c = encrypt_block(m, n);
        blocks.push_back(c);
        if (log) {
            *log << "  m[" << blocks.size() - 1 << "] = 0x" << to_hex(m)
                 << "  ->  c = 0x" << to_hex(c) << "\n";
        }
    }
    return blocks;
}

std::vector<unsigned char> decrypt_bytes(const std::vector<BigInt>& cipher, const BigInt& p, const BigInt& q,
                                         unsigned char marker, std::ostream* log) {
    std::vector<unsigned char> result;
    const BigInt n = p * q;
    size_t block_bytes = block_bytes_for(n);
    for (size_t bi = 0; bi < cipher.size(); ++bi) {
        const BigInt& c = cipher[bi];
        auto roots = decrypt_block_roots(c, p, q);
        int idx = choose_root_index(roots, marker, block_bytes);
        if (log) {
            *log << "  c[" << bi << "] = 0x" << to_hex(c) << "  корни: ";
            for (size_t k = 0; k < roots.size(); ++k) {
                *log << (k ? ", " : "") << (k == 0 ? "r=" : k == 1 ? "-r=" : k == 2 ? "s=" : "-s=")
                     << "0x" << to_hex(roots[k]);
            }
            *log << "\n       выбран корень №" << (idx < 0 ? 0 : idx);
            if (idx < 0) *log << " (маркер не найден, взят первый)";
            *log << "\n";
        }
        if (idx < 0) idx = 0;
        auto mbytes = roots[(size_t)idx].to_bytes_be();
        if (mbytes.size() < block_bytes)
            mbytes.insert(mbytes.begin(), block_bytes - mbytes.size(), 0);
        // после маркера — ровно block_bytes-1 байт полезных данных
        if (mbytes.size() >= block_bytes)
            result.insert(result.end(), mbytes.begin() + 1, mbytes.begin() + (std::ptrdiff_t)block_bytes);
    }
    return result;
}
