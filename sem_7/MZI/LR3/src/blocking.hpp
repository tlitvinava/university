#ifndef BLOCKING_HPP
#define BLOCKING_HPP

#include <iosfwd>
#include <vector>
#include <cstdint>

#include "bigint.hpp"

// Если передан log != nullptr, печатает в него блоки (шифротекст,
// все 4 корня и выбранный корень) — по требованию ТЗ (п.9).
std::vector<BigInt> encrypt_bytes(const std::vector<unsigned char>& data, const BigInt& n,
                                  unsigned char marker = 0xFF, std::ostream* log = nullptr);
std::vector<unsigned char> decrypt_bytes(const std::vector<BigInt>& cipher, const BigInt& p, const BigInt& q,
                                         unsigned char marker = 0xFF, std::ostream* log = nullptr);

#endif // BLOCKING_HPP

