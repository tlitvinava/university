#include "modes_stb.h"

#include <algorithm>

namespace modes {

std::vector<uint8_t> simpleSubstitutionEncrypt(const stb::STB34101& c, const std::vector<uint8_t>& data) {
    std::vector<uint8_t> padded = data;
    size_t rem = padded.size() % 16;
    if (rem != 0) padded.insert(padded.end(), 16 - rem, 0);

    std::vector<uint8_t> out(padded.size());
    for (size_t i = 0; i < padded.size(); i += 16)
        c.encryptBlock(&padded[i], &out[i]);
    return out;
}

std::vector<uint8_t> simpleSubstitutionDecrypt(const stb::STB34101& c, const std::vector<uint8_t>& data) {
    size_t n = data.size() - (data.size() % 16);
    std::vector<uint8_t> out(n);
    for (size_t i = 0; i < n; i += 16)
        c.decryptBlock(&data[i], &out[i]);
    return out;
}

namespace {

// Общая реализация CFB: шифрование и расшифрование отличаются только источником
// обратной связи (зашифрованный блок или исходный шифртекст).
std::vector<uint8_t> cfbCore(const stb::STB34101& c, const std::vector<uint8_t>& data,
                             const std::vector<uint8_t>& sync, bool encryptMode) {
    uint8_t prev[16] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
    size_t cpy = sync.size() > 16 ? 16 : sync.size();
    for (size_t i = 0; i < cpy; i++) prev[i] = sync[i];

    std::vector<uint8_t> out(data.size());
    for (size_t i = 0; i < data.size(); i += 16) {
        size_t len = std::min<size_t>(16, data.size() - i);   // последний блок может быть короче

        // G = зашифрование предыдущего блока Y_{i-1}; берём левые 16 байт
        uint8_t gamma[16];
        c.encryptBlock(prev, gamma);

        // Y_i = X_i ⊕ G
        for (size_t j = 0; j < len; j++)
            out[i + j] = data[i + j] ^ gamma[j];

        // обратная связь по шифртексту: при шифровании это выходной блок,
        // при расшифровании — входной (тот же шифртекст)
        const uint8_t* fb = encryptMode ? &out[i] : &data[i];
        for (size_t j = 0; j < len; j++) prev[j] = fb[j];
    }
    return out;
}

} // namespace

std::vector<uint8_t> cfbEncrypt(const stb::STB34101& c, const std::vector<uint8_t>& data,
                                const std::vector<uint8_t>& sync) {
    return cfbCore(c, data, sync, true);
}

std::vector<uint8_t> cfbDecrypt(const stb::STB34101& c, const std::vector<uint8_t>& data,
                                const std::vector<uint8_t>& sync) {
    return cfbCore(c, data, sync, false);
}

} // namespace modes