# SQUADRANT - one CMake tree for the Windows dev build, the Android libmain.so and the browser build (TECH_SPEC 2).
# Desktop: scripts/build-desktop.ps1 (native CMake 4.x, Ninja, llvm-mingw clang).
# Android: android/ Gradle project points externalNativeBuild here (SDK CMake 3.22.1, NDK r29).
# Browser: scripts/build-web.ps1 (Emscripten: WebAssembly and WebGL 2, the page from web/shell.html).

cmake_minimum_required(VERSION 3.22)
project(squadrant VERSION 0.1.0 LANGUAGES C CXX)  # (android/app/build.gradle versionName is kept the same)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_C_STANDARD 11)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE Debug CACHE STRING "Build type" FORCE)
endif()

# Sanitizer build of the tests (P9): no counted operator new, dynamic link.
option(SQ_SANITIZE "AddressSanitizer + UBSan build of the tests" OFF)
if(NOT CMAKE_BUILD_TYPE STREQUAL "Release")
  add_compile_definitions(SQ_DEV=1)
endif()
set(SQ_STATIC_LINK -static)
if(SQ_SANITIZE)
  add_compile_definitions(SQ_SANITIZE=1)
  set(SQ_STATIC_LINK "")
endif()

set(SQ_ROOT ${CMAKE_CURRENT_SOURCE_DIR})
set(SQ_TP ${SQ_ROOT}/third_party)
set(SQ_GEN ${CMAKE_CURRENT_BINARY_DIR}/generated)
file(MAKE_DIRECTORY ${SQ_GEN})
foreach(dep SDL/CMakeLists.txt enet/host.c)
  if(NOT EXISTS ${SQ_TP}/${dep})
    message(FATAL_ERROR "third_party/${dep} is missing - run scripts/fetch-deps.ps1")
  endif()
endforeach()

# Owner's rule: at most 4 parallel jobs, also for the Ninja that Gradle starts.
set(SQ_MAX_JOBS 4 CACHE STRING "Parallel compile and link jobs (Ninja job pool)")
set_property(GLOBAL APPEND PROPERTY JOB_POOLS sq_jobs=${SQ_MAX_JOBS})
set(CMAKE_JOB_POOL_COMPILE sq_jobs)
set(CMAKE_JOB_POOL_LINK sq_jobs)

if(ANDROID AND CMAKE_BUILD_TYPE STREQUAL "Release")
  add_compile_options(-g)  # unstripped libraries are kept beside the release APK
endif()

# ---- SDL3: static on the desktop and in the browser, shared on Android ---------------------------------------
set(SDL_TEST_LIBRARY OFF CACHE BOOL "" FORCE)
set(SDL_TESTS OFF CACHE BOOL "" FORCE)
set(SDL_EXAMPLES OFF CACHE BOOL "" FORCE)
set(SDL_INSTALL OFF CACHE BOOL "" FORCE)
set(SDL_VULKAN OFF CACHE BOOL "" FORCE)
set(SDL_GPU OFF CACHE BOOL "" FORCE)
set(SDL_RENDER OFF CACHE BOOL "" FORCE)
set(SDL_CAMERA OFF CACHE BOOL "" FORCE)
set(SDL_DIALOG OFF CACHE BOOL "" FORCE)
set(SDL_TRAY OFF CACHE BOOL "" FORCE)
if(ANDROID)
  set(SDL_SHARED ON CACHE BOOL "" FORCE)
  set(SDL_STATIC OFF CACHE BOOL "" FORCE)
else()
  set(SDL_SHARED OFF CACHE BOOL "" FORCE)
  set(SDL_STATIC ON CACHE BOOL "" FORCE)
endif()
add_subdirectory(${SQ_TP}/SDL ${CMAKE_CURRENT_BINARY_DIR}/SDL)

# ---- Build stamp ---------------------------------------------------------------------------------------------
set(SQ_BUILD_NUMBER 0 CACHE STRING "The GitHub release's build number (docs/RELEASE_PIPELINE.md); 0 for a local build")
add_custom_target(sq_stamp
  COMMAND ${CMAKE_COMMAND} -DOUT=${SQ_GEN}/build_stamp.h -DVERSION=${PROJECT_VERSION} -DROOT=${SQ_ROOT}
          -DBUILD_NUMBER=${SQ_BUILD_NUMBER}
          -P ${SQ_ROOT}/cmake/BuildStamp.cmake
  BYPRODUCTS ${SQ_GEN}/build_stamp.h
  COMMENT "build stamp")

