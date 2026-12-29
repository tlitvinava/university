cmake_minimum_required(VERSION 3.15)
project(LR3_Rabin LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(LR3
    src/bigint.cpp
    src/utils.cpp
    src/rabin.cpp
    src/blocking.cpp
    src/main.cpp
)

target_include_directories(LR3 PRIVATE src ${CMAKE_CURRENT_SOURCE_DIR}/third_party/boost_1_87_0)
if(MSVC)
    target_compile_options(LR3 PRIVATE /W4)
else()
    target_compile_options(LR3 PRIVATE -Wall -Wextra -O2)
endif()

# пошаговая самопроверка (собирать отдельно: cmake --build . --target test_diag)
add_executable(test_diag
    src/bigint.cpp
    src/utils.cpp
    src/rabin.cpp
    src/blocking.cpp
    test_diag.cpp
)
target_include_directories(test_diag PRIVATE src ${CMAKE_CURRENT_SOURCE_DIR}/third_party/boost_1_87_0)
if(MSVC)
    target_compile_options(test_diag PRIVATE /W4)
else()
    target_compile_options(test_diag PRIVATE -Wall -Wextra -O2)
endif()
