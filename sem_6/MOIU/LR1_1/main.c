#include <stdio.h>
#include <stdlib.h>
#include <math.h>

#define MAX_N 10

// Глобальные переменные, которые заполняет парсер
int n_global = 0;
int col_i = 0;

double A[MAX_N][MAX_N];
double A_inv[MAX_N][MAX_N];
double x_vec[MAX_N];

double A_tilde[MAX_N][MAX_N];
double A_tilde_inv[MAX_N][MAX_N];
double l_vec[MAX_N];
double l_tilde[MAX_N];
double l_hat[MAX_N];
double Q[MAX_N][MAX_N];

extern FILE *yyin;
int yyparse(void);

// Умножение матрицы на вектор
void mat_vec_mul(double M[MAX_N][MAX_N], double *x, double *y, int n) {
    for (int i = 0; i < n; i++) {
        y[i] = 0;
        for (int j = 0; j < n; j++)
            y[i] += M[i][j] * x[j];
    }
}

// Умножение Q * A_inv (Q разреженная)
void mat_mul_Q_Ainv(double Qm[MAX_N][MAX_N], double Ainv[MAX_N][MAX_N],
                    double R[MAX_N][MAX_N], int n, int i_col) {

    for (int r = 0; r < n; r++) {
        for (int c = 0; c < n; c++) {
            double val = 0;

            // Q[r][r] * Ainv[r][c]
            val += Qm[r][r] * Ainv[r][c];

            // Q[r][i] * Ainv[i][c]
            val += Qm[r][i_col] * Ainv[i_col][c];

            R[r][c] = val;
        }
    }
}

// Запись результата
void write_output() {
    FILE *f = fopen("output.json", "w");
    if (!f) {
        printf("Не удалось создать output.json\n");
        return;
    }

    int n = n_global;

    fprintf(f, "{\n");

    fprintf(f, "  \"A_tilde\": [\n");
    for (int i = 0; i < n; i++) {
        fprintf(f, "    [");
        for (int j = 0; j < n; j++) {
            fprintf(f, "%g", A_tilde[i][j]);
            if (j + 1 < n) fprintf(f, ", ");
        }
        fprintf(f, "]");
        if (i + 1 < n) fprintf(f, ",");
        fprintf(f, "\n");
    }
    fprintf(f, "  ],\n");

    fprintf(f, "  \"A_tilde_inv\": [\n");
    for (int i = 0; i < n; i++) {
        fprintf(f, "    [");
        for (int j = 0; j < n; j++) {
            fprintf(f, "%g", A_tilde_inv[i][j]);
            if (j + 1 < n) fprintf(f, ", ");
        }
        fprintf(f, "]");
        if (i + 1 < n) fprintf(f, ",");
        fprintf(f, "\n");
    }
    fprintf(f, "  ],\n");

    fprintf(f, "  \"l\": [");
    for (int i = 0; i < n; i++) {
        fprintf(f, "%g", l_vec[i]);
        if (i + 1 < n) fprintf(f, ", ");
    }
    fprintf(f, "],\n");

    fprintf(f, "  \"l_i\": %g,\n", l_vec[col_i - 1]);

    fprintf(f, "  \"l_tilde\": [");
    for (int i = 0; i < n; i++) {
        fprintf(f, "%g", l_tilde[i]);
        if (i + 1 < n) fprintf(f, ", ");
    }
    fprintf(f, "],\n");

    fprintf(f, "  \"l_hat\": [");
    for (int i = 0; i < n; i++) {
        fprintf(f, "%g", l_hat[i]);
        if (i + 1 < n) fprintf(f, ", ");
    }
    fprintf(f, "],\n");

    fprintf(f, "  \"Q\": [\n");
    for (int i = 0; i < n; i++) {
        fprintf(f, "    [");
        for (int j = 0; j < n; j++) {
            fprintf(f, "%g", Q[i][j]);
            if (j + 1 < n) fprintf(f, ", ");
        }
        fprintf(f, "]");
        if (i + 1 < n) fprintf(f, ",");
        fprintf(f, "\n");
    }
    fprintf(f, "  ]\n");

    fprintf(f, "}\n");
    fclose(f);
}

int main(int argc, char **argv) {
    if (argc < 2) {
        printf("Использование: %s input.json\n", argv[0]);
        return 1;
    }

    yyin = fopen(argv[1], "r");
    if (!yyin) {
        printf("Не удалось открыть %s\n", argv[1]);
        return 1;
    }

    yyparse();
    fclose(yyin);

    int n = n_global;

    // Шаг 1: l = A_inv * x
    mat_vec_mul(A_inv, x_vec, l_vec, n);

    double li = l_vec[col_i - 1];
    if (fabs(li) < 1e-12) {
        printf("Матрица A~ необратима (l_i = 0)\n");
        return 0;
    }

    // Шаг 2: l_tilde
    for (int i = 0; i < n; i++)
        l_tilde[i] = l_vec[i];
    l_tilde[col_i - 1] = -1;

    // Шаг 3: l_hat = l_tilde / l_i
    for (int i = 0; i < n; i++)
        l_hat[i] = l_tilde[i] / li;

    // Шаг 4: Q
    for (int r = 0; r < n; r++)
        for (int c = 0; c < n; c++)
            Q[r][c] = (r == c ? 1 : 0);

    for (int r = 0; r < n; r++)
        Q[r][col_i - 1] = l_hat[r];

    // Построить A~
    for (int r = 0; r < n; r++)
        for (int c = 0; c < n; c++)
            A_tilde[r][c] = A[r][c];

    for (int r = 0; r < n; r++)
        A_tilde[r][col_i - 1] = x_vec[r];

    // Шаг 5: A_tilde_inv = Q * A_inv
    mat_mul_Q_Ainv(Q, A_inv, A_tilde_inv, n, col_i - 1);

    write_output();

    printf("Готово. Результат в output.json\n");
    return 0;
}
