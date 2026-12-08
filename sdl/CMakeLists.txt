# The PC-1211 front end: the C version (c/: numbers, language, machine), the
# keyboard and display drawn with SDL3 and Dear ImGui. Native, or the browser through Emscripten (the `web` preset).
cmake_minimum_required(VERSION 3.28)
project(pc1211 LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_CXX_SCAN_FOR_MODULES OFF)

set(ROOT ${CMAKE_CURRENT_SOURCE_DIR}/..)

include(FetchContent)
set(SDL_SHARED OFF CACHE BOOL "" FORCE)
set(SDL_STATIC ON CACHE BOOL "" FORCE)
set(SDL_TEST_LIBRARY OFF CACHE BOOL "" FORCE)
FetchContent_Declare(SDL3
  GIT_REPOSITORY https://github.com/libsdl-org/SDL.git
  GIT_TAG release-3.4.18
)
FetchContent_Declare(imgui
  GIT_REPOSITORY https://github.com/ocornut/imgui.git
  GIT_TAG v1.93.0-docking
)
FetchContent_MakeAvailable(SDL3 imgui)

add_library(pc_imgui STATIC
  ${imgui_SOURCE_DIR}/imgui.cpp
  ${imgui_SOURCE_DIR}/imgui_draw.cpp
  ${imgui_SOURCE_DIR}/imgui_tables.cpp
  ${imgui_SOURCE_DIR}/imgui_widgets.cpp
  ${imgui_SOURCE_DIR}/backends/imgui_impl_sdlrenderer3.cpp
)
target_include_directories(pc_imgui SYSTEM PUBLIC ${imgui_SOURCE_DIR} ${imgui_SOURCE_DIR}/backends)
target_link_libraries(pc_imgui PUBLIC SDL3::SDL3-static)

# The fonts, embedded: Roboto Medium from Dear ImGui's misc/fonts (the
# panel's small print), Liberation Sans Bold (fonts/, SIL OFL: the keys).
file(READ "${imgui_SOURCE_DIR}/misc/fonts/Roboto-Medium.ttf" font_hex HEX)
string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1," font_bytes "${font_hex}")
file(READ "${CMAKE_CURRENT_SOURCE_DIR}/fonts/LiberationSans-Bold.ttf" bold_hex HEX)
string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1," bold_bytes "${bold_hex}")
configure_file(font.cpp.in ${CMAKE_CURRENT_BINARY_DIR}/font.cpp @ONLY)
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS fonts/LiberationSans-Bold.ttf)

# The PC-1211 in C, as a microcontroller would take it: C99, freestanding.
set(PC1211_C ${ROOT}/c)
add_library(pc1211_c STATIC ${PC1211_C}/number.c ${PC1211_C}/basic.c ${PC1211_C}/machine.c)
set_target_properties(pc1211_c PROPERTIES C_STANDARD 99 C_STANDARD_REQUIRED ON C_EXTENSIONS OFF)
target_include_directories(pc1211_c PUBLIC ${PC1211_C})
target_compile_options(pc1211_c PRIVATE -Wall -Wextra -Wpedantic)

add_executable(pc1211 main.cpp ${CMAKE_CURRENT_BINARY_DIR}/font.cpp)
target_include_directories(pc1211 PRIVATE ${CMAKE_CURRENT_BINARY_DIR})
target_link_libraries(pc1211 PRIVATE pc_imgui pc1211_c)
target_compile_options(pc1211 PRIVATE $<$<COMPILE_LANGUAGE:CXX>:-Wall -Wextra -Wpedantic>)

if(EMSCRIPTEN)
  set_target_properties(pc1211 PROPERTIES SUFFIX ".html")
  target_link_options(pc1211 PRIVATE -sALLOW_MEMORY_GROWTH
    "SHELL:--shell-file ${CMAKE_CURRENT_SOURCE_DIR}/web/shell.html")
  set_property(TARGET pc1211 APPEND PROPERTY LINK_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/web/shell.html)
endif()
