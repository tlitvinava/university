#include <cstdio>
#include <cstdint>
#include <string>
#include <vector>

#include "modes_stb.h"
#include "stb34101.h"

using namespace stb;

// Проверка: dec(enc(x)) == x для отдельных 128-битных блоков, при этом enc(x) != x
static bool roundTrip128(const STB34101& c) {
    const char* hexs[] = {
        "00000000000000000000000000000000",
        "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF",
        "0102030405060708090A0B0C0D0E0F10",
        "123456789ABCDEF01011121314151617",
        "DEADBEEFCAFEBABE0123456789ABCDEF"
    };
    bool ok = true;
    for (const char* h : hexs) {
        std::vector<uint8_t> in = hexToBytes(h);
        uint8_t enc[16], dec[16];
        c.encryptBlock(in.data(), enc);
        c.decryptBlock(enc, dec);

        bool good = true, changed = false;
        for (int i = 0; i < 16; i++) {
            if (dec[i] != in[i]) good = false;
            if (enc[i] != in[i]) changed = true;
        }
        std::string encHex = bytesToHex(std::vector<uint8_t>(enc, enc + 16));
        std::printf("%s -> enc=%s  %s\n", h, encHex.c_str(),
                    (good && changed) ? "OK" : "FAIL");
        ok = ok && good && changed;
    }
    return ok;
}

// Проверка режимов на сообщении произвольной длины
static bool modesRT(const STB34101& c) {
    std::string msg = "Hello, Belarus! Welcome to STB 34.101.31-2011 lab. Гамма-тест.";
    std::vector<uint8_t> data(msg.begin(), msg.end());

    std::vector<uint8_t> enc1 = modes::simpleSubstitutionEncrypt(c, data);
    std::vector<uint8_t> dec1 = modes::simpleSubstitutionDecrypt(c, enc1);
    bool ok1 = dec1.size() >= data.size() && (enc1.size() % 16) == 0;
    for (size_t i = 0; i < data.size() && ok1; i++)
        if (dec1[i] != data[i]) ok1 = false;
    std::printf("simpleSubstitution round-trip: %s\n", ok1 ? "OK" : "FAIL");

    std::vector<uint8_t> sync = hexToBytes("0102030405060708090A0B0C0D0E0F10");
    bool ok2 = true;
    for (size_t len = 0; len <= data.size() + 5; len++) {
        std::vector<uint8_t> sub(data.begin(), data.begin() + len);
        std::vector<uint8_t> e = modes::cfbEncrypt(c, sub, sync);
        std::vector<uint8_t> d = modes::cfbDecrypt(c, e, sync);
        if (e.size() != sub.size() || d.size() != sub.size()) { ok2 = false; break; }
        for (size_t i = 0; i < sub.size(); i++)
            if (d[i] != sub[i]) { ok2 = false; break; }
    }
    std::printf("CFB round-trip (длины 0..%zu): %s\n", data.size() + 5, ok2 ? "OK" : "FAIL");
    return ok1 && ok2;
}

int main() {
    STB34101 c;
    c.setDefaults();
    printf("Ключ по умолчанию: 0102030405060708090A0B0C0D0E0F101112131415161718191A1B1C1D1E1F20\n");
    printf("SBOX[0]=0x%02X SBOX[255]=0x%02X\n", SBOX[0], SBOX[255]);

    bool r1 = roundTrip128(c);
    bool r2 = modesRT(c);
    printf("\nALL: %s\n", (r1 && r2) ? "OK" : "FAIL");
    return (r1 && r2) ? 0 : 1;
}