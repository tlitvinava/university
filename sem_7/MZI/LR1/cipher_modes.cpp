#include "cipher_modes.h"

using namespace gost;

namespace modes {

static std::vector<uint8_t> padToBlock(const std::vector<uint8_t>& data, size_t blockSize) {
    std::vector<uint8_t> out = data;
    size_t rem = out.size() % blockSize;
    if (rem != 0) out.insert(out.end(), blockSize - rem, 0);
    return out;
}

std::vector<uint8_t> simpleSubstitutionEncrypt(const GOST28147& c, const std::vector<uint8_t>& data) {
    std::vector<uint8_t> padded = padToBlock(data, 8);
    std::vector<uint8_t> out(padded.size());
    for (size_t i = 0; i < padded.size(); i += 8) {
        uint64_t blk;
        bytesToBlock(&padded[i], blk);
        uint64_t enc = c.encryptBlock(blk);
        blockToBytes(enc, &out[i]);
    }
    return out;
}

std::vector<uint8_t> simpleSubstitutionDecrypt(const GOST28147& c, const std::vector<uint8_t>& data) {
    std::vector<uint8_t> out(data.size());
    size_t n = data.size() - (data.size() % 8);
    for (size_t i = 0; i < n; i += 8) {
        uint64_t blk;
        bytesToBlock(&data[i], blk);
        uint64_t dec = c.decryptBlock(blk);
        blockToBytes(dec, &out[i]);
    }
    return out;
}

std::vector<uint8_t> gammirovanie(const GOST28147& c, const std::vector<uint8_t>& data,
                                  const std::vector<uint8_t>& initVector) {
    uint8_t iv[8] = {0,0,0,0,0,0,0,0};
    size_t cpy = initVector.size() > 8 ? 8 : initVector.size();
    for (size_t i = 0; i < cpy; i++) iv[i] = initVector[i];

    uint64_t reg;
    bytesToBlock(iv, reg);
    reg = c.encryptBlock(reg);

    std::vector<uint8_t> out = data;
    for (size_t i = 0; i < data.size(); ) {
        uint8_t gamma[8];
        blockToBytes(reg, gamma);
        for (int j = 0; j < 8 && i < data.size(); j++, i++) {
            out[i] = data[i] ^ gamma[j];
        }
        uint32_t n1 = (uint32_t)(reg & 0xFFFFFFFF);
        uint32_t n2 = (uint32_t)((reg >> 32) & 0xFFFFFFFF);
        uint32_t s = n1 + n2;
        reg = ((uint64_t)n1 << 32) | s;
        reg = c.encryptBlock(reg);
    }
    return out;
}

static std::vector<uint8_t> feedbackCore(const GOST28147& c, const std::vector<uint8_t>& data,
                                         const std::vector<uint8_t>& initVector, bool encryptMode) {
    uint8_t iv[8] = {0,0,0,0,0,0,0,0};
    size_t cpy = initVector.size() > 8 ? 8 : initVector.size();
    for (size_t i = 0; i < cpy; i++) iv[i] = initVector[i];

    std::vector<uint8_t> padded = padToBlock(data, 8);

    uint64_t prev;
    bytesToBlock(iv, prev);

    std::vector<uint8_t> out(padded.size());
    for (size_t i = 0; i < padded.size(); i += 8) {
        uint64_t gamma = c.encryptBlock(prev);
        uint8_t gb[8];
        blockToBytes(gamma, gb);
        for (int j = 0; j < 8; j++)
            out[i + j] = padded[i + j] ^ gb[j];
        if (encryptMode)
            bytesToBlock(&out[i], prev);
        else
            bytesToBlock(&padded[i], prev);
    }
    return out;
}

std::vector<uint8_t> gammirovanieFeedbackEncrypt(const GOST28147& c, const std::vector<uint8_t>& data,
                                                 const std::vector<uint8_t>& initVector) {
    return feedbackCore(c, data, initVector, true);
}

std::vector<uint8_t> gammirovanieFeedbackDecrypt(const GOST28147& c, const std::vector<uint8_t>& data,
                                                 const std::vector<uint8_t>& initVector) {
    return feedbackCore(c, data, initVector, false);
}

static uint64_t imitCycle16(const GOST28147& c, uint64_t block) {
    uint64_t enc = c.encryptBlock(block);
    return enc & 0xFFFFFFFFULL;
}

std::vector<uint8_t> imitovstavka(const GOST28147& c, const std::vector<uint8_t>& data) {
    std::vector<uint8_t> padded = padToBlock(data, 8);
    if (padded.empty()) padded.assign(8, 0);

    uint64_t acc = 0;
    for (size_t i = 0; i < padded.size(); i += 8) {
        uint64_t blk;
        bytesToBlock(&padded[i], blk);
        uint64_t y = imitCycle16(c, (blk & 0xFFFFFFFFULL));
        acc ^= (uint32_t)y;
        acc &= 0xFFFFFFFFULL;
    }
    std::vector<uint8_t> out(4);
    for (int i = 3; i >= 0; i--) { out[i] = (uint8_t)(acc & 0xFF); acc >>= 8; }
    return out;
}

} // namespace modes