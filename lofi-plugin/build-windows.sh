#!/bin/bash
# Cross-compiles the Windows plugins on Linux and zips them into dist/ (VST3 in one zip, CLAP and VST2 in another).
# Needs: cmake, git, zip, mingw-w64 (Debian/Ubuntu: apt install g++-mingw-w64-x86-64-posix)
# Optional: DPF_DIR=/path/to/patched/DPF to build offline.
set -e
cd "$(dirname "$0")"
mkdir -p build-win
cat > build-win/mingw.cmake <<'T'
set(CMAKE_SYSTEM_NAME Windows)
set(CMAKE_SYSTEM_PROCESSOR x86_64)
set(CMAKE_C_COMPILER x86_64-w64-mingw32-gcc-posix)
set(CMAKE_CXX_COMPILER x86_64-w64-mingw32-g++-posix)
set(CMAKE_RC_COMPILER x86_64-w64-mingw32-windres)
set(CMAKE_FIND_ROOT_PATH /usr/x86_64-w64-mingw32)
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
T
cmake -S . -B build-win -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$PWD/build-win/mingw.cmake" \
  "-DCMAKE_SHARED_LINKER_FLAGS=-static -s" "-DCMAKE_MODULE_LINKER_FLAGS=-static -s" ${DPF_DIR:+-DDPF_DIR="$DPF_DIR"}
cmake --build build-win -j"$(nproc)"
rm -rf build-win/pkg && mkdir -p build-win/pkg/LofiFilter build-win/pkg/LofiFilter-CLAP-VST2/{CLAP,VST2} dist
cp -r build-win/bin/LofiFilter.vst3 build-win/pkg/LofiFilter/
cp build-win/bin/LofiFilter.clap build-win/pkg/LofiFilter-CLAP-VST2/CLAP/
cp build-win/bin/LofiFilter-vst2.dll build-win/pkg/LofiFilter-CLAP-VST2/VST2/LofiFilter.dll
for d in LofiFilter LofiFilter-CLAP-VST2; do cp INSTALL.txt BETA.txt LICENSES.txt build-win/pkg/$d/; done
rm -f dist/*.zip
# Every format carries its own copy of the artwork, so the VST3 ships by itself.
(cd build-win/pkg && zip -qr9 ../../dist/LofiFilter-Windows-VST3.zip LofiFilter && zip -qr9 ../../dist/LofiFilter-Windows-CLAP-VST2.zip LofiFilter-CLAP-VST2)
ls -la dist
