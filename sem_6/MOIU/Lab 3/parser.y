%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

/* ============================================================================
   ОСНОВНАЯ ФАЗА СИМПЛЕКС-МЕТОДА ДЛЯ ЗАДАЧИ ЛП В КАНОНИЧЕСКОЙ ФОРМЕ
   
   Задача: максимизировать c^T x при ограничениях Ax = b, x >= 0
   
   Входные данные в формате JSON:
   {
     "n": число_переменных,
     "m": число_ограничений,
     "c": [коэффициенты_целевой_функции],
     "A": [[матрица_ограничений]],
     "b": [правые_части],
     "basis": [начальные_базисные_индексы]
   }
   
   Алгоритм реализует основную фазу симплекс-метода:
   1. Начинаем с базисного допустимого плана (x_B = A_B^{-1} b, x_N = 0)
   2. Вычисляем вектор оценок Δ = c - u^T A
   3. Если все Δ <= 0 -> оптимальный план
   4. Иначе выбираем входящую переменную (с положительной оценкой)
   5. Вычисляем направление z = A_B^{-1} A_{j0}
   6. Находим минимальное отношение θ = min(x_B[i] / z[i]) для z[i] > 0
   7. Если все z[i] <= 0 -> задача неограничена
   8. Меняем базис: выходящая переменная заменяется на входящую
   9. Обновляем план и повторяем
   ============================================================================ */

extern FILE *yyin;

/* ===== ДАННЫЕ ЗАДАЧИ ===== */
int vars_num;                      /* n - число переменных */
int constraints_num;               /* m - число ограничений */
double *objective_coeffs;          /* вектор c (размер n) */
double **constraint_matrix;        /* матрица A (размер m x n) */
double *rhs_vector;                /* вектор b (размер m) */
int *basis_indices;                /* начальные базисные индексы (1-индексация) */

/* ===== ФЛАГИ ПАРСИНГА ===== */
int parsing_matrix = 0;            /* флаг: сейчас парсим матрицу A */
int parsing_vector = 0;            /* флаг: сейчас парсим вектор */
int current_row, current_col;      /* текущая позиция при парсинге матрицы */
int current_index;                 /* текущий индекс при парсинге вектора */
int error_flag = 0;                /* флаг ошибки парсинга */

/* ===== РЕЗУЛЬТАТЫ СИМПЛЕКС-МЕТОДА ===== */
double *solution_vector;           /* оптимальный план x (размер n) */
double objective_value;            /* значение целевой функции в оптимуме */
int unbounded = 0;                 /* флаг: задача неограничена */
int *final_basis_indices;          /* финальные базисные индексы */

int debug_mode = 1;                /* режим отладки (вывод промежуточных результатов) */

/* ===== ПРОТОТИПЫ ФУНКЦИЙ ===== */
void yyerror(const char *s);
int yylex(void);
void allocate_data();              /* выделение памяти */
void free_data();                  /* освобождение памяти */
void compute_initial_x();          /* вычисление начального допустимого плана */
int invert_matrix(double **mat, double **inv, int size);  /* обращение матрицы */
void simplex_main_phase();         /* ОСНОВНАЯ ФАЗА СИМПЛЕКС-МЕТОДА */
void output_json(const char *filename);  /* вывод результата в JSON */
%}

/* ===== ТОКЕНЫ ДЛЯ ПАРСИНГА JSON ===== */
%union {
    double num;
}

%token TOKEN_N TOKEN_M TOKEN_C TOKEN_A TOKEN_B TOKEN_BASIS
%token <num> NUMBER
%token ',' ':' '[' ']' '{' '}'

%%

/* ===== ГРАММАТИКА ДЛЯ ПАРСИНГА ВХОДНОГО JSON ===== */
input: '{' fields '}' ;

fields: field | fields ',' field;

field: n_field | m_field | c_field | A_field | b_field | basis_field;

/* Поле "n" - число переменных */
n_field: TOKEN_N ':' NUMBER { vars_num = (int)$3; };

/* Поле "m" - число ограничений (после него выделяем память) */
m_field: TOKEN_M ':' NUMBER { constraints_num = (int)$3; allocate_data(); };

/* Поле "c" - коэффициенты целевой функции */
c_field: TOKEN_C ':' { parsing_vector = 1; current_index = 0; } vector_c { parsing_vector = 0; };

vector_c: '[' number_list_c ']';

