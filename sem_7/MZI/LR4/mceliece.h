#ifndef MCELIECE_H
#define MCELIECE_H

// Учебная реализация криптосистемы Мак-Элиса на основе кода Хэмминга (7,4,3).
// Ключевое пространство: K=4 информационных бита, N=7 кодовых бит, T=1 исправляемая ошибка.

#include <cstdint>
#include <vector>
#include <random>

#include "matrix.h"

namespace mceliece {

using u8 = uint8_t;
using u32 = uint32_t;

constexpr int N = 7;
constexpr int K = 4;
constexpr int T = 1;

struct McElieceKey {
    matrix::Matrix S;    // случайная обратимая (K x K)
    matrix::Matrix G;    // исходная порождающая матрица (K x N)
    matrix::Matrix P;    // матрица перестановки (N x N)
    matrix::Matrix G1;   // открытый ключ G1 = S * G * P
    matrix::Matrix Sinv; // S^-1 (закрытая)
    matrix::Matrix Pinv; // P^-1 (закрытая)
};

McElieceKey generate_key(std::mt19937& gen);

std::vector<u8> encrypt_block(const std::vector<u8>& message,
                              const McElieceKey& key,
                              std::mt19937& gen);
bool decrypt_block(const std::vector<u8>& ciphertext,
                   const McElieceKey& key,
                   std::vector<u8>& message);

std::vector<u8> encrypt_file(const std::vector<u8>& data, const McElieceKey& key);
std::vector<u8> decrypt_file(const std::vector<u8>& data, const McElieceKey& key);

} // namespace mceliece

#endif
