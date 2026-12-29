#ifndef MATRIX_H
#define MATRIX_H

// Линейная алгебра над полем GF(2): матрицы, умножение, обращение,
// генерация случайной обратимой матрицы и матрицы перестановки.

#include <cstdint>
#include <vector>
#include <random>

namespace matrix {

using u8 = uint8_t;

struct Matrix {
    int rows, cols;
    std::vector<std::vector<u8>> m;

    Matrix() : rows(0), cols(0) {}
    Matrix(int r, int c) : rows(r), cols(c), m(r, std::vector<u8>(c, 0)) {}

    u8& at(int i, int j) { return m[i][j]; }
    u8  at(int i, int j) const { return m[i][j]; }
};

Matrix matmul(const Matrix& A, const Matrix& B);
bool matinv(const Matrix& A, Matrix& inv);
Matrix generate_random_invertible(int size, std::mt19937& gen);
Matrix generate_permutation(int size, std::mt19937& gen);

} // namespace matrix

#endif
