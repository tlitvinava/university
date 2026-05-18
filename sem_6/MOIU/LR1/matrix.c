#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "matrix.h"

Matrix* matrix_create(int rows, int cols) {
    Matrix* m = (Matrix*)malloc(sizeof(Matrix));
    if (!m) return NULL;
    
    m->rows = rows;
    m->cols = cols;
    m->data = (double**)malloc(rows * sizeof(double*));
    if (!m->data) {
        free(m);
        return NULL;
    }
    
    for (int i = 0; i < rows; i++) {
        m->data[i] = (double*)calloc(cols, sizeof(double));
        if (!m->data[i]) {
            for (int j = 0; j < i; j++) {
                free(m->data[j]);
            }
            free(m->data);
            free(m);
            return NULL;
        }
    }
    
    return m;
}

void matrix_free(Matrix* m) {
    if (!m) return;
    for (int i = 0; i < m->rows; i++) {
        free(m->data[i]);
    }
    free(m->data);
    free(m);
}

void matrix_print(const Matrix* m) {
    if (!m) {
        printf("NULL matrix\n");
        return;
    }
    for (int i = 0; i < m->rows; i++) {
        for (int j = 0; j < m->cols; j++) {
            printf("%10.4f ", m->data[i][j]);
        }
        printf("\n");
    }
}

Matrix* matrix_copy(const Matrix* m) {
    if (!m) return NULL;
    
    Matrix* copy = matrix_create(m->rows, m->cols);
    if (!copy) return NULL;
    
    for (int i = 0; i < m->rows; i++) {
        for (int j = 0; j < m->cols; j++) {
            copy->data[i][j] = m->data[i][j];
        }
    }
    
    return copy;
}

Matrix* matrix_multiply(const Matrix* a, const Matrix* b) {
    if (!a || !b || a->cols != b->rows) {
        return NULL;
    }
    
    Matrix* result = matrix_create(a->rows, b->cols);
    if (!result) return NULL;
    
    for (int i = 0; i < a->rows; i++) {
        for (int j = 0; j < b->cols; j++) {
            double sum = 0.0;
            for (int k = 0; k < a->cols; k++) {
                sum += a->data[i][k] * b->data[k][j];
            }
            result->data[i][j] = sum;
        }
    }
    
    return result;
}

Matrix* matrix_multiply_scalar(const Matrix* m, double scalar) {
    if (!m) return NULL;
    
    Matrix* result = matrix_create(m->rows, m->cols);
    if (!result) return NULL;
    
    for (int i = 0; i < m->rows; i++) {
        for (int j = 0; j < m->cols; j++) {
            result->data[i][j] = m->data[i][j] * scalar;
        }
    }
    
    return result;
}

Matrix* matrix_add(const Matrix* a, const Matrix* b) {
    if (!a || !b || a->rows != b->rows || a->cols != b->cols) {
        return NULL;
    }
    
    Matrix* result = matrix_create(a->rows, a->cols);
    if (!result) return NULL;
    
    for (int i = 0; i < a->rows; i++) {
        for (int j = 0; j < a->cols; j++) {
            result->data[i][j] = a->data[i][j] + b->data[i][j];
        }
    }
    
    return result;
}

Matrix* matrix_subtract(const Matrix* a, const Matrix* b) {
    if (!a || !b || a->rows != b->rows || a->cols != b->cols) {
        return NULL;
    }
    
    Matrix* result = matrix_create(a->rows, a->cols);
    if (!result) return NULL;
    
    for (int i = 0; i < a->rows; i++) {
        for (int j = 0; j < a->cols; j++) {
            result->data[i][j] = a->data[i][j] - b->data[i][j];
        }
    }
    
    return result;
}

Matrix* matrix_transpose(const Matrix* m) {
    if (!m) return NULL;
    
    Matrix* result = matrix_create(m->cols, m->rows);
    if (!result) return NULL;
    
    for (int i = 0; i < m->rows; i++) {
        for (int j = 0; j < m->cols; j++) {
            result->data[j][i] = m->data[i][j];
        }
    }
    
    return result;
}

Matrix* matrix_column(const Matrix* m, int col_idx) {
    if (!m || col_idx < 0 || col_idx >= m->cols) {
        return NULL;
    }
    
    Matrix* col = matrix_create(m->rows, 1);
    if (!col) return NULL;
    
    for (int i = 0; i < m->rows; i++) {
        col->data[i][0] = m->data[i][col_idx];
    }
    
    return col;
}

Matrix* matrix_replace_column(Matrix* m, int col_idx, const Matrix* new_col) {
    if (!m || !new_col || col_idx < 0 || col_idx >= m->cols || 
        new_col->rows != m->rows || new_col->cols != 1) {
        return NULL;
    }
    
    for (int i = 0; i < m->rows; i++) {
        m->data[i][col_idx] = new_col->data[i][0];
    }
    
    return m;
}

Matrix* matrix_replace_row(Matrix* m, int row_idx, const Matrix* new_row) {
    if (!m || !new_row || row_idx < 0 || row_idx >= m->rows || 
        new_row->rows != 1 || new_row->cols != m->cols) {
        return NULL;
    }
    
    for (int j = 0; j < m->cols; j++) {
        m->data[row_idx][j] = new_row->data[0][j];
    }
    
    return m;
}

double matrix_inner_product(const Matrix* a, const Matrix* b) {
    if (!a || !b || a->rows != b->rows || a->cols != b->cols || 
        a->cols != 1 || b->cols != 1) {
        return 0.0;
    }
    
    double sum = 0.0;
    for (int i = 0; i < a->rows; i++) {
        sum += a->data[i][0] * b->data[i][0];
    }
    
    return sum;
}

void write_matrix_to_json(FILE* fp, const Matrix* m, const char* name, int indent) {
    if (!m) return;
    
    for (int i = 0; i < indent; i++) fprintf(fp, "    ");
    fprintf(fp, "\"%s\": [\n", name);
    
    for (int i = 0; i < m->rows; i++) {
        for (int j = 0; j < indent + 1; j++) fprintf(fp, "    ");
        fprintf(fp, "[");
        for (int j = 0; j < m->cols; j++) {
            fprintf(fp, "%.6g", m->data[i][j]);
            if (j < m->cols - 1) fprintf(fp, ", ");
        }
        fprintf(fp, "]");
        if (i < m->rows - 1) fprintf(fp, ",");
        fprintf(fp, "\n");
    }
    
    for (int i = 0; i < indent; i++) fprintf(fp, "    ");
    fprintf(fp, "]");
}
