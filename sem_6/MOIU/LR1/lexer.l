%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "parser.h"
%}

%option noyywrap
%option yylineno

%%

[ \t\r\n]+    { /* пропускаем пробелы */ }
[{]            { return LBRACE; }
[}]            { return RBRACE; }
[\[]           { return LBRACKET; }
[\]]           { return RBRACKET; }
[,]            { return COMMA; }
[:]            { return COLON; }
[0-9]+         { 
                  yylval.ival = atoi(yytext); 
                  return INTEGER; 
              }
[0-9]*\.[0-9]+ {
                  yylval.dval = atof(yytext); 
                  return DOUBLE;
              }
[0-9]+\.[0-9]* {
                  yylval.dval = atof(yytext); 
                  return DOUBLE;
              }
-?[0-9]+\.[0-9]* {
                  yylval.dval = atof(yytext); 
                  return DOUBLE;
              }
-?[0-9]*\.[0-9]+ {
                  yylval.dval = atof(yytext); 
                  return DOUBLE;
              }
-?[0-9]+       {
                  yylval.ival = atoi(yytext); 
                  return INTEGER;
              }
["]            { return QUOTE; }
[a-zA-Z_][a-zA-Z0-9_]* { 
                  yylval.sval = strdup(yytext); 
                  return STRING; 
              }
.              { /* игнорируем остальное */ }

%%
