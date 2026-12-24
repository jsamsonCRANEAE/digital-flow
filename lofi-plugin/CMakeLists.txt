cmake_minimum_required(VERSION 3.16)
project(LofiFilter VERSION 1.0.0 LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

# DISTRHO Plugin Framework (ISC). Pass -DDPF_DIR=... to use a local checkout
# (apply patches/*.patch to it first).
set(DPF_DIR "" CACHE PATH "Local DPF checkout (with submodules)")
if(NOT DPF_DIR)
  include(FetchContent)
  FetchContent_Declare(dpf GIT_REPOSITORY https://github.com/DISTRHO/DPF.git
                       GIT_TAG 4238e1c7f0351bbe488d79f0899c540543ac7583 GIT_SUBMODULES_RECURSE ON
                       # keeps parameter changes that a VST3 host flushes with an empty audio block
                       PATCH_COMMAND git apply ${CMAKE_CURRENT_SOURCE_DIR}/patches/dpf-vst3-param-flush.patch)
  FetchContent_GetProperties(dpf)
  if(NOT dpf_POPULATED)
    FetchContent_Populate(dpf)
  endif()
  set(DPF_DIR ${dpf_SOURCE_DIR})
endif()
add_subdirectory(${DPF_DIR} dpf EXCLUDE_FROM_ALL)

dpf_add_plugin(LofiFilter
  TARGETS vst3 vst2 clap
  FILES_DSP src/LofiPlugin.cpp
  FILES_UI src/LofiUI.cpp src/Assets.cpp)

set(LOFI_ASSET_PACK "${CMAKE_CURRENT_SOURCE_DIR}/assets/lofi.pak" CACHE FILEPATH "Artwork made by art/pack.py")
target_include_directories(LofiFilter PUBLIC src ${DPF_DIR}/dgl/src/nanovg)
target_compile_options(LofiFilter PUBLIC -fno-math-errno)
set_source_files_properties(src/Assets.cpp PROPERTIES
  COMPILE_DEFINITIONS "LOFI_ASSET_PACK=\"${LOFI_ASSET_PACK}\""
  OBJECT_DEPENDS "${LOFI_ASSET_PACK}")
