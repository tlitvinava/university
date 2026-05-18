%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

/* ============================================================================
   ОБНОВЛЕНИЕ ОБРАТНОЙ МАТРИЦЫ ПРИ ЗАМЕНЕ СТОЛБЦА В БАЗИСНОЙ МАТРИЦЕ
   
   ЗАДАЧА: 
     Имеется невырожденная матрица A размера n×n и известна её обратная A_inv.
     Требуется заменить i-й столбец матрицы A на новый вектор x
     и вычислить обратную матрицу A_bar_inv для полученной матрицы A_bar.
   
   АЛГОРИТМ (метод Шермана-Моррисона-Вудбери для замены столбца):
   
   1. A_bar = A с заменой i-го столбца на x
   2. l = A_inv * x                    (вспомогательный вектор)
   3. Если l[i] == 0 -> A_bar вырождена
   4. l_tilde = l, l_tilde[i] = -1
   5. l_hat = (-1 / l[i]) * l_tilde    (нормировка)
   6. Q = единичная матрица, где i-й столбец заменён на l_hat
   7. A_bar_inv = Q * A_inv
   
   Для проверки: A_bar * A_bar_inv должна быть равна единичной матрице.
   
   Входные данные в формате JSON:
   {
     "size": n,                    // размер матрицы
     "A": [[...], ...],            // исходная матрица
     "A_inv": [[...], ...],        // обратная к исходной
     "x": [вектор_замены],         // новый столбец
     "i": номер_заменяемого_столбца (1-индексация)
   }
   ============================================================================ */

extern FILE *yyin;

/* ===== ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ ===== */
int n;                      /* размер матрицы */
double **A, **A_inv;        /* исходная матрица и её обратная */
double **A_bar, **A_bar_inv;/* модифицированная матрица и её обратная */
double **Q;                 /* вспомогательная матрица преобразования */
double *x, *l, *l_tilde, *l_hat; /* векторы для вычислений */
int i;                      /* номер заменяемого столбца (1-индексация) */

/* ===== ФЛАГИ ДЛЯ ПАРСИНГА JSON ===== */
int parsing_matrix_flag = 0;   /* 1 если сейчас парсим матрицу */
int parsing_vector_flag = 0;   /* 1 если сейчас парсим вектор */
int current_parsing_matrix;    /* 0 для A, 1 для A_inv */
int current_row, current_col;  /* текущая позиция при парсинге матрицы */
int current_vec_index;         /* текущий индекс при парсинге вектора */
int error_flag = 0;            /* флаг ошибки */

/* ===== ПРОТОТИПЫ ФУНКЦИЙ ===== */
void yyerror(const char *s);
int yylex(void);
void allocate_matrices(int n);
void allocate_vector(int n);
void free_matrices();
void free_vector();
void compute_A_bar();           /* строит A_bar = A с заменённым столбцом */
void compute_l();               /* вычисляет l = A_inv * x */
int is_invertible();            /* проверяет, не вырождена ли A_bar */
void compute_l_tilde();         /* формирует l_tilde: l с заменой i-го элемента на -1 */
void compute_l_hat();           /* вычисляет l_hat = (-1/l[i]) * l_tilde */
void compute_Q();               /* строит матрицу Q */
void compute_A_bar_inv();       /* вычисляет A_bar_inv = Q * A_inv */
void output_json(const char *filename);
%}

/* ===== ТОКЕНЫ ДЛЯ ПАРСИНГА JSON ===== */
%union {
    double num;
}

%token TOKEN_SIZE TOKEN_A TOKEN_A_INV TOKEN_X TOKEN_I
%token <num> NUMBER
%token ',' ':' '[' ']' '{' '}'

%%

/* ===== ГРАММАТИКА ДЛЯ ПАРСИНГА ВХОДНОГО JSON ===== */
input: '{' size_field ',' A_field ',' A_inv_field ',' x_field ',' i_field '}' {
    /* все данные успешно распаршены */
};

/* Поле "size" - размер матрицы */
size_field: TOKEN_SIZE ':' NUMBER {
    n = (int)$3;
    if (n <= 0) {
        yyerror("Invalid size");
        YYERROR;
    }
    allocate_matrices(n);
    allocate_vector(n);
};

