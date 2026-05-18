#!/bin/bash
set -e
apt-get update -qq
apt-get install -y -qq flex bison gcc make > /dev/null 2>&1
cd /project
flex -o lex.yy.c lexer.l
bison -d -o parser.tab.c parser.y
gcc -Wall -O2 -o lab1 lex.yy.c parser.tab.c main.c -lm
./lab1 input.json