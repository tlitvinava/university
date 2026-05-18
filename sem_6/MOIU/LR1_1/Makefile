CC = gcc
CFLAGS = -Wall -O2

FLEX = flex
BISON = bison

LEXER = lexer.l
PARSER = parser.y
MAIN = main.c

LEX_C = lex.yy.c
PARSER_C = parser.tab.c
PARSER_H = parser.tab.h

OUTPUT = lab1

all: $(OUTPUT)

$(LEX_C): $(LEXER)
	$(FLEX) -o $(LEX_C) $(LEXER)

$(PARSER_C): $(PARSER)
	$(BISON) -d -o $(PARSER_C) $(PARSER)

$(OUTPUT): $(LEX_C) $(PARSER_C) $(MAIN)
	$(CC) $(CFLAGS) -o $(OUTPUT) $(LEX_C) $(PARSER_C) $(MAIN) -lm

clean:
	rm -f $(LEX_C) $(PARSER_C) $(PARSER_H) $(OUTPUT)