#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>
#include <time.h>
#include "semaphore.h"

typedef struct {
    int thread_id;
    int iterations;
    int delay_mode;
    int sem_limit;
    semaphore_t *sem;
    FILE *log_file;
} thread_args_t;

static volatile LONG current_inside = 0;
static volatile LONG max_inside = 0;
static volatile LONG total_entries = 0;
static volatile LONG max_violations = 0;
static volatile LONG sem_errors = 0;

void print_usage(const char *prog_name) {
    printf("Usage: %s <sem_value> <num_threads> <iterations> <delay_mode>\n", prog_name);
    printf("  sem_value    - initial semaphore value (max concurrent threads)\n");
    printf("  num_threads  - number of threads to create\n");
    printf("  iterations   - number of iterations per thread\n");
    printf("  delay_mode   - 0: minimal (1000 cycles), 1: small (Sleep(1)), 2: large (10000 cycles)\n");
}

static DWORD WINAPI thread_worker(LPVOID arg) {
    thread_args_t *args = (thread_args_t *)arg;
    int tid = args->thread_id;
    int iterations = args->iterations;
    int delay_mode = args->delay_mode;
    int sem_limit = args->sem_limit;
    semaphore_t *sem = args->sem;
    sem_error_t err;
    
    for (int i = 0; i < iterations; i++) {
        err = sem_wait(sem);
        if (err != SEM_SUCCESS) {
            InterlockedIncrement(&sem_errors);
            fprintf(args->log_file, "[%10ld] Thread %d SEM_WAIT ERROR: %d\n", 
                    (long)time(NULL), tid, err);
            fflush(args->log_file);
            continue;
        }
        
        LONG before = InterlockedIncrement(&current_inside);
        LONG after = before;
        
        LONG current_max = max_inside;
        while (after > current_max) {
            if (InterlockedCompareExchange(&max_inside, after, current_max) == current_max) {
                break;
            }
            current_max = max_inside;
        }
        
        if (after > sem_limit) {
            InterlockedIncrement(&max_violations);
            fprintf(args->log_file, "[%10ld] Thread %d VIOLATION! inside: %ld, limit: %d\n", 
                    (long)time(NULL), tid, after, sem_limit);
        }
        
        InterlockedIncrement(&total_entries);
        
        fprintf(args->log_file, "[%10ld] Thread %d ENTERED (inside: %ld)\n", 
                (long)time(NULL), tid, after);
        fflush(args->log_file);
        
        if (delay_mode == 0) {
            for (volatile int j = 0; j < 1000; j++) { }
        } else if (delay_mode == 1) {
            Sleep(1);
        } else {
            for (volatile int j = 0; j < 10000; j++) { }
        }
        
        LONG leaving = InterlockedDecrement(&current_inside);
        
        fprintf(args->log_file, "[%10ld] Thread %d LEFT    (inside: %ld)\n", 
                (long)time(NULL), tid, leaving);
        fflush(args->log_file);
        
        err = sem_post(sem);
        if (err != SEM_SUCCESS) {
            InterlockedIncrement(&sem_errors);
            fprintf(args->log_file, "[%10ld] Thread %d SEM_POST ERROR: %d\n", 
                    (long)time(NULL), tid, err);
            fflush(args->log_file);
        }
        
        if (delay_mode == 0) {
            for (volatile int j = 0; j < 500; j++) { }
        } else if (delay_mode == 1) {
            SwitchToThread();
        }
    }
    
    return 0;
}

int main(int argc, char *argv[]) {
    if (argc != 5) {
        print_usage(argv[0]);
        return 1;
    }
    
    int sem_value = atoi(argv[1]);
    int num_threads = atoi(argv[2]);
    int iterations = atoi(argv[3]);
    int delay_mode = atoi(argv[4]);
    
    if (sem_value <= 0 || num_threads <= 0 || iterations <= 0) {
        fprintf(stderr, "Error: all numeric parameters must be positive\n");
        return 1;
    }
    
    if (delay_mode < 0 || delay_mode > 2) {
        fprintf(stderr, "Error: delay_mode must be 0, 1, or 2\n");
        return 1;
    }
    
    printf("=== Custom Semaphore Test ===\n");
    printf("Semaphore initial value: %d\n", sem_value);
    printf("Number of threads: %d\n", num_threads);
    printf("Iterations per thread: %d\n", iterations);
    printf("Delay mode: %d\n", delay_mode);
    printf("==============================\n\n");
    
    FILE *log_file = fopen("semaphore_log.txt", "w");
    if (!log_file) {
        perror("Failed to open log file");
        return 1;
    }
    
    semaphore_t sem;
    sem_error_t init_err = sem_init(&sem, sem_value);
    if (init_err != SEM_SUCCESS) {
        fprintf(stderr, "Failed to initialize semaphore: %d\n", init_err);
        fclose(log_file);
        return 1;
    }
    
    current_inside = 0;
    max_inside = 0;
    total_entries = 0;
    max_violations = 0;
    sem_errors = 0;
    
    HANDLE *threads = malloc(num_threads * sizeof(HANDLE));
    thread_args_t *args = malloc(num_threads * sizeof(thread_args_t));
    
    if (!threads || !args) {
        perror("Failed to allocate memory");
        fclose(log_file);
        sem_destroy(&sem);
        free(threads);
        free(args);
        return 1;
    }
    
    fprintf(log_file, "=== Test started: sem=%d, threads=%d, iter=%d, delay=%d ===\n",
            sem_value, num_threads, iterations, delay_mode);
    fflush(log_file);
    
    DWORD start_time = GetTickCount();
    
    for (int i = 0; i < num_threads; i++) {
        args[i].thread_id = i + 1;
        args[i].iterations = iterations;
        args[i].delay_mode = delay_mode;
        args[i].sem_limit = sem_value;
        args[i].sem = &sem;
        args[i].log_file = log_file;
        
        threads[i] = CreateThread(NULL, 0, thread_worker, &args[i], 0, NULL);
        if (threads[i] == NULL) {
            perror("Failed to create thread");
            fclose(log_file);
            sem_destroy(&sem);
            free(threads);
            free(args);
            return 1;
        }
    }
    
    WaitForMultipleObjects(num_threads, threads, TRUE, INFINITE);
    
    DWORD end_time = GetTickCount();
    double elapsed = (end_time - start_time) / 1000.0;
    
    fprintf(log_file, "=== Test finished ===\n");
    fclose(log_file);
    
    for (int i = 0; i < num_threads; i++) {
        CloseHandle(threads[i]);
    }
    
    printf("\n=== Results ===\n");
    printf("Execution time: %.3f seconds\n", elapsed);
    printf("Total critical section entries: %ld\n", total_entries);
    printf("Maximum concurrent threads inside: %ld\n", max_inside);
    printf("Expected maximum: %d\n", sem_value);
    printf("Access limit violations: %ld\n", max_violations);
    printf("Semaphore errors: %ld\n", sem_errors);
    
    if (max_inside <= sem_value && max_violations == 0 && sem_errors == 0) {
        printf("\n*** TEST PASSED: Semaphore correctly limited concurrent access ***\n");
    } else {
        printf("\n*** TEST FAILED: Semaphore did not correctly limit concurrent access ***\n");
        if (sem_errors > 0) {
            printf("*** Reason: Semaphore operations failed with errors ***\n");
        }
    }
    
    sem_destroy(&sem);
    free(threads);
    free(args);
    
    return 0;
}