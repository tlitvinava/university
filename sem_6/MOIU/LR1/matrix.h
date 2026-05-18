#ifndef MATRIX_H
#define MATRIX_H

#include <stdio.h>

typedef struct {
    int rows;
    int cols;
    double** data;
} Matrix;

Matrix* matrix_create(int rows, int cols);
void matrix_free(Matrix* m);
void matrix_print(const Matrix* m);
Matrix* matrix_copy(const Matrix* m);
Matrix* matrix_multiply(const Matrix* a, const Matrix* b);
Matrix* matrix_multiply_scalar(const Matrix* m, double scalar);
Matrix* matrix_add(const Matrix* a, const Matrix* b);
Matrix* matrix_subtract(const Matrix* a, const Matrix* b);
Matrix* matrix_transpose(const Matrix* m);
Matrix* matrix_column(const Matrix* m, int col_idx);
Matrix* matrix_replace_column(Matrix* m, int col_idx, const Matrix* new_col);
Matrix* matrix_replace_row(Matrix* m, int row_idx, const Matrix* new_row);
double matrix_inner_product(const Matrix* a, const Matrix* b);

void write_matrix_to_json(FILE* fp, const Matrix* m, const char* name, int indent);

#endif
