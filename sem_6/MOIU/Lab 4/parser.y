%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

extern FILE *yyin;

/* ===== ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ ДЛЯ ЗАДАЧИ ===== */
int n, m;               /* n = число переменных, m = число ограничений */
double *c;              /* вектор коэффициентов целевой функции (размер n) */
double **A;             /* матрица ограничений (размер m x n) */
double *b;              /* вектор правых частей (размер m) */

/* ===== ПЕРЕМЕННЫЕ ДЛЯ ПАРСИНГА JSON ===== */
int parsing_matrix = 0;     /* флаг: сейчас парсим матрицу A */
int parsing_vector = 0;     /* флаг: сейчас парсим вектор (c или b) */
int current_row, current_col;  /* текущая позиция при парсинге матрицы */
int current_index;          /* текущий индекс при парсинге вектора */
int error_flag = 0;         /* флаг ошибки парсинга */

/* ===== РЕЗУЛЬТАТЫ РЕШЕНИЯ ===== */
double *x_opt;          /* оптимальный план (размер n) */
double obj_value;       /* значение целевой функции в оптимуме */
int infeasible = 0;     /* флаг: задача несовместна (нет решений) */
int *final_basis;       /* финальный набор базисных индексов */
int final_basis_size;   /* размер финального базиса */

/* ===== ОБЪЯВЛЕНИЯ ФУНКЦИЙ ===== */
void yyerror(const char *s);
int yylex(void);
void allocate_data();           /* выделение памяти под данные задачи */
void free_data();               /* освобождение памяти */
int solve_two_phase();          /* ДВУХФАЗНЫЙ СИМПЛЕКС-МЕТОД (главная функция) */
int invert_matrix(double **mat, double **inv, int size);  /* обращение матрицы */
void simplex_main_phase(int phase_n, int phase_m, double *phase_c, 
                        double **phase_A, double *phase_b, double *phase_x, 
                        int *phase_basis, int *phase_basis_size, int *unbounded);
void output_json(const char *filename);  /* вывод результата в JSON */
%}

/* ===== ТОКЕНЫ ДЛЯ ПАРСИНГА JSON ===== */
%union {
    double num;
}

%token TOKEN_N TOKEN_M TOKEN_C TOKEN_A TOKEN_B
%token <num> NUMBER
%token ',' ':' '[' ']' '{' '}'

%%

/* ===== ГРАММАТИКА ДЛЯ ПАРСИНГА ВХОДНОГО JSON ===== */
input: '{' fields '}' ;

fields: field | fields ',' field;

field: n_field | m_field | c_field | A_field | b_field;

/* Парсинг поля "n" - число переменных */
n_field: TOKEN_N ':' NUMBER { n = (int)$3; };

/* Парсинг поля "m" - число ограничений (после него выделяем память) */
m_field: TOKEN_M ':' NUMBER { m = (int)$3; allocate_data(); };

/* Парсинг поля "c" - коэффициенты целевой функции */
c_field: TOKEN_C ':' { parsing_vector = 1; current_index = 0; } vector_c { parsing_vector = 0; };

vector_c: '[' number_list_c ']';

number_list_c: NUMBER {
    if (parsing_vector) c[current_index++] = $1;
} | number_list_c ',' NUMBER {
    if (parsing_vector) c[current_index++] = $3;
};

/* Парсинг поля "A" - матрица ограничений */
A_field: TOKEN_A ':' {
    parsing_matrix = 1;
    current_row = 0;
    current_col = 0;
} matrix_A {
    parsing_matrix = 0;
};

matrix_A: '[' row_list_A ']';

row_list_A: row_A | row_list_A ',' row_A;

row_A: '[' number_list_A ']' { current_row++; current_col = 0; };

number_list_A: NUMBER {
    if (parsing_matrix) A[current_row][current_col++] = $1;
} | number_list_A ',' NUMBER {
    if (parsing_matrix) A[current_row][current_col++] = $3;
};

/* Парсинг поля "b" - вектор правых частей */
b_field: TOKEN_B ':' { parsing_vector = 1; current_index = 0; } vector_b { parsing_vector = 0; };

