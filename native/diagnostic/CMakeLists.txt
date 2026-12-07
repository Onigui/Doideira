cmake_minimum_required(VERSION 3.21)
project(DoideiraDiagnostic LANGUAGES C CXX)

if(NOT WIN32 OR NOT CMAKE_SIZEOF_VOID_P EQUAL 8)
    message(FATAL_ERROR "O diagnóstico nativo desta etapa requer Windows de 64 bits")
endif()
if(CMAKE_CXX_COMPILER_ID STREQUAL "MSVC")
    message(FATAL_ERROR "O runtime fixado do PS2Recomp usa extensões GNU. Prepare LLVM-MinGW com tools/prepare-ps2dev-windows.ps1 -WithHostCompiler")
endif()
if(NOT DEFINED PS2RECOMP_REVISION OR NOT IS_DIRECTORY "${DOIDEIRA_GENERATED}")
    message(FATAL_ERROR "Informe a revisão do PS2Recomp e o diretório dos fontes recompilados")
endif()

if(MINGW)
    add_link_options(-static)
endif()
set(PS2X_BUILD_RECOMP OFF CACHE BOOL "" FORCE)
set(PS2X_BUILD_ANALYZER OFF CACHE BOOL "" FORCE)
set(PS2X_BUILD_TEST OFF CACHE BOOL "" FORCE)
set(PS2X_BUILD_STUDIO OFF CACHE BOOL "" FORCE)
set(PS2X_ENABLE_FFMPEG OFF CACHE BOOL "" FORCE)
set(PS2X_ENABLE_DEBUG_UI OFF CACHE BOOL "" FORCE)
set(PS2X_ENABLE_AGRESSIVE_LOGS OFF CACHE BOOL "" FORCE)

include(FetchContent)
FetchContent_Declare(raylib
    GIT_REPOSITORY https://github.com/raysan5/raylib.git
    GIT_TAG 5.5
    GIT_SHALLOW TRUE
)
FetchContent_Declare(ps2recomp
    GIT_REPOSITORY https://github.com/ran-j/PS2Recomp.git
    GIT_TAG "${PS2RECOMP_REVISION}"
    PATCH_COMMAND "${CMAKE_COMMAND}" -DSOURCE_DIR=<SOURCE_DIR> -P "${CMAKE_CURRENT_SOURCE_DIR}/allow-overlay-reservations.cmake"
)
FetchContent_MakeAvailable(ps2recomp)

file(GLOB guest_sources CONFIGURE_DEPENDS "${DOIDEIRA_GENERATED}/*.cpp")
add_executable(doideira-diagnostic main.cpp ${guest_sources})
target_compile_features(doideira-diagnostic PRIVATE cxx_std_20)
target_include_directories(doideira-diagnostic PRIVATE "${DOIDEIRA_GENERATED}")
target_link_libraries(doideira-diagnostic PRIVATE ps2_runtime)
install(TARGETS doideira-diagnostic RUNTIME DESTINATION . COMPONENT doideira-diagnostic)
