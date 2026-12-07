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
find_package(Git REQUIRED)
FetchContent_Declare(raylib
    GIT_REPOSITORY https://github.com/raysan5/raylib.git
    GIT_TAG 5.5
    GIT_SHALLOW TRUE
)
FetchContent_Declare(ps2recomp
    GIT_REPOSITORY https://github.com/ran-j/PS2Recomp.git
    GIT_TAG "${PS2RECOMP_REVISION}"
    PATCH_COMMAND "${CMAKE_COMMAND}" -DSOURCE_DIR=<SOURCE_DIR> -P "${CMAKE_CURRENT_SOURCE_DIR}/allow-overlay-reservations.cmake"
    COMMAND "${CMAKE_COMMAND}" -DSOURCE_DIR=<SOURCE_DIR> -P "${CMAKE_CURRENT_SOURCE_DIR}/expose-dispatch-result.cmake"
    COMMAND "${CMAKE_COMMAND}" "-DGIT_EXECUTABLE=${GIT_EXECUTABLE}" -DSOURCE_DIR=<SOURCE_DIR> -P "${CMAKE_CURRENT_SOURCE_DIR}/apply-iop-rpc-bind.cmake"
)
FetchContent_MakeAvailable(ps2recomp)

file(TO_CMAKE_PATH "${DOIDEIRA_GENERATED}" guest_directory)
file(GLOB guest_sources CONFIGURE_DEPENDS "${guest_directory}/*.cpp")
option(DOIDEIRA_BUILD_BOOT "Build the PS2 startup runner" OFF)
if(DOIDEIRA_BUILD_BOOT)
    set(runner doideira-boot)
    add_executable(${runner} boot.cpp ${guest_sources})
    target_compile_options(${runner} PRIVATE -msse4.1)
    target_link_options(${runner} PRIVATE "LINKER:--stack,67108864")
    set_target_properties(${runner} PROPERTIES UNITY_BUILD ON UNITY_BUILD_BATCH_SIZE 128)
    set_source_files_properties("${guest_directory}/register_functions.cpp" PROPERTIES SKIP_UNITY_BUILD_INCLUSION ON)
else()
    set(runner doideira-diagnostic)
    add_executable(${runner} main.cpp ${guest_sources})
endif()
target_compile_features(${runner} PRIVATE cxx_std_20)
target_include_directories(${runner} PRIVATE "${guest_directory}")
target_link_libraries(${runner} PRIVATE ps2_runtime)
install(TARGETS ${runner} RUNTIME DESTINATION . COMPONENT ${runner})
