#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "matrix.h"

extern FILE* yyin;
extern int yyparse();
extern void yyerror(const char* s);

extern Matrix* A;
extern Matrix* A_inv;
extern Matrix* x;
extern int n;
extern int replace_index;

extern Matrix* l_vec;
extern double li_value;
extern Matrix* l_tilde;
extern Matrix* l_hat;
extern Matrix* A_tilde;
extern Matrix* A_tilde_inv;
extern Matrix* Q_matrix;

extern void process_data();
extern void write_output();

int main(int argc, char** argv) {
    const char* input_file = "input.json";
    
    if (argc > 1) {
        input_file = argv[1];
    }
    
    yyin = fopen(input_file, "r");
    if (!yyin) {
        perror("Cannot open input file");
        return 1;
    }
    
    if (yyparse() != 0) {
        fprintf(stderr, "Parse error\n");
        fclose(yyin);
        return 1;
    }
    
    fclose(yyin);
    
    if (!A || !A_inv || !x || n == 0 || replace_index == 0) {
        fprintf(stderr, "Error: incomplete input data\n");
        return 1;
    }
    
    Matrix* A_resized = matrix_create(n, n);
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < n; j++) {
            A_resized->data[i][j] = A->data[i][j];
        }
    }
    matrix_free(A);
    A = A_resized;
    
    Matrix* A_inv_resized = matrix_create(n, n);
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < n; j++) {
            A_inv_resized->data[i][j] = A_inv->data[i][j];
        }
    }
    matrix_free(A_inv);
    A_inv = A_inv_resized;
    
    Matrix* x_resized = matrix_create(n, 1);
    for (int i = 0; i < n; i++) {
        x_resized->data[i][0] = x->data[i][0];
    }
    matrix_free(x);
    x = x_resized;
    
    process_data();
    write_output();
    
    printf("Output written to output.json\n");
    
    matrix_free(A);
    matrix_free(A_inv);
    matrix_free(x);
    matrix_free(A_tilde);
    matrix_free(A_tilde_inv);
    matrix_free(l_vec);
    matrix_free(l_tilde);
    matrix_free(l_hat);
    matrix_free(Q_matrix);
    
    return 0;
}