/* Поле "A" - исходная матрица */
A_field: TOKEN_A ':' {
    parsing_matrix_flag = 1;
    current_parsing_matrix = 0;    /* 0 означает матрицу A */
    current_row = 0;
    current_col = 0;
} matrix {
    parsing_matrix_flag = 0;
};

/* Поле "A_inv" - обратная матрица */
A_inv_field: TOKEN_A_INV ':' {
    parsing_matrix_flag = 1;
    current_parsing_matrix = 1;    /* 1 означает матрицу A_inv */
    current_row = 0;
    current_col = 0;
} matrix {
    parsing_matrix_flag = 0;
};

/* Поле "x" - заменяющий столбец */
x_field: TOKEN_X ':' {
    parsing_vector_flag = 1;
    current_vec_index = 0;
} vector {
    parsing_vector_flag = 0;
};

/* Поле "i" - номер заменяемого столбца (1-индексация) */
i_field: TOKEN_I ':' NUMBER {
    i = (int)$3;
    if (i < 1 || i > n) {
        yyerror("Invalid column index");
        YYERROR;
    }
};

/* Правила для парсинга матрицы */
matrix: '[' row_list ']';

row_list: row | row_list ',' row;

row: '[' number_list ']' {
    current_row++;
    current_col = 0;
};

/* Правила для парсинга чисел в матрице или векторе */
number_list: NUMBER {
    if (parsing_matrix_flag) {
        if (current_parsing_matrix == 0)
            A[current_row][current_col] = $1;
        else
            A_inv[current_row][current_col] = $1;
        current_col++;
    } else if (parsing_vector_flag) {
        x[current_vec_index++] = $1;
    }
} | number_list ',' NUMBER {
    if (parsing_matrix_flag) {
        if (current_parsing_matrix == 0)
            A[current_row][current_col] = $3;
        else
            A_inv[current_row][current_col] = $3;
        current_col++;
    } else if (parsing_vector_flag) {
        x[current_vec_index++] = $3;
    }
};

vector: '[' number_list ']';

%%

/* ============================================================================
   ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
   ============================================================================ */

void yyerror(const char *s) {
    fprintf(stderr, "Parse error: %s\n", s);
    error_flag = 1;
}

/* Выделение памяти для матриц */
void allocate_matrices(int n) {
    A = (double**)malloc(n * sizeof(double*));
    A_inv = (double**)malloc(n * sizeof(double*));
    A_bar = (double**)malloc(n * sizeof(double*));
    A_bar_inv = (double**)malloc(n * sizeof(double*));
    Q = (double**)malloc(n * sizeof(double*));
    for (int i = 0; i < n; i++) {
        A[i] = (double*)malloc(n * sizeof(double));
        A_inv[i] = (double*)malloc(n * sizeof(double));
        A_bar[i] = (double*)malloc(n * sizeof(double));
        A_bar_inv[i] = (double*)malloc(n * sizeof(double));
        Q[i] = (double*)malloc(n * sizeof(double));
    }
}

/* Выделение памяти для векторов */
void allocate_vector(int n) {
    x = (double*)malloc(n * sizeof(double));
    l = (double*)malloc(n * sizeof(double));
    l_tilde = (double*)malloc(n * sizeof(double));
    l_hat = (double*)malloc(n * sizeof(double));
}

/* Освобождение памяти матриц */
void free_matrices() {
    for (int i = 0; i < n; i++) {
        free(A[i]); free(A_inv[i]); free(A_bar[i]); 
        free(A_bar_inv[i]); free(Q[i]);
    }
    free(A); free(A_inv); free(A_bar); free(A_bar_inv); free(Q);
}

/* Освобождение памяти векторов */
void free_vector() {
    free(x); free(l); free(l_tilde); free(l_hat);
}

/* ============================================================================
   ВЫЧИСЛИТЕЛЬНЫЕ ФУНКЦИИ
   ============================================================================ */

