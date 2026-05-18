#ifndef SEMAPHORE_H
#define SEMAPHORE_H

#include <stdatomic.h>
#include <stdbool.h>

typedef enum {
    SEM_SUCCESS = 0,
    SEM_ERROR_INVALID_VALUE = -1,
    SEM_ERROR_TIMEOUT = -2,
    SEM_ERROR_OVERFLOW = -3,
    SEM_ERROR_UNDERFLOW = -4
} sem_error_t;

typedef struct {
    _Atomic int value;
    _Atomic int wakeup_count;
    _Atomic int wait_count;
} semaphore_t;

sem_error_t sem_init(semaphore_t *sem, int value);
sem_error_t sem_wait(semaphore_t *sem);
sem_error_t sem_timedwait(semaphore_t *sem, int timeout_ms);
sem_error_t sem_post(semaphore_t *sem);
sem_error_t sem_destroy(semaphore_t *sem);
int sem_get_value(semaphore_t *sem);
bool sem_is_valid(semaphore_t *sem);

#endif