number_list_c: NUMBER {
    if (parsing_vector) objective_coeffs[current_index++] = $1;
} | number_list_c ',' NUMBER {
    if (parsing_vector) objective_coeffs[current_index++] = $3;
};

/* Поле "A" - матрица ограничений */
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
    if (parsing_matrix) constraint_matrix[current_row][current_col++] = $1;
} | number_list_A ',' NUMBER {
    if (parsing_matrix) constraint_matrix[current_row][current_col++] = $3;
};

/* Поле "b" - вектор правых частей */
b_field: TOKEN_B ':' { parsing_vector = 1; current_index = 0; } vector_b { parsing_vector = 0; };

vector_b: '[' number_list_b ']';

number_list_b: NUMBER {
    if (parsing_vector) rhs_vector[current_index++] = $1;
} | number_list_b ',' NUMBER {
    if (parsing_vector) rhs_vector[current_index++] = $3;
};

/* Поле "basis" - начальные базисные индексы */
basis_field: TOKEN_BASIS ':' { parsing_vector = 1; current_index = 0; } vector_basis { parsing_vector = 0; };

vector_basis: '[' number_list_basis ']';

number_list_basis: NUMBER {
    if (parsing_vector) basis_indices[current_index++] = (int)$1;
} | number_list_basis ',' NUMBER {
    if (parsing_vector) basis_indices[current_index++] = (int)$3;
};

%%

/* ============================================================================
   ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
   ============================================================================ */

void yyerror(const char *s) {
    fprintf(stderr, "Parse error: %s\n", s);
    error_flag = 1;
}

/* Выделение памяти под все массивы задачи */
void allocate_data() {
    objective_coeffs = (double*)malloc(vars_num * sizeof(double));
    rhs_vector = (double*)malloc(constraints_num * sizeof(double));
    basis_indices = (int*)malloc(constraints_num * sizeof(int));
    constraint_matrix = (double**)malloc(constraints_num * sizeof(double*));
    for (int i = 0; i < constraints_num; i++)
        constraint_matrix[i] = (double*)malloc(vars_num * sizeof(double));
    solution_vector = (double*)malloc(vars_num * sizeof(double));
    final_basis_indices = (int*)malloc(constraints_num * sizeof(int));
}

/* Освобождение памяти */
void free_data() {
    free(objective_coeffs); 
    free(rhs_vector); 
    free(basis_indices);
    for (int i = 0; i < constraints_num; i++) 
        free(constraint_matrix[i]);
    free(constraint_matrix);
    free(solution_vector);
    free(final_basis_indices);
}

/* ============================================================================
   ВЫЧИСЛЕНИЕ НАЧАЛЬНОГО ДОПУСТИМОГО ПЛАНА
   x_B = A_B^{-1} * b, x_N = 0
   ============================================================================ */
void compute_initial_x() {
    if (debug_mode) {
        fprintf(stderr, "[DEBUG] Computing initial feasible solution...\n");
        fprintf(stderr, "[DEBUG] Variables: %d, Constraints: %d\n", vars_num, constraints_num);
    }
    
    /* Строим базисную матрицу A_B из столбцов, соответствующих базисным индексам */
    double **A_B = (double**)malloc(constraints_num * sizeof(double*));
    double **inv_A_B = (double**)malloc(constraints_num * sizeof(double*));
    for (int i = 0; i < constraints_num; i++) {
        A_B[i] = (double*)malloc(constraints_num * sizeof(double));
        inv_A_B[i] = (double*)malloc(constraints_num * sizeof(double));
        for (int j = 0; j < constraints_num; j++) {
            /* basis_indices содержат номера базисных столбцов (1-индексация) */
            A_B[i][j] = constraint_matrix[i][basis_indices[j] - 1];
        }
    }
    
    /* Находим обратную матрицу A_B^{-1} */
    if (!invert_matrix(A_B, inv_A_B, constraints_num)) {
        fprintf(stderr, "Initial basis matrix is singular!\n");
        exit(1);
    }
    
    /* Вычисляем базисные переменные: x_B = inv_A_B * b */
    double *xB = (double*)malloc(constraints_num * sizeof(double));
    for (int i = 0; i < constraints_num; i++) {
        xB[i] = 0.0;
        for (int j = 0; j < constraints_num; j++)
            xB[i] += inv_A_B[i][j] * rhs_vector[j];
        
        /* Проверка допустимости: все базисные переменные должны быть >= 0 */
        if (xB[i] < -1e-9) {
            fprintf(stderr, "Initial basic solution is not feasible (x[%d] = %f < 0)\n", 
                    basis_indices[i], xB[i]);
            exit(1);
        }
        if (xB[i] < 0) xB[i] = 0.0;  /* коррекция -0.0 */
        solution_vector[basis_indices[i] - 1] = xB[i];
    }
    
    if (debug_mode) {
        fprintf(stderr, "[DEBUG] Initial basic variables:\n");
        for (int i = 0; i < constraints_num; i++) {
            fprintf(stderr, "[DEBUG]   x[%d] = %f\n", basis_indices[i], xB[i]);
        }
    }
    
    /* Небазисные переменные = 0 */
    for (int j = 0; j < vars_num; j++) {
        int is_basic = 0;
        for (int i = 0; i < constraints_num; i++)
            if (basis_indices[i] - 1 == j) { is_basic = 1; break; }
        if (!is_basic) solution_vector[j] = 0.0;
    }
    
    free(xB);
    for (int i = 0; i < constraints_num; i++) { 
        free(A_B[i]); 
        free(inv_A_B[i]); 
    }
    free(A_B); 
    free(inv_A_B);
}

