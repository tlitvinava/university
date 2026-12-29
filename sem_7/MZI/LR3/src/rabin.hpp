#ifndef RABIN_HPP
#define RABIN_HPP

#include <vector>

#include "bigint.hpp"

struct RabinKeyPair {
    BigInt n; // открытый ключ
    BigInt p; // закрытый
    BigInt q; // закрытый
};

RabinKeyPair generate_keys(int bits = 256, unsigned int seed = 0);
BigInt encrypt_block(const BigInt& m, const BigInt& n);
std::vector<BigInt> decrypt_block_roots(const BigInt& c, const BigInt& p, const BigInt& q);
// Способ А: выбираем корень, чьё представление в block_bytes байтах
// (big-endian, дополненное слева нулями) начинается с байта marker.
// Возвращает индекс корня, либо -1 если маркер не найден.
int choose_root_index(const std::vector<BigInt>& roots, unsigned char marker, size_t block_bytes);

#endif // RABIN_HPP
