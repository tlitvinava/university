#ifndef STB34101_H
#define STB34101_H

// Учебная реализация белорусского стандарта шифрования СТБ 34.101.31-2011.
// Блок: 128 бит (16 байт), ключ: 256 бит (8 слов по 32 бита).
// Все числовые преобразования выполняются над 32-битными словами.

#include <cstdint>
#include <string>
#include <vector>

namespace stb {

// Таблица подстановки H (S-блок 8 -> 8 бит) из методички (Рисунок 2.2)
extern const uint8_t SBOX[256];

class STB34101 {
public:
    STB34101();
    void setKey(const uint8_t key[32]);           // 256 бит
    void setKeyFromHex(const std::string& hex);   // HEX-строка (до 64 символов, при необходимости дополняется нулями)
    void setDefaults();                           // ключ 0x0102030405060708... для тестов

    // Раундовая функция F(a, k) = L(P(S(a ⊞ k)))
    uint32_t F(uint32_t a, uint32_t k) const;

    // Зашифрование/расшифрование одного 128-битного блока (режим простой замены)
    void encryptBlock(const uint8_t in[16], uint8_t out[16]) const;
    void decryptBlock(const uint8_t in[16], uint8_t out[16]) const;

    uint32_t subkeys[8];   // раундовые ключи K1..K8

private:
    uint32_t S(uint32_t x) const;   // побайтовая замена через SBOX
    uint32_t P(uint32_t x) const;   // перестановка пар байт [1,0,3,2]
    uint32_t L(uint32_t x) const;   // циклический сдвиг влево на 11 бит
};

// Вспомогательные функции (порядок байт в слове — big-endian)
uint32_t bytesToWord(const uint8_t b[4]);
void wordToBytes(uint32_t v, uint8_t b[4]);
std::vector<uint8_t> hexToBytes(const std::string& hex);   // HEX -> байты
std::string bytesToHex(const std::vector<uint8_t>& data);  // байты -> HEX

} // namespace stb

#endif