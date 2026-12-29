#include "mceliece.h"

#include <algorithm>

namespace mceliece {

namespace {

// Исходная порождающая матрица кода Хэмминга (7,4,3) в систематическом виде.
const u8 G_ORG[K][N] = {
        {1, 0, 0, 0, 1, 1, 0},
        {0, 1, 0, 0, 1, 0, 1},
        {0, 0, 1, 0, 0, 1, 1},
        {0, 0, 0, 1, 1, 1, 1}
};

// Проверочная матрица (для вычисления синдрома и локализации ошибки).
const u8 H_ORG[N - K][N] = {
        {1, 1, 0, 1, 1, 0, 0},
        {1, 0, 1, 1, 0, 1, 0},
        {0, 1, 1, 1, 0, 0, 1}
};

// Декодирование принятого слова кода Хэмминга (7,4,3) с исправлением одной ошибки.
bool hamming_decode(const std::vector<u8>& received, std::vector<u8>& message) {
    std::vector<u8> syndrome(N - K, 0);
    for (int i = 0; i < N - K; ++i)
        for (int j = 0; j < N; ++j)
            syndrome[i] ^= H_ORG[i][j] & received[j];

    bool has_error = false;
    for (u8 s : syndrome) if (s) has_error = true;

    std::vector<u8> corrected = received;
    if (has_error) {
        int error_pos = -1;
        for (int j = 0; j < N; ++j) {
            bool match = true;
            for (int i = 0; i < N - K; ++i)
                if (H_ORG[i][j] != syndrome[i]) { match = false; break; }
            if (match) { error_pos = j; break; }
        }
        if (error_pos == -1) return false;
        corrected[error_pos] ^= 1;
    }

    message.resize(K);
    for (int i = 0; i < K; ++i) message[i] = corrected[i];
    return true;
}

} // namespace

McElieceKey generate_key(std::mt19937& gen) {
    McElieceKey key;

    key.G = matrix::Matrix(K, N);
    for (int i = 0; i < K; ++i)
        for (int j = 0; j < N; ++j)
            key.G.at(i, j) = G_ORG[i][j];

    key.S = matrix::generate_random_invertible(K, gen);
    matrix::matinv(key.S, key.Sinv);

    key.P = matrix::generate_permutation(N, gen);
    matrix::matinv(key.P, key.Pinv);

    matrix::Matrix SG = matrix::matmul(key.S, key.G);
    key.G1 = matrix::matmul(SG, key.P);

    return key;
}

std::vector<u8> encrypt_block(const std::vector<u8>& message,
                              const McElieceKey& key,
                              std::mt19937& gen) {
    std::vector<u8> C(N, 0);
    for (int j = 0; j < N; ++j)
        for (int i = 0; i < K; ++i)
            C[j] ^= message[i] & key.G1.at(i, j);

    std::vector<int> positions(N);
    for (int i = 0; i < N; ++i) positions[i] = i;
    std::shuffle(positions.begin(), positions.end(), gen);

    for (int e = 0; e < T; ++e) {
        C[positions[e]] ^= 1;
    }
    return C;
}

bool decrypt_block(const std::vector<u8>& ciphertext,
                   const McElieceKey& key,
                   std::vector<u8>& message) {
    if ((int)ciphertext.size() != N) return false;

    std::vector<u8> C1(N, 0);
    for (int j = 0; j < N; ++j)
        for (int i = 0; i < N; ++i)
            C1[j] ^= ciphertext[i] & key.Pinv.at(i, j);

    std::vector<u8> M1;
    if (!hamming_decode(C1, M1)) return false;

    message.assign(K, 0);
    for (int j = 0; j < K; ++j)
        for (int i = 0; i < K; ++i)
            message[j] ^= M1[i] & key.Sinv.at(i, j);
    return true;
}

std::vector<u8> encrypt_file(const std::vector<u8>& data, const McElieceKey& key) {
    std::vector<u8> out;

    u32 orig_len = (u32)data.size();
    for (int i = 0; i < 4; ++i) {
        out.push_back(u8(orig_len & 0xFF));
        orig_len >>= 8;
    }

    std::mt19937 gen(std::random_device{}());

    size_t total_bits = data.size() * 8;
    size_t num_blocks = (total_bits + K - 1) / K;

    for (size_t b = 0; b < num_blocks; ++b) {
        std::vector<u8> message(K, 0);
        for (int i = 0; i < K; ++i) {
            size_t bit_index = b * K + i;
            if (bit_index < total_bits) {
                size_t byte_index = bit_index / 8;
                int bit_in_byte = 7 - (bit_index % 8);
                message[i] = (data[byte_index] >> bit_in_byte) & 1;
            }
        }

        std::vector<u8> cipher_block = encrypt_block(message, key, gen);

        u8 byte = 0;
        for (int j = 0; j < N; ++j)
            byte = (byte << 1) | cipher_block[j];
        byte <<= (8 - N);
        out.push_back(byte);
    }
    return out;
}

std::vector<u8> decrypt_file(const std::vector<u8>& data, const McElieceKey& key) {
    if (data.size() < 4) return {};

    u32 orig_len = 0;
    for (int i = 0; i < 4; ++i)
        orig_len |= (u32)data[i] << (8 * i);

    std::vector<u8> out(orig_len, 0);
    size_t block_bytes = 1;

    size_t pos = 4;
    size_t block_index = 0;
    while (pos + block_bytes <= data.size()) {
        std::vector<u8> cipher_block(N, 0);
        u8 byte = data[pos];
        for (int i = 0; i < N; ++i) {
            int bit_in_byte = 7 - i;
            cipher_block[i] = (byte >> bit_in_byte) & 1;
        }

        std::vector<u8> message;
        if (!decrypt_block(cipher_block, key, message)) return {};

        for (int i = 0; i < K; ++i) {
            size_t bit_index = block_index * K + i;
            if (bit_index < (size_t)orig_len * 8) {
                if (message[i]) {
                    size_t byte_index = bit_index / 8;
                    int bit_in_byte = 7 - (bit_index % 8);
                    out[byte_index] |= (1 << bit_in_byte);
                }
            }
        }

        pos += block_bytes;
        ++block_index;
    }

    return out;
}

} // namespace mceliece
