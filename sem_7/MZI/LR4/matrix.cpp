#include "matrix.h"

#include <algorithm>

namespace matrix {

Matrix matmul(const Matrix& A, const Matrix& B) {
    Matrix C(A.rows, B.cols);
    for (int i = 0; i < A.rows; ++i)
        for (int k = 0; k < A.cols; ++k)
            if (A.at(i, k))
                for (int j = 0; j < B.cols; ++j)
                    C.at(i, j) ^= B.at(k, j);
    return C;
}

bool matinv(const Matrix& A, Matrix& inv) {
    int n = A.rows;
    if (A.cols != n) return false;

    Matrix aug(n, 2 * n);
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) aug.at(i, j) = A.at(i, j);
        aug.at(i, n + i) = 1;
    }

    for (int col = 0; col < n; ++col) {
        int pivot = -1;
        for (int row = col; row < n; ++row)
            if (aug.at(row, col)) { pivot = row; break; }
        if (pivot == -1) return false;

        if (pivot != col)
            for (int j = 0; j < 2 * n; ++j)
                std::swap(aug.at(col, j), aug.at(pivot, j));

        for (int row = 0; row < n; ++row)
            if (row != col && aug.at(row, col))
                for (int j = 0; j < 2 * n; ++j)
                    aug.at(row, j) ^= aug.at(col, j);
    }

    inv = Matrix(n, n);
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j)
            inv.at(i, j) = aug.at(i, n + j);
    return true;
}

Matrix generate_random_invertible(int size, std::mt19937& gen) {
    std::uniform_int_distribution<int> bit(0, 1);
    for (int attempt = 0; attempt < 10000; ++attempt) {
        Matrix S(size, size);
        for (int i = 0; i < size; ++i)
            for (int j = 0; j < size; ++j)
                S.at(i, j) = u8(bit(gen));
        Matrix inv(size, size);
        if (matinv(S, inv)) return S;
    }
    return Matrix(size, size);
}

Matrix generate_permutation(int size, std::mt19937& gen) {
    std::vector<int> perm(size);
    for (int i = 0; i < size; ++i) perm[i] = i;
    std::shuffle(perm.begin(), perm.end(), gen);

    Matrix P(size, size);
    for (int i = 0; i < size; ++i)
        P.at(i, perm[i]) = 1;
    return P;
}

} // namespace matrix