vector_b: '[' number_list_b ']';

number_list_b: NUMBER {
    if (parsing_vector) b[current_index++] = $1;
} | number_list_b ',' NUMBER {
    if (parsing_vector) b[current_index++] = $3;
};

%%

/* ===== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ===== */

void yyerror(const char *s) {
    fprintf(stderr, "Parse error: %s\n", s);
    error_flag = 1;
}

/* Выделение памяти под все массивы задачи */
void allocate_data() {
    c = (double*)malloc(n * sizeof(double));           /* вектор c */
    b = (double*)malloc(m * sizeof(double));           /* вектор b */
    A = (double**)malloc(m * sizeof(double*));         /* матрица A: m строк */
    for (int i = 0; i < m; i++)
        A[i] = (double*)malloc(n * sizeof(double));    /* каждая строка из n элементов */
    x_opt = (double*)malloc(n * sizeof(double));       /* оптимальный план */
    final_basis = (int*)malloc(m * sizeof(int));       /* базисные индексы */
}

/* Освобождение всей выделенной памяти */
void free_data() {
    free(c);
    free(b);
    for (int i = 0; i < m; i++) free(A[i]);
    free(A);
    free(x_opt);
    free(final_basis);
}

/* ===== ОБРАЩЕНИЕ МАТРИЦЫ МЕТОДОМ ГАУССА ===== */
/* Вход: mat - квадратная матрица размера size
   Выход: inv - обратная матрица (если существует)
   Возвращает: 1 - успех, 0 - матрица вырождена */
int invert_matrix(double **mat, double **inv, int size) {
    /* Создаём расширенную матрицу [mat | I] */
    double **aug = (double**)malloc(size * sizeof(double*));
    for (int i = 0; i < size; i++) {
        aug[i] = (double*)malloc(2 * size * sizeof(double));
        for (int j = 0; j < size; j++) 
            aug[i][j] = mat[i][j];                     /* копируем исходную матрицу */
        for (int j = size; j < 2 * size; j++) 
            aug[i][j] = (j - size == i) ? 1.0 : 0.0;   /* добавляем единичную */
    }
    
    /* Прямой ход метода Гаусса (приведение к верхнетреугольному виду) */
    for (int col = 0; col < size; col++) {
        /* Поиск главного элемента (pivot) */
        int pivot = -1;
        for (int i = col; i < size; i++) {
            if (fabs(aug[i][col]) > 1e-12) { pivot = i; break; }
        }
        if (pivot == -1) {  /* матрица вырождена */
            for (int i = 0; i < size; i++) free(aug[i]);
            free(aug);
            return 0;
        }
        /* Меняем строки местами при необходимости */
        if (pivot != col) {
            double *tmp = aug[col];
            aug[col] = aug[pivot];
            aug[pivot] = tmp;
        }
        /* Нормируем строку с pivot */
        double piv_val = aug[col][col];
        for (int j = 0; j < 2 * size; j++) 
            aug[col][j] /= piv_val;
        /* Обнуляем остальные строки в этом столбце */
        for (int i = 0; i < size; i++) {
            if (i != col) {
                double factor = aug[i][col];
                for (int j = 0; j < 2 * size; j++)
                    aug[i][j] -= factor * aug[col][j];
            }
        }
    }
    
    /* Извлекаем обратную матрицу из правой половины расширенной */
    for (int i = 0; i < size; i++)
        for (int j = 0; j < size; j++)
            inv[i][j] = aug[i][size + j];
    
    for (int i = 0; i < size; i++) free(aug[i]);
    free(aug);
    return 1;
}