# ---- Shaders: validated as GLSL ES 3.00 with their prelude, embedded as raw strings (TECH_SPEC 5.1) -----------
file(GLOB SQ_SHADER_FILES CONFIGURE_DEPENDS ${SQ_ROOT}/shaders/*.vert ${SQ_ROOT}/shaders/*.frag)
file(GLOB SQ_SHADER_PRELUDES CONFIGURE_DEPENDS ${SQ_ROOT}/shaders/*.glsl)
find_program(SQ_GLSLANG glslangValidator HINTS $ENV{VULKAN_SDK}/Bin C:/VulkanSDK/1.4.363.0/Bin)
set(SQ_SHADER_STAMPS)
if(SQ_GLSLANG)
  foreach(src ${SQ_SHADER_FILES})
    get_filename_component(name ${src} NAME)
    set(stamp ${SQ_GEN}/glsl/${name}.ok)
    add_custom_command(OUTPUT ${stamp}
      COMMAND ${CMAKE_COMMAND} -DIN=${src} -DSHADERS=${SQ_ROOT}/shaders -DOUT=${SQ_GEN}/glsl/${name}
              -DGLSLANG=${SQ_GLSLANG} -DSTAMP=${stamp} -P ${SQ_ROOT}/cmake/ValidateShader.cmake
      DEPENDS ${src} ${SQ_SHADER_PRELUDES} ${SQ_ROOT}/cmake/ValidateShader.cmake
      COMMENT "glslangValidator ${name}"
      VERBATIM)
    list(APPEND SQ_SHADER_STAMPS ${stamp})
  endforeach()
else()
  message(WARNING "glslangValidator not found: shaders are not validated at build time")
endif()
add_custom_command(OUTPUT ${SQ_GEN}/shader_sources.inc
  COMMAND ${CMAKE_COMMAND} -DSHADERS=${SQ_ROOT}/shaders -DOUT=${SQ_GEN}/shader_sources.inc -P ${SQ_ROOT}/cmake/EmbedShaders.cmake
  DEPENDS ${SQ_SHADER_FILES} ${SQ_SHADER_PRELUDES} ${SQ_ROOT}/cmake/EmbedShaders.cmake ${SQ_SHADER_STAMPS}
  COMMENT "embed shaders"
  VERBATIM)
add_custom_target(sq_shaders DEPENDS ${SQ_GEN}/shader_sources.inc)

# ---- The content pack (TECH_SPEC 9.2): tools/content.py checks design/ and assets/ and writes squadrant.sqpack beside the
# program (the desktop finds it there; the browser build preloads it; Android takes build/content/'s copy as an asset,
# written by scripts/build-android.ps1 before Gradle runs).
find_package(Python3 COMPONENTS Interpreter)
set(SQ_PACK ${CMAKE_CURRENT_BINARY_DIR}/squadrant.sqpack)
file(GLOB SQ_CONTENT_INPUTS CONFIGURE_DEPENDS ${SQ_ROOT}/design/*.json ${SQ_ROOT}/design/*.txt ${SQ_ROOT}/assets/mesh/*.sqm
     ${SQ_ROOT}/assets/anim/*.sqa ${SQ_ROOT}/assets/tex/*.png ${SQ_ROOT}/assets/arena/* ${SQ_ROOT}/assets/fx/*)
if(Python3_FOUND)
  add_custom_command(OUTPUT ${SQ_PACK}
    COMMAND ${Python3_EXECUTABLE} -I -B ${SQ_ROOT}/tools/content.py --out ${SQ_PACK}
    DEPENDS ${SQ_CONTENT_INPUTS} ${SQ_ROOT}/tools/content.py ${SQ_ROOT}/tools/art/sq_check.py
    COMMENT "content pack"
    VERBATIM)
  add_custom_target(sq_content ALL DEPENDS ${SQ_PACK})
else()
  message(WARNING "no Python: the content pack is not built here (tools/content.py)")
  add_custom_target(sq_content)
endif()

set(SQ_WARN -Wall -Wextra -Wno-missing-field-initializers -Werror)
set(SQ_LANG_FLAGS $<$<COMPILE_LANGUAGE:CXX>:-fno-exceptions -fno-rtti> -fno-math-errno)

# ---- Libraries -----------------------------------------------------------------------------------------------
file(GLOB SQ_CORE_SRC CONFIGURE_DEPENDS ${SQ_ROOT}/src/core/*.cpp ${SQ_ROOT}/src/content/*.cpp)
add_library(sq_core STATIC ${SQ_CORE_SRC})
target_include_directories(sq_core PUBLIC ${SQ_ROOT}/src ${SQ_GEN})
target_compile_options(sq_core PUBLIC ${SQ_LANG_FLAGS} PRIVATE ${SQ_WARN})
add_dependencies(sq_core sq_stamp)
if(ANDROID)
  target_link_libraries(sq_core PUBLIC log)
endif()

# ENet 1.3.18 (RAVEFORM's pin, cloned by scripts/fetch-deps.ps1). Its protocol sources are compiled with a forced include
# that sends their socket and clock calls to the datagram layer (src/net/wire.cpp: the condition simulator, the loopback
# network, the simulated clock, the browser's WebRTC); its platform file keeps the real ones.
set(SQ_ENET ${SQ_TP}/enet)
set(SQ_ENET_CORE ${SQ_ENET}/callbacks.c ${SQ_ENET}/compress.c ${SQ_ENET}/host.c ${SQ_ENET}/list.c ${SQ_ENET}/packet.c
                 ${SQ_ENET}/peer.c ${SQ_ENET}/protocol.c)
if(WIN32)
  set(SQ_ENET_PLATFORM ${SQ_ENET}/win32.c)
else()
  set(SQ_ENET_PLATFORM ${SQ_ENET}/unix.c)
endif()
add_library(sq_enet STATIC ${SQ_ENET_CORE} ${SQ_ENET_PLATFORM})
target_include_directories(sq_enet SYSTEM PUBLIC ${SQ_ENET}/include)
set_source_files_properties(${SQ_ENET_CORE} PROPERTIES COMPILE_OPTIONS "-include;${SQ_ROOT}/src/net/enet_remap.h")
target_compile_options(sq_enet PRIVATE -w $<$<CONFIG:Debug>:-O2>)
if(SQ_SANITIZE)
  target_compile_options(sq_enet PRIVATE -fno-sanitize=undefined)
endif()
if(WIN32)
  target_link_libraries(sq_enet PUBLIC ws2_32 winmm)
else()
  target_compile_definitions(sq_enet PRIVATE HAS_FCNTL=1 HAS_POLL=1 HAS_GETADDRINFO=1 HAS_GETNAMEINFO=1 HAS_GETHOSTBYNAME_R=1
                             HAS_GETHOSTBYADDR_R=1 HAS_INET_PTON=1 HAS_INET_NTOP=1 HAS_MSGHDR_FLAGS=1 HAS_SOCKLEN_T=1)
endif()
set_target_properties(sq_enet PROPERTIES POSITION_INDEPENDENT_CODE ON)

# The co-op network's layers (TECH_SPEC 8): the datagram wire, ENet links, clock sync, discovery. No SDL, GL or audio.
file(GLOB SQ_NET_SRC CONFIGURE_DEPENDS ${SQ_ROOT}/src/net/*.cpp)
add_library(sq_net STATIC ${SQ_NET_SRC})
target_link_libraries(sq_net PUBLIC sq_core sq_enet)
target_compile_options(sq_net PRIVATE ${SQ_WARN})
if(WIN32)
  target_link_libraries(sq_net PUBLIC iphlpapi)  # GetAdaptersAddresses (the lobby's room code and broadcasts)
endif()

file(GLOB SQ_SIM_SRC CONFIGURE_DEPENDS ${SQ_ROOT}/src/sim/*.cpp)
if(SQ_SIM_SRC)
  add_library(sq_sim STATIC ${SQ_SIM_SRC})
  target_link_libraries(sq_sim PUBLIC sq_core)
  # Determinism (TECH_SPEC 3.1): integers only; optimised even in Debug so the bots' soaks are fast.
  target_compile_options(sq_sim PRIVATE ${SQ_WARN} -ffp-contract=off $<$<CONFIG:Debug>:-O2>)
else()
  add_library(sq_sim INTERFACE)
  target_link_libraries(sq_sim INTERFACE sq_core)
endif()

file(GLOB SQ_AUDIO_SRC CONFIGURE_DEPENDS ${SQ_ROOT}/src/audio/*.cpp)
if(SQ_AUDIO_SRC)
  add_library(sq_audio STATIC ${SQ_AUDIO_SRC})
  target_link_libraries(sq_audio PUBLIC sq_core)
  target_compile_options(sq_audio PRIVATE ${SQ_WARN} $<$<CONFIG:Debug>:-O2>)
else()
  add_library(sq_audio INTERFACE)
  target_link_libraries(sq_audio INTERFACE sq_core)
endif()

file(GLOB SQ_APP_SRC CONFIGURE_DEPENDS ${SQ_ROOT}/src/gfx/*.cpp ${SQ_ROOT}/src/game/*.cpp ${SQ_ROOT}/src/platform/*.cpp)

if(ANDROID)
  add_library(main SHARED ${SQ_APP_SRC})
  target_link_libraries(main PRIVATE sq_sim sq_audio sq_net sq_core SDL3::SDL3-shared GLESv3 EGL android log)
  target_compile_options(main PRIVATE ${SQ_WARN})
  target_link_options(main PRIVATE -Wl,--no-undefined -Wl,-z,max-page-size=16384)
  add_dependencies(main sq_shaders)
elseif(EMSCRIPTEN)
  # One thread (a page served over plain HTTP has no SharedArrayBuffer), WebGL 2 for OpenGL ES 3.0, the canvas and the
  # loading line from web/shell.html, the content pack preloaded (index.data), co-op's WebRTC wire (web/net.js).
  add_executable(squadrant ${SQ_APP_SRC})
  set_target_properties(squadrant PROPERTIES OUTPUT_NAME index SUFFIX ".html")
  target_link_libraries(squadrant PRIVATE sq_sim sq_audio sq_net sq_core SDL3::SDL3-static)
  target_compile_options(squadrant PRIVATE ${SQ_WARN})
  target_link_options(squadrant PRIVATE -sMIN_WEBGL_VERSION=2 -sMAX_WEBGL_VERSION=2 -sGL_ENABLE_GET_PROC_ADDRESS=1
    -sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=64MB -sSTACK_SIZE=2MB -sENVIRONMENT=web
    "SHELL:--shell-file ${SQ_ROOT}/web/shell.html" "SHELL:--pre-js ${SQ_ROOT}/web/net.js"
    "SHELL:--preload-file ${SQ_PACK}@/squadrant.sqpack" $<$<CONFIG:Release>:-O3>)
  set_property(TARGET squadrant APPEND PROPERTY LINK_DEPENDS ${SQ_ROOT}/web/shell.html ${SQ_ROOT}/web/net.js ${SQ_PACK})
  add_dependencies(squadrant sq_shaders sq_content)
else()
  add_executable(squadrant ${SQ_APP_SRC})
  target_include_directories(squadrant SYSTEM PRIVATE ${SQ_TP}/khronos)
  target_link_libraries(squadrant PRIVATE sq_sim sq_audio sq_net sq_core SDL3::SDL3-static)
  target_compile_options(squadrant PRIVATE ${SQ_WARN})
  target_link_options(squadrant PRIVATE ${SQ_STATIC_LINK})
  add_dependencies(squadrant sq_shaders sq_content)

  # The tests: the pure parts (core, content, net), no window, no GL.
  add_executable(squadrant_tests ${SQ_ROOT}/src/tools/tests.cpp ${SQ_ROOT}/src/tools/net_tests.cpp ${SQ_ROOT}/src/game/anim.cpp)
  target_link_libraries(squadrant_tests PRIVATE sq_sim sq_audio sq_net sq_core)
  target_compile_options(squadrant_tests PRIVATE ${SQ_WARN})
  target_link_options(squadrant_tests PRIVATE ${SQ_STATIC_LINK})
  add_dependencies(squadrant_tests sq_content)

  # The headless simulation (TECH_SPEC 2, 10.3): bake, determinism, soak, stress; no window, no GL, no audio device.
  add_executable(squadrant_headless ${SQ_ROOT}/src/tools/headless.cpp ${SQ_ROOT}/src/game/content_load.cpp ${SQ_ROOT}/src/game/coop.cpp)
  target_link_libraries(squadrant_headless PRIVATE sq_sim sq_net sq_core sq_audio)  # (the band: --render-music)
  target_compile_options(squadrant_headless PRIVATE ${SQ_WARN})
  target_link_options(squadrant_headless PRIVATE ${SQ_STATIC_LINK})
  add_dependencies(squadrant_headless sq_content)
endif()
