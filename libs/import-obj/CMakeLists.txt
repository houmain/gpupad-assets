cmake_minimum_required(VERSION 3.12)
project(import-obj LANGUAGES CXX)

add_library(${PROJECT_NAME} MODULE module.cpp)
target_include_directories(${PROJECT_NAME} PRIVATE "${GPUPAD_INCLUDE_DIR}")
target_compile_features(${PROJECT_NAME} PRIVATE cxx_std_20)
set_target_properties(${PROJECT_NAME} PROPERTIES PREFIX "")
