%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "matrix.h"

extern FILE* yyin;
extern int yylex();
extern int yyparse();
extern void yyerror(const char* s);

int yydebug = 0;

void process_data();
void write_output();

#define MAX_MATRIX_SIZE 10

Matrix* A = NULL;
Matrix* A_inv = NULL;
Matrix* x = NULL;
int n = 0;
int replace_index = 0;

Matrix* current_matrix = NULL;
int current_row = 0;
int current_col = 0;

Matrix* l_vec = NULL;
double li_value = 0;
Matrix* l_tilde = NULL;
Matrix* l_hat = NULL;
Matrix* A_tilde = NULL;
Matrix* A_tilde_inv = NULL;
Matrix* Q_matrix = NULL;

Matrix* temp_row = NULL;

void process_data();
void write_output();
%}

%union {
    int ival;
    double dval;
    char* sval;
}

%token LBRACE RBRACE LBRACKET RBRACKET COMMA COLON QUOTE STRING
%token <ival> INTEGER
%token <dval> DOUBLE
%token <sval> STRING

%type <ival> size_value
%type <dval> number

%%

json
    : LBRACE members RBRACE
    ;

members
    : member
    | members COMMA member
    ;

member
    : STRING COLON size_value {
        if (strcmp($1, "size") == 0) {
            n = $3;
        }
        free($1);
    }
    | STRING COLON LBRACKET rows RBRACKET {
        if (strcmp($1, "A") == 0) {
            A = current_matrix;
            current_matrix = NULL;
        } else if (strcmp($1, "A_inv") == 0) {
            A_inv = current_matrix;
            current_matrix = NULL;
        } else if (strcmp($1, "x") == 0) {
            x = current_matrix;
            current_matrix = NULL;
        }
        free($1);
    }
    | STRING COLON number {
        if (strcmp($1, "i") == 0) {
            replace_index = (int)$3;
        }
        free($1);
    }
    ;

size_value
    : INTEGER { $$ = $1; }
    ;

rows
    : row {
        current_row++;
    }
    | rows COMMA row {
        current_row++;
    }
    ;

row
    : LBRACKET elements RBRACKET {
        if (current_matrix == NULL) {
            current_matrix = matrix_create(MAX_MATRIX_SIZE, MAX_MATRIX_SIZE);
            current_matrix->rows = 0;
            current_matrix->cols = current_col;
        }
        current_matrix->rows++;
        current_col = 0;
    }
    ;

elements
    : number {
        if (current_matrix == NULL) {
            current_matrix = matrix_create(MAX_MATRIX_SIZE, MAX_MATRIX_SIZE);
            current_matrix->rows = 0;
            current_matrix->cols = 0;
        }
        if (current_col >= MAX_MATRIX_SIZE || current_row >= MAX_MATRIX_SIZE) {
            yyerror("Matrix too large");
            exit(1);
        }
        current_matrix->data[current_row][current_col] = $1;
        current_col++;
    }
    | elements COMMA number {
        if (current_col >= MAX_MATRIX_SIZE) {
            yyerror("Matrix too large");
            exit(1);
        }
        current_matrix->data[current_row][current_col] = $3;
        current_col++;
    }
    ;

number
    : INTEGER { $$ = (double)$1; }
    | DOUBLE { $$ = $1; }
    ;

%%