/* ===== ОСНОВНАЯ ФАЗА СИМПЛЕКС-МЕТОДА ===== */
/* На входе: 
     phase_n, phase_m - размеры задачи (n+m переменных, m ограничений)
     phase_c - коэффициенты целевой функции (для вспомогательной задачи)
     phase_A - матрица ограничений (с единичной матрицей для искусственных)
     phase_b - правые части
     phase_x - текущий план (на входе - начальный, на выходе - оптимальный)
     phase_basis - массив базисных индексов (1-индексация)
     phase_basis_size - размер базиса (должен быть = m)
     unbounded - выходной флаг: 1 если задача неограничена
*/
void simplex_main_phase(int phase_n, int phase_m, double *phase_c, 
                        double **phase_A, double *phase_b, double *phase_x, 
                        int *phase_basis, int *phase_basis_size, int *unbounded) {
    /* Выделяем память под рабочие массивы */
    double **A_B = (double**)malloc(phase_m * sizeof(double*));   /* базисная матрица */
    double **inv_A_B = (double**)malloc(phase_m * sizeof(double*)); /* обратная к ней */
    for (int i = 0; i < phase_m; i++) {
        A_B[i] = (double*)malloc(phase_m * sizeof(double));
        inv_A_B[i] = (double*)malloc(phase_m * sizeof(double));
    }
    
    double *u = (double*)malloc(phase_m * sizeof(double));       /* потенциалы */
    double *delta = (double*)malloc(phase_n * sizeof(double));   /* вектор оценок */
    double *z = (double*)malloc(phase_m * sizeof(double));       /* направление */
    double *theta = (double*)malloc(phase_m * sizeof(double));   /* отношения */
    double *xB = (double*)malloc(phase_m * sizeof(double));      /* текущие базисные */
    
    /* Копируем значения базисных переменных из phase_x */
    for (int i = 0; i < phase_m; i++) {
        xB[i] = phase_x[phase_basis[i] - 1];
    }
    
    int iteration = 0;
    const int max_iter = 1000;
    *unbounded = 0;
    
    while (iteration++ < max_iter) {
        /* 1. Строим базисную матрицу A_B из столбцов phase_A */
        for (int i = 0; i < phase_m; i++)
            for (int j = 0; j < phase_m; j++)
                A_B[i][j] = phase_A[i][phase_basis[j] - 1];
        
        /* 2. Находим обратную матрицу A_B^{-1} */
        if (!invert_matrix(A_B, inv_A_B, phase_m)) {
            fprintf(stderr, "Basis matrix singular at iteration %d\n", iteration);
            exit(1);
        }
        
        /* 3. Формируем c_B - коэффициенты при базисных переменных */
        double *cB = (double*)malloc(phase_m * sizeof(double));
        for (int i = 0; i < phase_m; i++) 
            cB[i] = phase_c[phase_basis[i] - 1];
        
        /* 4. Вычисляем вектор потенциалов u^T = c_B^T * A_B^{-1} */
        for (int i = 0; i < phase_m; i++) {
            u[i] = 0.0;
            for (int j = 0; j < phase_m; j++)
                u[i] += cB[j] * inv_A_B[j][i];
        }
        
        /* 5. Вычисляем вектор оценок Δ^T = c^T - u^T * A */
        for (int j = 0; j < phase_n; j++) {
            double uA = 0.0;
            for (int i = 0; i < phase_m; i++) 
                uA += u[i] * phase_A[i][j];
            delta[j] = phase_c[j] - uA;
        }
        
        /* 6. Проверяем критерий оптимальности: все Δ ≤ 0 */
        int optimal = 1;
        for (int j = 0; j < phase_n; j++) {
            if (delta[j] > 1e-9) { optimal = 0; break; }
        }
        if (optimal) {
            free(cB);
            break;
        }
        
        /* 7. Выбираем входящий индекс j0 (с положительной оценкой) */
        int j0 = -1;
        for (int j = 0; j < phase_n; j++) {
            if (delta[j] > 1e-9) { j0 = j; break; }
        }
        
        /* 8. Вычисляем вектор z = A_B^{-1} * A_{j0} */
        for (int i = 0; i < phase_m; i++) {
            z[i] = 0.0;
            for (int k = 0; k < phase_m; k++)
                z[i] += inv_A_B[i][k] * phase_A[k][j0];
        }
        
        /* 9. Вычисляем θ = x_B[i] / z[i] для z[i] > 0 */
        double theta0 = INFINITY;
        int k = -1;
        for (int i = 0; i < phase_m; i++) {
            if (z[i] > 1e-12) {
                theta[i] = xB[i] / z[i];
                if (theta[i] < theta0) {
                    theta0 = theta[i];
                    k = i;
                }
            } else {
                theta[i] = INFINITY;
            }
        }
        
        /* 10. Проверка на неограниченность: если все z[i] ≤ 0 */
        if (theta0 == INFINITY) {
            *unbounded = 1;
            free(cB);
            break;
        }
        
        /* 11. Меняем базис: выходящий индекс заменяем на входящий */
        phase_basis[k] = j0 + 1;
        
        /* 12. Обновляем базисные переменные */
        double new_xB_j0 = theta0;
        for (int i = 0; i < phase_m; i++) {
            if (i != k) {
                xB[i] = xB[i] - theta0 * z[i];
                if (xB[i] < 0 && xB[i] > -1e-9) xB[i] = 0.0;  /* чистим -0 */
            }
        }
        xB[k] = new_xB_j0;
        
        /* 13. Обновляем полный вектор phase_x */
        for (int j = 0; j < phase_n; j++) phase_x[j] = 0.0;
        for (int i = 0; i < phase_m; i++) 
            phase_x[phase_basis[i] - 1] = xB[i];
        
        free(cB);
    }
    
    /* Освобождаем память */
    for (int i = 0; i < phase_m; i++) {
        free(A_B[i]);
        free(inv_A_B[i]);
    }
    free(A_B);
    free(inv_A_B);
    free(u);
    free(delta);
    free(z);
    free(theta);
    free(xB);
}

