@echo off
echo Building Custom Semaphore...

gcc -std=c11 -Wall -Wextra -O2 main.c semaphore.c -o semaphore_test.exe

if %ERRORLEVEL% NEQ 0 (
    echo Build failed!
    exit /b 1
)

echo Build successful!
echo.
echo Usage: semaphore_test.exe [sem_value] [num_threads] [iterations] [delay_mode]
echo Example: semaphore_test.exe 2 5 10 0