/* ШАГ 1: Построение A_bar - матрицы A с заменой i-го столбца на вектор x
   
   ┌                                     ┐
   │ a₁₁  a₁₂  ...  x₁  ...  a₁n         │
   │ a₂₁  a₂₂  ...  x₂  ...  a₂n         │
   │  .    .         .        .          │
   │ aₙ₁  aₙ₂  ...  xₙ  ...  aₙn         │
   └                                     ┘
   где i-й столбец заменён на x
*/
void compute_A_bar() {
    for (int r = 0; r < n; r++) {
        /* Копируем всю строку из A в A_bar */
        for (int c = 0; c < n; c++) {
            A_bar[r][c] = A[r][c];
        }
        /* Заменяем i-й столбец (индекс i-1 в 0-индексации) на x[r] */
        A_bar[r][i-1] = x[r];
    }
}

/* ШАГ 2: Вычисление l = A_inv * x
   
   l - это вектор-столбец, который показывает,
   как выражается новый столбец x через столбцы матрицы A.
   Формула: x = A * l
*/
void compute_l() {
    for (int r = 0; r < n; r++) {
        l[r] = 0.0;
        for (int k = 0; k < n; k++) {
            l[r] += A_inv[r][k] * x[k];
        }
    }
}

/* ШАГ 3: Проверка невырожденности A_bar
   
   Матрица A_bar обратима тогда и только тогда, когда l[i] != 0.
   Доказательство: det(A_bar) = l[i] * det(A)
*/
int is_invertible() {
    return fabs(l[i-1]) > 1e-12;
}

/* ШАГ 4: Формирование вектора l_tilde
   
   l_tilde = l, где i-й элемент заменён на -1
   Это вспомогательный вектор для дальнейших вычислений
*/
void compute_l_tilde() {
    for (int j = 0; j < n; j++) {
        l_tilde[j] = l[j];
    }
    l_tilde[i-1] = -1.0;
}

/* ШАГ 5: Вычисление l_hat
   
   l_hat = (-1 / l[i]) * l_tilde
   Нормировка, чтобы l_hat[i] = 1
*/
void compute_l_hat() {
    double factor = -1.0 / l[i-1];  /* нормировочный множитель */
    for (int j = 0; j < n; j++) {
        l_hat[j] = factor * l_tilde[j];
    }
}

/* ШАГ 6: Построение матрицы Q
   
   Q = единичная матрица, в которой i-й столбец заменён на l_hat
   
   ┌                                      ┐
   │ 1   0   l_hat₁  0   ...   0          │
   │ 0   1   l_hat₂  0   ...   0          │
   │ 0   0   l_hat₃  0   ...   0          │
   │  .   .     .     .        .          │
   │ 0   0   l_hatₙ  0   ...   1          │
   └                                      ┘
   
   Q позволяет преобразовать A_inv в A_bar_inv
*/
void compute_Q() {
    for (int r = 0; r < n; r++) {
        for (int c = 0; c < n; c++) {
            /* Начинаем с единичной матрицы */
            Q[r][c] = (r == c) ? 1.0 : 0.0;
        }
        /* Заменяем i-й столбец на l_hat */
        Q[r][i-1] = l_hat[r];
    }
}

/* ШАГ 7: Вычисление A_bar_inv = Q * A_inv
   
   Формула обновления обратной матрицы при замене столбца:
   A_bar_inv = Q * A_inv
   
   Это более эффективно, чем вычисление полной обратной заново (O(n³)).
   Сложность данного подхода: O(n²) - умножение матрицы на матрицу.
*/
void compute_A_bar_inv() {
    for (int j = 0; j < n; j++) {           /* столбец */
        for (int k = 0; k < n; k++) {       /* строка */
            /* 
               Если j == i-1 (заменяемый столбец), 
               то A_bar_inv[j][k] = l_hat[j] * A_inv[i-1][k]
               Иначе A_bar_inv[j][k] = A_inv[j][k] + l_hat[j] * A_inv[i-1][k]
            */
            if (j == i-1) {
                A_bar_inv[j][k] = l_hat[j] * A_inv[i-1][k];
            } else {
                A_bar_inv[j][k] = A_inv[j][k] + l_hat[j] * A_inv[i-1][k];
            }
        }
    }
}

/* ============================================================================
   ВЫВОД РЕЗУЛЬТАТОВ В ФАЙЛ
   ============================================================================ */
