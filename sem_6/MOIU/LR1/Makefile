CC = gcc
FLEX = flex
BISON = bison
CFLAGS = -Wall -Wextra -std=c99
LDFLAGS = -lm

LEXER = lexer.c
PARSER = parser.c

SOURCES = $(LEXER) $(PARSER) matrix.c main.c
OBJECTS = $(SOURCES:.c=.o)
TARGET = matrix_inverse

all: $(TARGET)

$(LEXER): lexer.l parser.h
	$(FLEX) -o $(LEXER) lexer.l

$(PARSER): parser.y parser.h
	$(BISON) -d -y -o $(PARSER) parser.y
	mv y.tab.c $(PARSER)
	mv y.tab.h parser.h

parser.h: $(PARSER)

$(TARGET): $(OBJECTS)
	$(CC) $(CFLAGS) -o $(TARGET) $(OBJECTS) $(LDFLAGS)

%.o: %.c matrix.h
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	rm -f $(OBJECTS) $(LEXER) $(PARSER) parser.h $(TARGET) output.json

.PHONY: all clean

run: $(TARGET)
	./$(TARGET) input.json
