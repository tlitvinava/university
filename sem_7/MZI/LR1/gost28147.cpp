#include "gost28147.h"

#include <algorithm>
#include <cctype>
#include <cstring>
#include <sstream>

namespace gost {

const uint8_t SBOX[8][16] = {
    { 4, 10,  9,  2, 13,  8,  0, 14,  6, 11,  1, 12,  7, 15,  5,  3 },
    {14, 11,  4, 12,  6, 13, 15, 10,  2,  3,  8,  1,  0,  7,  5,  9 },
    { 5,  8,  1, 13, 10,  3,  4,  2, 14, 15, 12,  7,  6,  0,  9, 11 },
    { 7, 13, 10,  1,  0,  8,  9, 15, 14,  4,  6, 12, 11,  2,  5,  3 },
    { 6, 12,  7,  1,  5, 15, 13,  8,  4, 10,  9, 14,  0,  3, 11,  2 },
    { 4, 11, 10,  0,  7,  2,  1, 13,  3,  6,  8,  5,  9, 12, 15, 14 },
    {13, 11,  4,  1,  3, 15,  5,  9,  0, 10, 14,  7,  6,  8,  2, 12 },
    { 1, 15, 13,  0,  5,  7, 10,  4,  9,  2,  3, 14,  6, 11,  8, 12 }
};

static const uint8_t ENC_ORDER[32] = {
    0,1,2,3,4,5,6,7,
    0,1,2,3,4,5,6,7,
    0,1,2,3,4,5,6,7,
    7,6,5,4,3,2,1,0
};

static const uint8_t DEC_ORDER[32] = {
    0,1,2,3,4,5,6,7,
    7,6,5,4,3,2,1,0,
    7,6,5,4,3,2,1,0,
    7,6,5,4,3,2,1,0
};

GOST28147::GOST28147() {
    setDefaults();
}

void GOST28147::setDefaults() {
    for (int i = 0; i < 32; i++)
        subkeys[i / 4] = 0;
    uint8_t k[32];
    for (int i = 0; i < 32; i++) k[i] = (uint8_t)(i + 1);
    setKey(k);
}

void GOST28147::setKey(const uint8_t key[32]) {
    for (int i = 0; i < 8; i++) {
        uint32_t v = 0;
        for (int j = 0; j < 4; j++) {
            v <<= 8;
            v |= key[i * 4 + j];
        }
        subkeys[i] = v;
    }
}

void GOST28147::setSubkeysFrom(const uint32_t k[8]) {
    for (int i = 0; i < 8; i++) subkeys[i] = k[i];
}

void GOST28147::setKeyFromHex(const std::string& hex) {
    std::string clean;
    for (char c : hex) {
        if (isxdigit((unsigned char)c)) clean.push_back(c);
    }
    while (clean.size() < 64) clean.insert(clean.begin(), '0');
    if (clean.size() > 64) clean = clean.substr(clean.size() - 64);

    std::vector<uint8_t> bytes = hexToBytes(clean);
    setKey(bytes.data());
}

uint32_t GOST28147::rundum(uint32_t x, uint32_t key) const {
    uint32_t a = x + key;
    uint32_t y = 0;
    for (int i = 0; i < 8; i++) {
        int nib = (a >> (4 * i)) & 0xF;
        uint32_t sub = SBOX[i][nib] & 0xF;
        y |= (sub << (4 * i));
    }
    return (y << 11) | (y >> (32 - 11));
}

uint64_t GOST28147::coreCycle(uint64_t block, const uint8_t order[32], bool encrypt) const {
    uint32_t n1 = (uint32_t)(block & 0xFFFFFFFF);
    uint32_t n2 = (uint32_t)((block >> 32) & 0xFFFFFFFF);
    for (int i = 0; i < 32; i++) {
        uint32_t k = subkeys[order[i]];
        if (encrypt) {
            uint32_t f = rundum(n2, k);
            uint32_t newN2 = n1 ^ f;
            n1 = n2;
            n2 = newN2;
        } else {
            uint32_t f = rundum(n1, k);
            uint32_t newN1 = n2 ^ f;
            uint32_t newN2 = n1;
            n1 = newN1;
            n2 = newN2;
        }
    }
    return ((uint64_t)n2 << 32) | n1;
}

uint64_t GOST28147::encryptBlock(uint64_t block) const {
    return coreCycle(block, ENC_ORDER, true);
}

uint64_t GOST28147::decryptBlock(uint64_t block) const {
    return coreCycle(block, DEC_ORDER, false);
}

uint64_t GOST28147::encryptBlock(uint64_t block, const uint32_t keys[8]) const {
    uint32_t saved[8];
    for (int i = 0; i < 8; i++) saved[i] = subkeys[i];
    const_cast<GOST28147*>(this)->setSubkeysFrom(keys);
    uint64_t r = encryptBlock(block);
    const_cast<GOST28147*>(this)->setSubkeysFrom(saved);
    return r;
}

void bytesToBlock(const uint8_t b[8], uint64_t& out) {
    out = 0;
    for (int i = 0; i < 8; i++) {
        out <<= 8;
        out |= b[i];
    }
}

void blockToBytes(uint64_t in, uint8_t b[8]) {
    for (int i = 7; i >= 0; i--) {
        b[i] = (uint8_t)(in & 0xFF);
        in >>= 8;
    }
}

std::vector<uint8_t> hexToBytes(const std::string& hex) {
    std::vector<uint8_t> out;
    for (size_t i = 0; i + 1 < hex.size(); i += 2) {
        auto hv = [](char c) -> int {
            c = (char)tolower((unsigned char)c);
            if (c >= '0' && c <= '9') return c - '0';
            return c - 'a' + 10;
        };
        out.push_back((uint8_t)((hv(hex[i]) << 4) | hv(hex[i + 1])));
    }
    return out;
}

std::string bytesToHex(const std::vector<uint8_t>& data) {
    static const char* hexd = "0123456789ABCDEF";
    std::string out;
    out.reserve(data.size() * 2);
    for (uint8_t b : data) {
        out.push_back(hexd[(b >> 4) & 0xF]);
        out.push_back(hexd[b & 0xF]);
    }
    return out;
}

} // namespace gost
