%{
#include "parser.tab.h"
#include <string.h>
%}

%option noyywrap
%option nounput
%option noinput

%%

\"n\"            { return TOKEN_SIZE; }
\"M\"            { return TOKEN_A; }
\"M_inv\"        { return TOKEN_A_INV; }
\"b\"            { return TOKEN_X; }
\"k\"            { return TOKEN_I; }

[ \t\n\r]+       { /* ignore whitespace */ }

-?[0-9]+(\.[0-9]+)? {
    yylval.num = atof(yytext);
    return NUMBER;
}

","              { return ','; }
":"              { return ':'; }
"["              { return '['; }
"]"              { return ']'; }
"{"              { return '{'; }
"}"              { return '}'; }

.                { fprintf(stderr, "Unexpected character: %c\n", yytext[0]); }

%%