CC = gcc
CFLAGS = -std=c11 -Wall -Wextra -O2
LDFLAGS =

TARGET = semaphore_test.exe
SRCS = main.c semaphore.c
OBJS = $(SRCS:.c=.o)

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(OBJS) -o $@ $(LDFLAGS)

%.o: %.c semaphore.h
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	del /F $(OBJS) $(TARGET) semaphore_log.txt 2>NUL

.PHONY: all clean test test-correctness test-performance

test: test-correctness test-performance

test-correctness:
	echo. === Running Correctness Test ===
	echo Testing with sem_value=2, threads=5, iterations=10
	$(TARGET) 2 5 10 0

test-performance:
	echo. === Running Performance Test ===
	$(TARGET) 3 10 100 1
