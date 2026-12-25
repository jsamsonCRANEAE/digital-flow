#!/bin/sh
# Builds the finished Windows setup program on Linux: sh release.sh   (or on Windows in Git Bash, with NSIS and the gnu Rust target)
# Needs: rustup target add x86_64-pc-windows-gnu; apt install mingw-w64 nsis; pip install markdown
set -e; cd "$(dirname "$0")"; T=${CARGO_TARGET_DIR:-shell/target}; V=$(sed -n 's/^version = "\(.*\)"/\1/p' shell/Cargo.toml | head -1); PY=${PYTHON:-python3}
$PY build_dist.py; $PY build_plans.py
(cd shell && CARGO_TARGET_DIR=$T cargo build --release --target x86_64-pc-windows-gnu)
R=$(cd "$T/x86_64-pc-windows-gnu/release" && pwd); mkdir -p release; rm -f release/*.exe; OUT="$PWD/release/Kobo-Workshop-Setup-$V.exe"
(cd installer && makensis -V2 -DVERSION="$V" -DEXE="$R/KoboWorkshop.exe" -DLOADER="$R/WebView2Loader.dll" -DPLANS="$PWD/../plans" -DOUT="$OUT" setup.nsi)
ls -l release; (cd release && sha256sum *.exe | tee SHA256.txt)
