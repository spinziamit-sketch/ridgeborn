#!/bin/sh
# core -> WebAssembly -> web/core.wasm.js (embedded, so the page needs no extra request)
set -e; cd "$(dirname "$0")"
clang++ --target=wasm32 -O3 -ffast-math -std=c++20 -nostdlib -fvisibility=hidden -fno-exceptions -Wall -Wl,--no-entry -Wl,--export-dynamic -Wl,--allow-undefined -Wl,-z,stack-size=65536 -o core/ride.wasm core/ride.cpp
printf 'export default "%s";\n' "$(base64 -w0 core/ride.wasm)" > web/core.wasm.js
