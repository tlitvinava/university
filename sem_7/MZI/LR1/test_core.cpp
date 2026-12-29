#include <cstdio>
#include <cstdint>
#include "gost28147.h"

int main() {
    gost::GOST28147 c;
    uint8_t key[32];
    for (int i = 0; i < 32; i++) key[i] = (uint8_t)(i + 1);
    c.setKey(key);

    uint64_t m = 0x0000000100000002ULL;
    uint64_t e = c.encryptBlock(m);
    uint64_t d = c.decryptBlock(e);
    std::printf("m   = %016llX\n", (unsigned long long)m);
    std::printf("enc = %016llX\n", (unsigned long long)e);
    std::printf("dec = %016llX\n", (unsigned long long)d);
    std::printf("single: %s\n", d == m ? "OK" : "FAIL");

    uint64_t tests[4] = { 0, 0xFFFFFFFFFFFFFFFFULL, 0x123456789ABCDEF0ULL, 0xDEADBEEFCAFEBABEULL };
    for (uint64_t t : tests) {
        uint64_t e2 = c.encryptBlock(t);
        uint64_t d2 = c.decryptBlock(e2);
        std::printf("t=%016llX -> %s\n", (unsigned long long)t, d2 == t ? "OK" : "FAIL");
    }
    return 0;
}