/* ============================================================================
   ОБРАЩЕНИЕ МАТРИЦЫ МЕТОДОМ ГАУССА-ЖОРДАНА
   Вход: mat - квадратная матрица размера size
   Выход: inv - обратная матрица (если существует)
   Возвращает: 1 - успех, 0 - матрица вырождена
   ============================================================================ */
int invert_matrix(double **mat, double **inv, int size) {
    /* Создаём расширенную матрицу [mat | I] */
    double **aug = (double**)malloc(size * sizeof(double*));
    for (int i = 0; i < size; i++) {
        aug[i] = (double*)malloc(2 * size * sizeof(double));
        for (int j = 0; j < size; j++) 
            aug[i][j] = mat[i][j];                 /* копируем исходную матрицу */
        for (int j = size; j < 2 * size; j++) 
            aug[i][j] = (j - size == i) ? 1.0 : 0.0;  /* добавляем единичную */
    }
    
    /* Прямой ход метода Гаусса (приведение к единичной матрице) */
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

/* ============================================================================
   ОСНОВНАЯ ФАЗА СИМПЛЕКС-МЕТОДА
   
   Алгоритм:
   1. На входе: задача (1) и начальный базисный допустимый план (x, B)
   2. На каждой итерации:
      - Строим базисную матрицу A_B и находим A_B^{-1}
      - Вычисляем потенциалы u^T = c_B^T * A_B^{-1}
      - Вычисляем вектор оценок Δ^T = c^T - u^T * A
      - Если Δ <= 0 -> текущий план оптимален
      - Иначе выбираем входящий индекс j0 (с Δ[j0] > 0)
      - Вычисляем z = A_B^{-1} * A_{j0}
      - Вычисляем θ_i = x_{j_i} / z_i для z_i > 0, иначе ∞
      - Если θ0 = ∞ -> задача неограничена
      - Иначе выбираем выходящий индекс k (где достигнут минимум)
      - Обновляем базис: заменяем j_k на j0
      - Обновляем план: x_{j0} = θ0, x_{j_i} = x_{j_i} - θ0 * z_i, x_{j*} = 0
   ============================================================================ */
void simplex_main_phase() {
    if (debug_mode) {
        fprintf(stderr, "[DEBUG] Starting main simplex phase...\n");
    }
    
    /* ===== ВЫДЕЛЕНИЕ ПАМЯТИ ===== */
    double **A_B = (double**)malloc(constraints_num * sizeof(double*));
    double **inv_A_B = (double**)malloc(constraints_num * sizeof(double*));
    for (int i = 0; i < constraints_num; i++) {
        A_B[i] = (double*)malloc(constraints_num * sizeof(double));
        inv_A_B[i] = (double*)malloc(constraints_num * sizeof(double));
    }
    double *u = (double*)malloc(constraints_num * sizeof(double));   /* потенциалы */
    double *delta = (double*)malloc(vars_num * sizeof(double));      /* вектор оценок */
    double *z = (double*)malloc(constraints_num * sizeof(double));   /* направление */
    double *theta = (double*)malloc(constraints_num * sizeof(double)); /* отношения */
    double *xB = (double*)malloc(constraints_num * sizeof(double));   /* базисные переменные */

    /* Текущий базис и значения базисных переменных */
    int *cur_basis = (int*)malloc(constraints_num * sizeof(int));
    memcpy(cur_basis, basis_indices, constraints_num * sizeof(int));
    for (int i = 0; i < constraints_num; i++) 
        xB[i] = solution_vector[cur_basis[i] - 1];

    int iteration = 0;
    const int max_iter = 1000;
    
    while (iteration++ < max_iter) {
        if (debug_mode) {
            fprintf(stderr, "[DEBUG] === Iteration %d ===\n", iteration);
        }
        
        /* ===== ШАГ 1: Построение базисной матрицы A_B ===== */
        for (int i = 0; i < constraints_num; i++)
            for (int j = 0; j < constraints_num; j++)
                A_B[i][j] = constraint_matrix[i][cur_basis[j] - 1];
        
        /* ===== ШАГ 2: Нахождение обратной матрицы A_B^{-1} ===== */
        if (!invert_matrix(A_B, inv_A_B, constraints_num)) {
            fprintf(stderr, "Basis matrix singular at iteration %d\n", iteration);
            exit(1);
        }
        
        /* ===== ШАГ 3: Вычисление потенциалов u^T = c_B^T * A_B^{-1} ===== */
        double *cB = (double*)malloc(constraints_num * sizeof(double));
        for (int i = 0; i < constraints_num; i++) 
            cB[i] = objective_coeffs[cur_basis[i] - 1];
        
        for (int i = 0; i < constraints_num; i++) {
            u[i] = 0.0;
            for (int j = 0; j < constraints_num; j++)
                u[i] += cB[j] * inv_A_B[j][i];
        }
        
        /* ===== ШАГ 4: Вычисление вектора оценок Δ^T = c^T - u^T * A ===== */
        for (int j = 0; j < vars_num; j++) {
            double uA = 0.0;
            for (int i = 0; i < constraints_num; i++) 
                uA += u[i] * constraint_matrix[i][j];
            delta[j] = objective_coeffs[j] - uA;
        }
        
        if (debug_mode) {
            fprintf(stderr, "[DEBUG] Delta vector (reduced costs):\n");
            for (int j = 0; j < vars_num; j++) {
                fprintf(stderr, "[DEBUG]   delta[%d] = %f\n", j + 1, delta[j]);
            }
        }
        
        /* ===== ШАГ 5: Проверка критерия оптимальности ===== */
        /* Если все Δ <= 0, то текущий план оптимален */
        int optimal = 1;
        for (int j = 0; j < vars_num; j++) {
            if (delta[j] > 1e-9) { optimal = 0; break; }
        }
        
        if (optimal) {
            /* Вычисляем значение целевой функции */
            objective_value = 0.0;
            for (int j = 0; j < vars_num; j++) 
                objective_value += objective_coeffs[j] * solution_vector[j];
            memcpy(final_basis_indices, cur_basis, constraints_num * sizeof(int));
            
            if (debug_mode) {
                fprintf(stderr, "[DEBUG] Optimal solution found at iteration %d\n", iteration);
                fprintf(stderr, "[DEBUG] Objective value: %f\n", objective_value);
            }
            free(cB);
            break;
        }
        
        /* ===== ШАГ 6: Выбор входящего индекса j0 ===== */
        /* Берём первый индекс с положительной оценкой */
        int j0 = -1;
        for (int j = 0; j < vars_num; j++) {
            if (delta[j] > 1e-9) { j0 = j; break; }
        }
        
        if (debug_mode) {
            fprintf(stderr, "[DEBUG] Entering variable: x[%d] (delta = %f)\n", j0 + 1, delta[j0]);
        }
        
        /* ===== ШАГ 7: Вычисление вектора z = A_B^{-1} * A_{j0} ===== */
        for (int i = 0; i < constraints_num; i++) {
            z[i] = 0.0;
            for (int k = 0; k < constraints_num; k++)
                z[i] += inv_A_B[i][k] * constraint_matrix[k][j0];
        }
        
        /* ===== ШАГ 8: Вычисление θ_i = x_{j_i} / z_i (для z_i > 0) ===== */
        double theta0 = INFINITY;
        int k = -1;  /* индекс выходящей переменной */
        for (int i = 0; i < constraints_num; i++) {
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
        
        if (debug_mode) {
            fprintf(stderr, "[DEBUG] Theta values:\n");
            for (int i = 0; i < constraints_num; i++) {
                fprintf(stderr, "[DEBUG]   theta[%d] = %f (z[%d] = %f, xB[%d] = %f)\n", 
                        i + 1, theta[i], i + 1, z[i], i + 1, xB[i]);
            }
            if (k != -1) {
                fprintf(stderr, "[DEBUG] Leaving variable: x[%d] (theta = %f)\n", 
                        cur_basis[k], theta0);
            }
        }
        
        /* ===== ШАГ 9-10: Проверка на неограниченность ===== */
        if (theta0 == INFINITY) {
            unbounded = 1;
            free(cB);
            break;
        }
        
        /* ===== ШАГ 11-12: Обновление базиса ===== */
        /* Заменяем выходящий индекс на входящий */
        cur_basis[k] = j0 + 1;
        
        /* ===== ШАГ 13: Обновление базисных переменных ===== */
        double new_xB_j0 = theta0;
        for (int i = 0; i < constraints_num; i++) {
            if (i != k) {
                xB[i] = xB[i] - theta0 * z[i];
                if (xB[i] < 0 && xB[i] > -1e-9) xB[i] = 0.0;  /* чистим -0.0 */
            }
        }
        xB[k] = new_xB_j0;
        
        /* Обновляем полный вектор solution_vector */
        for (int j = 0; j < vars_num; j++) solution_vector[j] = 0.0;
        for (int i = 0; i < constraints_num; i++) 
            solution_vector[cur_basis[i] - 1] = xB[i];
        
        if (debug_mode) {
            fprintf(stderr, "[DEBUG] Updated basic solution:\n");
            for (int j = 0; j < vars_num; j++) {
                if (solution_vector[j] != 0.0) {
                    fprintf(stderr, "[DEBUG]   x[%d] = %f\n", j + 1, solution_vector[j]);
                }
            }
        }
        
        free(cB);
    }
    
    /* ===== ОСВОБОЖДЕНИЕ ПАМЯТИ ===== */
    for (int i = 0; i < constraints_num; i++) {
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
    free(cur_basis);
}

/* ============================================================================
   ВЫВОД РЕЗУЛЬТАТА В JSON
   ============================================================================ */
void output_json(const char *filename) {
    FILE *f = fopen(filename, "w");
    if (!f) { 
        perror("Cannot open output file"); 
        return; 
    }
    
    fprintf(f, "{\n");
    if (unbounded) {
        fprintf(f, "  \"status\": \"unbounded\",\n");
        fprintf(f, "  \"message\": \"Objective function is not bounded above on the feasible set\"\n");
    } else {
        fprintf(f, "  \"status\": \"optimal\",\n");
        fprintf(f, "  \"objective\": %.10f,\n", objective_value);
        fprintf(f, "  \"x\": [");
        for (int j = 0; j < vars_num; j++) {
            fprintf(f, "%.10f", solution_vector[j]);
            if (j < vars_num - 1) fprintf(f, ", ");
        }
        fprintf(f, "],\n");
        fprintf(f, "  \"basis\": [");
        for (int i = 0; i < constraints_num; i++) {
            fprintf(f, "%d", final_basis_indices[i]);
            if (i < constraints_num - 1) fprintf(f, ", ");
        }
        fprintf(f, "]\n");
    }
    fprintf(f, "}\n");
    fclose(f);
    
    if (debug_mode) {
        fprintf(stderr, "[DEBUG] Output written to %s\n", filename);
    }
}

/* ============================================================================
   ГЛАВНАЯ ФУНКЦИЯ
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
    
    /* Проверка корректности входных данных */
    if (constraints_num != vars_num && constraints_num > vars_num) {
        fprintf(stderr, "Warning: constraints > variables, system may be overdetermined.\n");
    }
    
    if (debug_mode) {
        fprintf(stderr, "[DEBUG] Input parsed successfully\n");
        fprintf(stderr, "[DEBUG] n=%d, m=%d\n", vars_num, constraints_num);
    }
    
    /* Решаем задачу */
    compute_initial_x();      /* вычисляем начальный допустимый план */
    simplex_main_phase();     /* основная фаза симплекс-метода */
    output_json("output.json");  /* выводим результат */
    free_data();              /* освобождаем память */
    
    return 0;
}