/* ===== НАЧАЛЬНАЯ ФАЗА + ДВУХФАЗНЫЙ СИМПЛЕКС-МЕТОД ===== */
/* Возвращает: 1 - найден оптимальный план, 0 - задача несовместна */
int solve_two_phase() {
    /* ===== ШАГ 1: Приводим правые части к неотрицательному виду ===== */
    for (int i = 0; i < m; i++) {
        if (b[i] < 0) {
            b[i] = -b[i];                    /* меняем знак правой части */
            for (int j = 0; j < n; j++)
                A[i][j] = -A[i][j];          /* меняем знак всей строки */
        }
    }
    
    /* ===== ШАГ 2: Строим ВСПОМОГАТЕЛЬНУЮ ЗАДАЧУ ===== */
    int phase_n = n + m;                     /* n настоящих + m искусственных */
    double *phase_c = (double*)malloc(phase_n * sizeof(double));
    double **phase_A = (double**)malloc(m * sizeof(double*));
    
    for (int i = 0; i < m; i++) {
        phase_A[i] = (double*)malloc(phase_n * sizeof(double));
        /* Копируем исходную матрицу A в левую часть */
        for (int j = 0; j < n; j++)
            phase_A[i][j] = A[i][j];
        /* Добавляем единичную матрицу для искусственных переменных */
        for (int j = 0; j < m; j++)
            phase_A[i][n + j] = (i == j) ? 1.0 : 0.0;
    }
    
    /* Целевая функция: 0 для настоящих, -1 для искусственных (максимизация) */
    for (int j = 0; j < n; j++)
        phase_c[j] = 0.0;
    for (int j = 0; j < m; j++)
        phase_c[n + j] = -1.0;
    
    /* ===== ШАГ 3: Начальный базисный допустимый план для вспомогательной ===== */
    double *phase_x = (double*)malloc(phase_n * sizeof(double));
    for (int j = 0; j < n; j++) 
        phase_x[j] = 0.0;                    /* все настоящие = 0 */
    for (int i = 0; i < m; i++) 
        phase_x[n + i] = b[i];               /* искусственные = b[i] */
    
    int *phase_basis = (int*)malloc(m * sizeof(int));
    for (int i = 0; i < m; i++)
        phase_basis[i] = n + i + 1;          /* базис: все искусственные (1-индексация) */
    
    int phase_basis_size = m;
    int unbounded_flag;
    
    /* ===== ШАГ 4: Решаем вспомогательную задачу основной фазой ===== */
    simplex_main_phase(phase_n, m, phase_c, phase_A, b, phase_x, 
                       phase_basis, &phase_basis_size, &unbounded_flag);
    
    /* ===== ШАГ 5: Проверяем совместность исходной задачи ===== */
    double artificial_sum = 0.0;
    for (int i = 0; i < m; i++)
        artificial_sum += phase_x[n + i];    /* сумма искусственных переменных */
    
    if (artificial_sum > 1e-9) {             /* хоть одна искусственная > 0 */
        infeasible = 1;                      /* задача НЕСОВМЕСТНА */
        /* Освобождаем память и выходим */
        free(phase_c);
        for (int i = 0; i < m; i++) free(phase_A[i]);
        free(phase_A);
        free(phase_x);
        free(phase_basis);
        return 0;
    }
    
    /* ===== ШАГ 6: Извлекаем решение настоящих переменных ===== */
    for (int j = 0; j < n; j++)
        x_opt[j] = phase_x[j];
    
    /* ===== ШАГ 7: Убираем искусственные переменные из базиса ===== */
    int remaining = 0;
    for (int i = 0; i < m; i++) {
        if (phase_basis[i] <= n) {           /* только настоящие индексы */
            final_basis[remaining++] = phase_basis[i];
        }
    }
    
    /* Если все базисные индексы - настоящие, базис готов */
    if (remaining == m) {
        final_basis_size = m;
        free(phase_c);
        for (int i = 0; i < m; i++) free(phase_A[i]);
        free(phase_A);
        free(phase_x);
        free(phase_basis);
        return 1;
    }
    
    /* ===== ШАГ 8: В базисе остались искусственные переменные ===== */
    int rows_to_keep = m;
    int *keep_row = (int*)malloc(m * sizeof(int));
    for (int i = 0; i < m; i++) keep_row[i] = 1;  /* изначально все строки нужны */
    
    while (1) {
        /* Ищем искусственную переменную в базисе */
        int artificial_found = -1;
        for (int i = 0; i < phase_basis_size; i++) {
            if (phase_basis[i] > n) {
                artificial_found = i;
                break;
            }
        }
        if (artificial_found == -1) break;   /* искусственных в базисе нет */
        
        /* Определяем, к какому ограничению относится эта искусственная */
        int i_idx = phase_basis[artificial_found] - n - 1;
        
        /* Строим текущую базисную матрицу */
        double **A_B_curr = (double**)malloc(phase_basis_size * sizeof(double*));
        double **inv_A_B_curr = (double**)malloc(phase_basis_size * sizeof(double*));
        for (int ii = 0; ii < phase_basis_size; ii++) {
            A_B_curr[ii] = (double*)malloc(phase_basis_size * sizeof(double));
            inv_A_B_curr[ii] = (double*)malloc(phase_basis_size * sizeof(double));
            for (int jj = 0; jj < phase_basis_size; jj++) {
                A_B_curr[ii][jj] = phase_A[ii][phase_basis[jj] - 1];
            }
        }
        invert_matrix(A_B_curr, inv_A_B_curr, phase_basis_size);
        
        /* Пытаемся заменить искусственную переменную на настоящую */
        int replacement_found = 0;
        for (int j = 0; j < n; j++) {
            /* Пропускаем, если j уже в базисе */
            int is_basic = 0;
            for (int ii = 0; ii < phase_basis_size; ii++) {
                if (phase_basis[ii] == j + 1) { is_basic = 1; break; }
            }
            if (is_basic) continue;
            
            /* Вычисляем lvec = inv(A_B) * столбец j */
            double *lvec = (double*)malloc(phase_basis_size * sizeof(double));
            for (int ii = 0; ii < phase_basis_size; ii++) {
                lvec[ii] = 0.0;
                for (int kk = 0; kk < phase_basis_size; kk++) {
                    lvec[ii] += inv_A_B_curr[ii][kk] * phase_A[kk][j];
                }
            }
            
            /* Если в строке искусственной есть ненулевой элемент, можно заменить */
            if (fabs(lvec[artificial_found]) > 1e-12) {
                phase_basis[artificial_found] = j + 1;
                replacement_found = 1;
                free(lvec);
                break;
            }
            free(lvec);
        }
        
        /* Освобождаем временные матрицы */
        for (int ii = 0; ii < phase_basis_size; ii++) {
            free(A_B_curr[ii]);
            free(inv_A_B_curr[ii]);
        }
        free(A_B_curr);
        free(inv_A_B_curr);
        
        /* Если заменить не удалось - ограничение линейно зависимое, удаляем */
        if (!replacement_found) {
            keep_row[i_idx] = 0;               /* помечаем строку на удаление */
            rows_to_keep--;
            /* Удаляем индекс из базиса */
            for (int k = artificial_found; k < phase_basis_size - 1; k++) {
                phase_basis[k] = phase_basis[k + 1];
            }
            phase_basis_size--;
        }
    }
    
    /* ===== ШАГ 9: Формируем финальный базис ===== */
    final_basis_size = 0;
    for (int i = 0; i < phase_basis_size; i++) {
        if (phase_basis[i] <= n) {
            final_basis[final_basis_size++] = phase_basis[i];
        }
    }
    
    /* ===== ШАГ 10: Удаляем линейно зависимые строки из матрицы A ===== */
    if (rows_to_keep < m) {
        double **new_A = (double**)malloc(rows_to_keep * sizeof(double*));
        double *new_b = (double*)malloc(rows_to_keep * sizeof(double));
        int new_row = 0;
        for (int i = 0; i < m; i++) {
            if (keep_row[i]) {
                new_A[new_row] = (double*)malloc(n * sizeof(double));
                for (int j = 0; j < n; j++)
                    new_A[new_row][j] = A[i][j];
                new_b[new_row] = b[i];
                new_row++;
            }
        }
        
        /* Заменяем старые массивы новыми */
        for (int i = 0; i < m; i++) free(A[i]);
        free(A);
        free(b);
        
        m = rows_to_keep;
        A = new_A;
        b = new_b;
    }
    
    /* Освобождаем память */
    free(keep_row);
    free(phase_c);
    for (int i = 0; i < m; i++) free(phase_A[i]);
    free(phase_A);
    free(phase_x);
    free(phase_basis);
    
    return 1;
}