void output_json(const char *filename) {
    FILE *f = fopen(filename, "w");
    if (!f) {
        fprintf(stderr, "Cannot open output file %s\n", filename);
        return;
    }

    fprintf(f, "{\n");

    /* Вывод A_bar - модифицированной матрицы */
    fprintf(f, "  \"A_bar\": [\n");
    for (int r = 0; r < n; r++) {
        fprintf(f, "    [");
        for (int c = 0; c < n; c++) {
            fprintf(f, "%.6f", A_bar[r][c]);
            if (c < n-1) fprintf(f, ", ");
        }
        fprintf(f, "]");
        if (r < n-1) fprintf(f, ",");
        fprintf(f, "\n");
    }
    fprintf(f, "  ],\n");

    /* Вывод A_bar_inv - обратной к модифицированной матрице */
    fprintf(f, "  \"A_bar_inv\": [\n");
    for (int r = 0; r < n; r++) {
        fprintf(f, "    [");
        for (int c = 0; c < n; c++) {
            fprintf(f, "%.6f", A_bar_inv[r][c]);
            if (c < n-1) fprintf(f, ", ");
        }
        fprintf(f, "]");
        if (r < n-1) fprintf(f, ",");
        fprintf(f, "\n");
    }
    fprintf(f, "  ],\n");

    /* Вывод вектора l = A_inv * x */
    fprintf(f, "  \"l\": [");
    for (int j = 0; j < n; j++) {
        fprintf(f, "%.6f", l[j]);
        if (j < n-1) fprintf(f, ", ");
    }
    fprintf(f, "],\n");

    /* Вывод вектора l_tilde (l с заменой i-го элемента на -1) */
    fprintf(f, "  \"l_tilde\": [");
    for (int j = 0; j < n; j++) {
        fprintf(f, "%.6f", l_tilde[j]);
        if (j < n-1) fprintf(f, ", ");
    }
    fprintf(f, "],\n");

    /* Вывод вектора l_hat = (-1/l[i]) * l_tilde */
    fprintf(f, "  \"l_hat\": [");
    for (int j = 0; j < n; j++) {
        fprintf(f, "%.6f", l_hat[j]);
        if (j < n-1) fprintf(f, ", ");
    }
    fprintf(f, "],\n");

    /* Вывод матрицы Q (единичная с заменой i-го столбца на l_hat) */
    fprintf(f, "  \"Q\": [\n");
    for (int r = 0; r < n; r++) {
        fprintf(f, "    [");
        for (int c = 0; c < n; c++) {
            fprintf(f, "%.6f", Q[r][c]);
            if (c < n-1) fprintf(f, ", ");
        }
        fprintf(f, "]");
        if (r < n-1) fprintf(f, ",");
        fprintf(f, "\n");
    }
    fprintf(f, "  ]\n");

    fprintf(f, "}\n");
    fclose(f);
}

/* ============================================================================
   ОСНОВНАЯ ФУНКЦИЯ
   ============================================================================ */
int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "Usage: %s input.json\n", argv[0]);
        return 1;
    }

    /* Открываем входной файл */
    FILE *file = fopen(argv[1], "r");
    if (!file) {
        fprintf(stderr, "Cannot open input file %s\n", argv[1]);
        return 1;
    }

    /* Парсим JSON */
    yyin = file;
    yyparse();
    fclose(file);

    if (error_flag) {
        fprintf(stderr, "Parsing failed.\n");
        return 1;
    }

    /* Выполняем вычисления */
    compute_A_bar();          /* 1. Строим A_bar */
    compute_l();              /* 2. Вычисляем l = A_inv * x */

    if (!is_invertible()) {   /* 3. Проверяем обратимость */
        fprintf(stderr, "Matrix A_bar is singular (l_i = 0).\n");
        return 1;
    }

    compute_l_tilde();        /* 4. Формируем l_tilde */
    compute_l_hat();          /* 5. Вычисляем l_hat */
    compute_Q();              /* 6. Строим матрицу Q */
    compute_A_bar_inv();      /* 7. Вычисляем A_bar_inv = Q * A_inv */

    /* Выводим результат */
    output_json("output.json");

    /* Освобождаем память */
    free_matrices();
    free_vector();

    return 0;
}