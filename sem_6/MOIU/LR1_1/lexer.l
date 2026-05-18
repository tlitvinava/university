%{
#include "parser.tab.h"
#include <string.h>
#include <stdlib.h>
%}

%option noyywrap
%option nounput
%option noinput

%%

\{         { return '{'; }
\}         { return '}'; }
\[         { return '['; }
\]         { return ']'; }
\,         { return ','; }
\:         { return ':'; }

\"([^\"]*)\"  {
    size_t len = yyleng;
    char *s = (char*)malloc(len - 1);
    memcpy(s, yytext + 1, len - 2);
    s[len - 2] = '\0';
    yylval.string = s;
    return STRING;
}

-?[0-9]+(\.[0-9]+)? {
    yylval.num = atof(yytext);
    return NUMBER;
}

[ \t\r\n]+  { }

.           { }

%%