void process_data() {
    Matrix* A_col = matrix_column(A, replace_index - 1);
    
    A_tilde = matrix_copy(A);
    matrix_replace_column(A_tilde, replace_index - 1, x);
    
    l_vec = matrix_multiply(A_inv, x);
    li_value = l_vec->data[replace_index - 1][0];
    
    l_tilde = matrix_copy(l_vec);
    l_tilde->data[replace_index - 1][0] = 1.0;
    
    l_hat = matrix_copy(l_vec);
    l_hat->data[replace_index - 1][0] = 0.0;
    
    double denom = 1.0 + matrix_inner_product(l_hat, A_col);
    
    if (fabs(denom) < 1e-10) {
        fprintf(stderr, "Error: denominator is too small\n");
        exit(1);
    }
    
    Matrix* A_col_t = matrix_transpose(A_col);
    Matrix* u_t = matrix_multiply(A_inv, A_col_t);
    Matrix* v_t = matrix_transpose(l_hat);
    
    Matrix* term1 = matrix_multiply_scalar(A_inv, 1.0 / li_value);
    Matrix* term2 = matrix_multiply_scalar(
        matrix_multiply(u_t, v_t), 
        -1.0 / (li_value * denom)
    );
    
    A_tilde_inv = matrix_add(term1, term2);
    
    Matrix* l_hat_row = matrix_create(1, n);
    for (int j = 0; j < n; j++) {
        l_hat_row->data[0][j] = l_hat->data[j][0];
    }
    
    Q_matrix = matrix_copy(A_inv);
    matrix_replace_row(Q_matrix, replace_index - 1, l_hat_row);
    
    matrix_free(term1);
    matrix_free(term2);
    matrix_free(A_col);
    matrix_free(A_col_t);
    matrix_free(u_t);
    matrix_free(v_t);
    matrix_free(l_hat_row);
}

void write_output() {
    FILE* fp = fopen("output.json", "w");
    if (!fp) {
        perror("Cannot open output.json");
        exit(1);
    }
    
    fprintf(fp, "{\n");
    
    fprintf(fp, "    \"A_tilde\": [\n");
    for (int i = 0; i < A_tilde->rows; i++) {
        fprintf(fp, "        [");
        for (int j = 0; j < A_tilde->cols; j++) {
            fprintf(fp, "%.6g", A_tilde->data[i][j]);
            if (j < A_tilde->cols - 1) fprintf(fp, ", ");
        }
        fprintf(fp, "]");
        if (i < A_tilde->rows - 1) fprintf(fp, ",");
        fprintf(fp, "\n");
    }
    fprintf(fp, "    ],\n");
    
    fprintf(fp, "    \"A_tilde_inv\": [\n");
    for (int i = 0; i < A_tilde_inv->rows; i++) {
        fprintf(fp, "        [");
        for (int j = 0; j < A_tilde_inv->cols; j++) {
            fprintf(fp, "%.6g", A_tilde_inv->data[i][j]);
            if (j < A_tilde_inv->cols - 1) fprintf(fp, ", ");
        }
        fprintf(fp, "]");
        if (i < A_tilde_inv->rows - 1) fprintf(fp, ",");
        fprintf(fp, "\n");
    }
    fprintf(fp, "    ],\n");
    
    fprintf(fp, "    \"l\": [");
    for (int i = 0; i < l_vec->rows; i++) {
        fprintf(fp, "[%.6g]", l_vec->data[i][0]);
        if (i < l_vec->rows - 1) fprintf(fp, ", ");
    }
    fprintf(fp, "],\n");
    
    fprintf(fp, "    \"li\": %.6g,\n", li_value);
    
    fprintf(fp, "    \"l_tilde\": [");
    for (int i = 0; i < l_tilde->rows; i++) {
        fprintf(fp, "[%.6g]", l_tilde->data[i][0]);
        if (i < l_tilde->rows - 1) fprintf(fp, ", ");
    }
    fprintf(fp, "],\n");
    
    fprintf(fp, "    \"l_hat\": [");
    for (int i = 0; i < l_hat->rows; i++) {
        fprintf(fp, "[%.6g]", l_hat->data[i][0]);
        if (i < l_hat->rows - 1) fprintf(fp, ", ");
    }
    fprintf(fp, "],\n");
    
    fprintf(fp, "    \"Q\": [\n");
    for (int i = 0; i < Q_matrix->rows; i++) {
        fprintf(fp, "        [");
        for (int j = 0; j < Q_matrix->cols; j++) {
            fprintf(fp, "%.6g", Q_matrix->data[i][j]);
            if (j < Q_matrix->cols - 1) fprintf(fp, ", ");
        }
        fprintf(fp, "]");
        if (i < Q_matrix->rows - 1) fprintf(fp, ",");
        fprintf(fp, "\n");
    }
    fprintf(fp, "    ]\n");
    
    fprintf(fp, "}\n");
    
    fclose(fp);
}

void yyerror(const char* s) {
    fprintf(stderr, "Parse error: %s\n", s);
}
