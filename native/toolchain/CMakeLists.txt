cmake_minimum_required(VERSION 3.22)
project(qfli_python_toolchain LANGUAGES CXX)

# This graph must never compile, copy, strip, or replace the application runtime.
set(QFLI_PY_RUNTIME_LIBRARY "" CACHE FILEPATH "Exact application/runtime shared library")
set(QFLI_PY_BRIDGE_INCLUDE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../src" CACHE PATH
    "Directory containing the matching qfli_py_bridge.h")
option(QFLI_TOOLCHAIN_BUILD_TESTS "Build hosted-only JSON/SHA primitive regressions" OFF)
if(NOT IS_ABSOLUTE "${QFLI_PY_RUNTIME_LIBRARY}" OR
   NOT EXISTS "${QFLI_PY_RUNTIME_LIBRARY}" OR IS_DIRECTORY "${QFLI_PY_RUNTIME_LIBRARY}")
    message(FATAL_ERROR "QFLI_PY_RUNTIME_LIBRARY must name the exact existing absolute runtime file")
endif()
if(NOT EXISTS "${QFLI_PY_BRIDGE_INCLUDE_DIR}/qfli_py_bridge.h")
    message(FATAL_ERROR "The matching qfli_py_bridge.h is required")
endif()
if(ANDROID)
    set(ndk_root "${CMAKE_ANDROID_NDK}")
    if(NOT ndk_root)
        set(ndk_root "${ANDROID_NDK}")
    endif()
    if(NOT EXISTS "${ndk_root}/source.properties")
        message(FATAL_ERROR "The selected Android NDK must contain source.properties")
    endif()
    file(STRINGS "${ndk_root}/source.properties" ndk_revision_line
        REGEX "^Pkg\\.Revision[ \t]*=")
    string(REGEX REPLACE "^Pkg\\.Revision[ \t]*=[ \t]*" "" ndk_revision "${ndk_revision_line}")
    string(STRIP "${ndk_revision}" ndk_revision)
    if(NOT ndk_revision STREQUAL "27.0.12077973")
        message(FATAL_ERROR "Toolchain wrappers require Android NDK 27.0.12077973")
    endif()
    set(android_api "${ANDROID_PLATFORM_LEVEL}")
    if(NOT android_api AND ANDROID_PLATFORM MATCHES "^android-([0-9]+)$")
        set(android_api "${CMAKE_MATCH_1}")
    endif()
    if(NOT android_api MATCHES "^[0-9]+$" OR android_api LESS 29)
        message(FATAL_ERROR "Toolchain wrappers require verified Android API 29 or newer")
    endif()
    if(NOT ANDROID_STL STREQUAL "c++_static" AND
       NOT CMAKE_ANDROID_STL_TYPE STREQUAL "c++_static")
        message(FATAL_ERROR "Configure with -DANDROID_STL=c++_static")
    endif()
    if(NOT ANDROID_ABI MATCHES "^(arm64-v8a|x86_64)$")
        message(FATAL_ERROR "Only arm64-v8a and x86_64 are packaged")
    endif()
    set(QFLI_TOOLCHAIN_ABI "${ANDROID_ABI}")
elseif(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    if(CMAKE_SYSTEM_PROCESSOR MATCHES "^(x86_64|amd64|AMD64)$")
        set(QFLI_TOOLCHAIN_ABI "x86_64")
    elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "^(aarch64|arm64)$")
        set(QFLI_TOOLCHAIN_ABI "arm64-v8a")
    else()
        message(FATAL_ERROR "Hosted protocol tests require an x86_64 or arm64 Linux runtime")
    endif()
else()
    message(FATAL_ERROR "These POSIX PIE adapters support Android and hosted Linux only")
endif()

add_library(qfli_py_imported SHARED IMPORTED GLOBAL)
set_target_properties(qfli_py_imported PROPERTIES
    IMPORTED_LOCATION "${QFLI_PY_RUNTIME_LIBRARY}")
add_library(qfli_toolchain_support STATIC
    strict_json.cpp sha256.cpp toolchain_common.cpp)
target_include_directories(qfli_toolchain_support PUBLIC
    "${CMAKE_CURRENT_SOURCE_DIR}" "${QFLI_PY_BRIDGE_INCLUDE_DIR}")
target_compile_features(qfli_toolchain_support PUBLIC cxx_std_17)
target_compile_definitions(qfli_toolchain_support PUBLIC
    QFLI_TOOLCHAIN_ABI="${QFLI_TOOLCHAIN_ABI}" _FILE_OFFSET_BITS=64)
target_compile_options(qfli_toolchain_support PRIVATE
    -Wall -Wextra -Wpedantic -fPIE)
set_target_properties(qfli_toolchain_support PROPERTIES POSITION_INDEPENDENT_CODE ON)

foreach(target qfli_toolchain qfli_python)
    if(target STREQUAL "qfli_toolchain")
        add_executable(${target} driver.cpp)
    else()
        add_executable(${target} python.cpp)
    endif()
    target_link_libraries(${target} PRIVATE qfli_toolchain_support qfli_py_imported)
    target_compile_options(${target} PRIVATE -Wall -Wextra -Wpedantic -fPIE)
    target_link_options(${target} PRIVATE -pie
        "-Wl,-z,max-page-size=16384" "-Wl,-z,common-page-size=16384"
        "-Wl,-z,relro" "-Wl,-z,now")
    # The .so names are Android native-package names, not shared-library targets.
    set_target_properties(${target} PROPERTIES PREFIX "lib" SUFFIX ".so"
        POSITION_INDEPENDENT_CODE ON RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}")
    foreach(config DEBUG RELEASE RELWITHDEBINFO MINSIZEREL)
        set_target_properties(${target} PROPERTIES
            RUNTIME_OUTPUT_DIRECTORY_${config} "${CMAKE_CURRENT_BINARY_DIR}")
    endforeach()
    if(NOT ANDROID)
        get_filename_component(runtime_dir "${QFLI_PY_RUNTIME_LIBRARY}" DIRECTORY)
        set_target_properties(${target} PROPERTIES BUILD_RPATH "\$ORIGIN;${runtime_dir}"
            INSTALL_RPATH "\$ORIGIN")
    endif()
endforeach()

if(QFLI_TOOLCHAIN_BUILD_TESTS)
    add_executable(qfli_toolchain_primitives_test tests/primitives_test.cpp)
    target_link_libraries(qfli_toolchain_primitives_test PRIVATE qfli_toolchain_support)
    target_compile_options(qfli_toolchain_primitives_test PRIVATE -Wall -Wextra -Wpedantic)
endif()
