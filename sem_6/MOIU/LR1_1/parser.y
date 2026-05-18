%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#define MAX_N 10

extern int n_global;
extern int col_i;
extern double A[MAX_N][MAX_N];
extern double A_inv[MAX_N][MAX_N];
extern double x_vec[MAX_N];

extern FILE *yyin;

int cur_row = 0, cur_col = 0;
char current_key[32] = "";

void yyerror(const char *s);
int yylex(void);

%}

%union {
    double num;
    char *string;
}

%token <num> NUMBER
%token <string> STRING

%token '{' '}' '[' ']' ',' ':'

%%

json
    : '{' '}'
    | '{' members '}'
    ;

members
    : pair
    | members ',' pair
    ;

pair
    : STRING ':' NUMBER
      {
          strncpy(current_key, $1, 31);
          current_key[31] = '\0';
          free($1);
          fprintf(stderr, "PAIR: key='%s', value=%f\n", current_key, $3);
          
          if (strcmp(current_key, "n") == 0) {
              n_global = (int)round($3);
          }
          else if (strcmp(current_key, "i") == 0) {
              col_i = (int)round($3);
          }
      }
    | STRING ':' array
      {
          strncpy(current_key, $1, 31);
          current_key[31] = '\0';
          fprintf(stderr, "PAIR: key='%s' -> array\n", current_key);
          free($1);
      }
    ;

array
    : '[' 
      {
          cur_row = 0; cur_col = 0;
          fprintf(stderr, "ARRAY: start for key='%s'\n", current_key);
          if (strcmp(current_key, "x") == 0) cur_row = 0;
      }
      numbers ']'
      {
          fprintf(stderr, "ARRAY: end\n");
      }
    ;

numbers
    : NUMBER
      {
          if (n_global > 0) {
              if (strcmp(current_key, "A") == 0) {
                  A[cur_row][cur_col++] = $1;
                  if (cur_col >= n_global) { cur_col = 0; cur_row++; }
              }
              else if (strcmp(current_key, "A_inv") == 0) {
                  A_inv[cur_row][cur_col++] = $1;
                  if (cur_col >= n_global) { cur_col = 0; cur_row++; }
              }
              else if (strcmp(current_key, "x") == 0) {
                  x_vec[cur_row++] = $1;
              }
          }
      }
    | numbers ',' NUMBER
      {
          if (n_global > 0) {
              if (strcmp(current_key, "A") == 0) {
                  A[cur_row][cur_col++] = $3;
                  if (cur_col >= n_global) { cur_col = 0; cur_row++; }
              }
              else if (strcmp(current_key, "A_inv") == 0) {
                  A_inv[cur_row][cur_col++] = $3;
                  if (cur_col >= n_global) { cur_col = 0; cur_row++; }
              }
              else if (strcmp(current_key, "x") == 0) {
                  x_vec[cur_row++] = $3;
              }
          }
      }
    ;

%%

void yyerror(const char *s) {
    fprintf(stderr, "parse error: %s\n", s);
}