/* ===== ВЫВОД РЕЗУЛЬТАТА В JSON ===== */
void output_json(const char *filename) {
    FILE *f = fopen(filename, "w");
    if (!f) { perror("Cannot open output file"); return; }
    
    fprintf(f, "{\n");
    if (infeasible) {
        /* Задача не имеет решений */
        fprintf(f, "  \"status\": \"infeasible\",\n");
        fprintf(f, "  \"message\": \"The problem has no feasible solutions\"\n");
    } else {
        /* Вычисляем значение целевой функции в оптимуме */
        obj_value = 0.0;
        for (int j = 0; j < n; j++)
            obj_value += c[j] * x_opt[j];
        
        fprintf(f, "  \"status\": \"optimal\",\n");
        fprintf(f, "  \"objective\": %.10f,\n", obj_value);
        fprintf(f, "  \"x\": [");
        for (int j = 0; j < n; j++) {
            fprintf(f, "%.10f", x_opt[j]);
            if (j < n - 1) fprintf(f, ", ");
        }
        fprintf(f, "],\n");
        fprintf(f, "  \"basis\": [");
        for (int i = 0; i < final_basis_size; i++) {
            fprintf(f, "%d", final_basis[i]);
            if (i < final_basis_size - 1) fprintf(f, ", ");
        }
        fprintf(f, "]\n");
    }
    fprintf(f, "}\n");
    fclose(f);
}

/* ===== ГЛАВНАЯ ФУНКЦИЯ ===== */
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
    
    /* Решаем задачу симплекс-методом */
    solve_two_phase();
    
    /* Выводим результат */
    output_json("output.json");
    
    /* Освобождаем память */
    free_data();
    return 0;
}