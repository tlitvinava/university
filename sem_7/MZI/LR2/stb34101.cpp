#include "stb34101.h"

#include <cctype>

namespace stb {

// Таблица подстановки H, индекса по входному байту 0..255
const uint8_t SBOX[256] = {
    0xFC, 0xEE, 0xDD, 0x11, 0xCF, 0x6E, 0x31, 0x16, 0xFB, 0xC4, 0xFA, 0xDA, 0x23, 0xC5, 0x04, 0x4D,
    0xE9, 0x77, 0xF0, 0xDB, 0x93, 0x2E, 0x99, 0xBA, 0x17, 0x36, 0xF1, 0xBB, 0x14, 0xCD, 0x5F, 0xC1,
    0xF9, 0x18, 0x65, 0x5A, 0xE2, 0x5C, 0xEF, 0x21, 0x81, 0x1C, 0x3C, 0x42, 0x8B, 0x01, 0x8E, 0x4F,
    0x05, 0x84, 0x02, 0xAE, 0xE3, 0x6A, 0x8F, 0xA0, 0x06, 0x0B, 0xED, 0x98, 0x7F, 0xD4, 0xD3, 0x1F,
    0xEB, 0x34, 0x2C, 0x51, 0xEA, 0xC8, 0x48, 0xAB, 0xF2, 0x2A, 0x68, 0xA2, 0xFD, 0x3A, 0xCE, 0xCC,
    0xB5, 0x70, 0x0E, 0x56, 0x08, 0x0C, 0x76, 0x12, 0xBF, 0x72, 0x13, 0x47, 0x9C, 0xB7, 0x5D, 0x87,
    0x15, 0xA1, 0x96, 0x29, 0x10, 0x7B, 0x9A, 0xC7, 0xF3, 0x91, 0x78, 0x6F, 0x9D, 0x9E, 0xB2, 0xB1,
    0x32, 0x75, 0x19, 0x3D, 0xFF, 0x35, 0x8A, 0x7E, 0x6D, 0x54, 0xC6, 0x80, 0xC3, 0xBD, 0x0D, 0x57,
    0xDF, 0xF5, 0x24, 0xA9, 0x3E, 0xA8, 0x43, 0xC9, 0xD7, 0x79, 0xD6, 0xF6, 0x7C, 0x22, 0xB9, 0x03,
    0xE0, 0x0F, 0xEC, 0xDE, 0x7A, 0x94, 0xB0, 0xBC, 0xDC, 0xE8, 0x28, 0x50, 0x4E, 0x33, 0x0A, 0x4A,
    0xA7, 0x97, 0x60, 0x73, 0x1E, 0x00, 0x62, 0x44, 0x1A, 0xB8, 0x38, 0x82, 0x64, 0x9F, 0x26, 0x41,
    0xAD, 0x45, 0x46, 0x92, 0x27, 0x5E, 0x55, 0x2F, 0x8C, 0xA3, 0xA5, 0x7D, 0x69, 0xD5, 0x95, 0x3B,
    0x07, 0x58, 0xB3, 0x40, 0x86, 0xAC, 0x1D, 0xF7, 0x30, 0x37, 0x6B, 0xE4, 0x88, 0xD9, 0xE7, 0x89,
    0xE1, 0x1B, 0x83, 0x49, 0x4C, 0x3F, 0xF8, 0xFE, 0x8D, 0x53, 0xAA, 0x90, 0xCA, 0xD8, 0x85, 0x61,
    0x20, 0x71, 0x67, 0xA4, 0x2D, 0x2B, 0x09, 0x5B, 0xCB, 0x9B, 0x25, 0xD0, 0xBE, 0xE5, 0x6C, 0x52,
    0x59, 0xA6, 0x74, 0xD2, 0xE6, 0xF4, 0xB4, 0xC0, 0xD1, 0x66, 0xAF, 0xC2, 0x39, 0x4B, 0x63, 0xB6
};

STB34101::STB34101() {
    setDefaults();
}

void STB34101::setDefaults() {
    uint8_t key[32];
    for (int i = 0; i < 32; i++) key[i] = (uint8_t)(i + 1);
    setKey(key);
}

void STB34101::setKey(const uint8_t key[32]) {
    for (int i = 0; i < 8; i++)
        subkeys[i] = bytesToWord(key + i * 4);
}

void STB34101::setKeyFromHex(const std::string& hex) {
    std::string clean;
    for (char c : hex) {
        if (isxdigit((unsigned char)c)) clean.push_back((char)tolower((unsigned char)c));
    }
    // дополним до 64 шестнадцатеричных символов (32 байта)
    while (clean.size() < 64) clean.insert(clean.begin(), '0');
    if (clean.size() > 64) clean = clean.substr(clean.size() - 64);

    std::vector<uint8_t> bytes = hexToBytes(clean);
    setKey(bytes.data());
}

uint32_t STB34101::S(uint32_t x) const {
    // замена каждого байта через SBOX: y[i] = SBOX[x[i]]
    uint32_t y = 0;
    for (int i = 0; i < 4; i++) {
        uint8_t b = (uint8_t)((x >> (8 * i)) & 0xFF);
        y |= ((uint32_t)SBOX[b]) << (8 * i);
    }
    return y;
}

uint32_t STB34101::P(uint32_t x) const {
    // перестановка пар байт: [1,0,3,2]
    uint8_t b[4], c[4];
    for (int i = 0; i < 4; i++) b[i] = (uint8_t)((x >> (8 * i)) & 0xFF);
    c[0] = b[1]; c[1] = b[0];
    c[2] = b[3]; c[3] = b[2];
    uint32_t y = 0;
    for (int i = 0; i < 4; i++) y |= ((uint32_t)c[i]) << (8 * i);
    return y;
}

uint32_t STB34101::L(uint32_t x) const {
    // циклический сдвиг 32-битного слова влево на 11 бит
    return (x << 11) | (x >> (32 - 11));
}

uint32_t STB34101::F(uint32_t a, uint32_t k) const {
    // F(a, k) = L(P(S(a ⊞ k))), где ⊞ — сложение по модулю 2^32
    return L(P(S(a + k)));
}

void STB34101::encryptBlock(const uint8_t in[16], uint8_t out[16]) const {
    uint32_t a = bytesToWord(in + 0);
    uint32_t b = bytesToWord(in + 4);
    uint32_t c = bytesToWord(in + 8);
    uint32_t d = bytesToWord(in + 12);

    for (int i = 0; i < 8; i++) {   // раунды 1..8, ключи K1..K8
        uint32_t t = F(a, subkeys[i]);
        b ^= t;   
        c ^= t;   
        d ^= t;   
        uint32_t olda = a;
        a = b; b = c; c = d; d = olda;   // ротация (a,b,c,d) = (b,c,d,a)
    }

    wordToBytes(b, out + 0);
    wordToBytes(d, out + 4);
    wordToBytes(a, out + 8);
    wordToBytes(c, out + 12);
}

void STB34101::decryptBlock(const uint8_t in[16], uint8_t out[16]) const {
    uint32_t c1 = bytesToWord(in + 0);
    uint32_t c2 = bytesToWord(in + 4);
    uint32_t c3 = bytesToWord(in + 8);
    uint32_t c4 = bytesToWord(in + 12);

    uint32_t a = c3, b = c1, c = c4, d = c2;

    for (int i = 7; i >= 0; i--) {   // раунды 8..1, ключи K8..K1
        uint32_t t = F(d, subkeys[i]);
        uint32_t na = d;
        uint32_t nb = a ^ t;
        uint32_t nc = b ^ t;
        uint32_t nd = c ^ t;
        a = na; b = nb; c = nc; d = nd;
    }

    wordToBytes(a, out + 0);
    wordToBytes(b, out + 4);
    wordToBytes(c, out + 8);
    wordToBytes(d, out + 12);
}

uint32_t bytesToWord(const uint8_t b[4]) {
    return ((uint32_t)b[0] << 24) |
           ((uint32_t)b[1] << 16) |
           ((uint32_t)b[2] << 8)  |
           (uint32_t)b[3];
}

void wordToBytes(uint32_t v, uint8_t b[4]) {
    b[0] = (uint8_t)(v >> 24);
    b[1] = (uint8_t)(v >> 16);
    b[2] = (uint8_t)(v >> 8);
    b[3] = (uint8_t)v;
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
    std::string s;
    s.reserve(data.size() * 2);
    for (uint8_t b : data) {
        s.push_back(hexd[(b >> 4) & 0xF]);
        s.push_back(hexd[b & 0xF]);
    }
    return s;
}

} 