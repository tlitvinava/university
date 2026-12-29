#ifndef GOST28147_H
#define GOST28147_H

#include <cstdint>
#include <string>
#include <vector>

namespace gost {

extern const uint8_t SBOX[8][16];

class GOST28147 {
public:
    GOST28147();
    void setKey(const uint8_t key[32]);
    void setKeyFromHex(const std::string& hex);
    void setDefaults();

    uint64_t encryptBlock(uint64_t block) const;
    uint64_t decryptBlock(uint64_t block) const;

    uint64_t encryptBlock(uint64_t block, const uint32_t keys[8]) const;

    uint64_t coreCycle(uint64_t block, const uint8_t order[32], bool encrypt) const;

    uint32_t subkeys[8];

    void setSubkeysFrom(const uint32_t k[8]);

private:
    uint32_t rundum(uint32_t x, uint32_t key) const;
};

void bytesToBlock(const uint8_t b[8], uint64_t& out);
void blockToBytes(uint64_t in, uint8_t b[8]);
std::vector<uint8_t> hexToBytes(const std::string& hex);
std::string bytesToHex(const std::vector<uint8_t>& data);

} // namespace gost

#endif
