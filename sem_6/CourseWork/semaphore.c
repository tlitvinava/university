#include "semaphore.h"
#include <windows.h>
#include <limits.h>

sem_error_t sem_init(semaphore_t *sem, int value) {
    if (sem == NULL) {
        return SEM_ERROR_INVALID_VALUE;
    }
    if (value < 0) {
        return SEM_ERROR_INVALID_VALUE;
    }
    atomic_init(&sem->value, value);
    atomic_init(&sem->wakeup_count, 0);
    atomic_init(&sem->wait_count, 0);
    return SEM_SUCCESS;
}

sem_error_t sem_wait(semaphore_t *sem) {
    if (sem == NULL) {
        return SEM_ERROR_INVALID_VALUE;
    }
    
    atomic_fetch_add(&sem->wait_count, 1);
    
    int v;
    bool success = false;
    int retry_count = 0;
    const int MAX_RETRIES = 1000000;
    
    while (!success && retry_count < MAX_RETRIES) {
        v = atomic_load(&sem->value);
        
        if (v > 0) {
            int desired = v - 1;
            if (atomic_compare_exchange_weak(&sem->value, &v, desired)) {
                success = true;
                break;
            }
            retry_count++;
            continue;
        }
        
        retry_count++;
        if (retry_count % 100 == 0) {
            Sleep(1);
        } else {
            SwitchToThread();
        }
    }
    
    atomic_fetch_sub(&sem->wait_count, 1);
    
    if (!success) {
        return SEM_ERROR_TIMEOUT;
    }
    
    return SEM_SUCCESS;
}

sem_error_t sem_timedwait(semaphore_t *sem, int timeout_ms) {
    if (sem == NULL) {
        return SEM_ERROR_INVALID_VALUE;
    }
    
    atomic_fetch_add(&sem->wait_count, 1);
    
    DWORD start_time = GetTickCount();
    int v;
    bool success = false;
    
    while (!success) {
        DWORD elapsed = GetTickCount() - start_time;
        if (elapsed >= (DWORD)timeout_ms) {
            atomic_fetch_sub(&sem->wait_count, 1);
            return SEM_ERROR_TIMEOUT;
        }
        
        v = atomic_load(&sem->value);
        
        if (v > 0) {
            int desired = v - 1;
            if (atomic_compare_exchange_weak(&sem->value, &v, desired)) {
                success = true;
                break;
            }
        }
        
        if (elapsed < 10) {
            SwitchToThread();
        } else {
            Sleep(1);
        }
    }
    
    atomic_fetch_sub(&sem->wait_count, 1);
    return SEM_SUCCESS;
}

sem_error_t sem_post(semaphore_t *sem) {
    if (sem == NULL) {
        return SEM_ERROR_INVALID_VALUE;
    }
    
    int current = atomic_load(&sem->value);
    
    if (current == INT_MAX) {
        return SEM_ERROR_OVERFLOW;
    }
    
    if (current < 0) {
        return SEM_ERROR_UNDERFLOW;
    }
    
    atomic_fetch_add(&sem->value, 1);
    return SEM_SUCCESS;
}

sem_error_t sem_destroy(semaphore_t *sem) {
    if (sem == NULL) {
        return SEM_ERROR_INVALID_VALUE;
    }
    
    int waiting = atomic_load(&sem->wait_count);
    
    if (waiting > 0) {
        return SEM_ERROR_INVALID_VALUE;
    }
    
    return SEM_SUCCESS;
}

int sem_get_value(semaphore_t *sem) {
    if (sem == NULL) {
        return -1;
    }
    return atomic_load(&sem->value);
}

bool sem_is_valid(semaphore_t *sem) {
    return sem != NULL;
}