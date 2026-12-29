cmake_minimum_required(VERSION 3.20)
project(Lab8 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

add_executable(Lab8 main.cpp)

# Prefer a system libjpeg (e.g. MSYS2 / vcpkg). Otherwise use the vendored
# static libjpeg-turbo in third_party/libjpeg so the project builds anywhere.
find_package(JPEG QUIET)
if(JPEG_FOUND)
    target_link_libraries(Lab8 PRIVATE JPEG::JPEG)
else()
    set(JPEG_LOCAL_DIR "${CMAKE_CURRENT_SOURCE_DIR}/third_party/libjpeg")
    target_include_directories(Lab8 PRIVATE "${JPEG_LOCAL_DIR}/include")
    target_link_libraries(Lab8 PRIVATE "${JPEG_LOCAL_DIR}/lib/libjpeg.a")
endif()
