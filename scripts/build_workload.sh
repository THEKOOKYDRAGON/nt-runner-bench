#!/usr/bin/env bash
set -euo pipefail

# Executed from the pinned upstream checkout. Only build outputs/caches are written.
case "${BENCH_TARGET:?}:${1:?stage required}" in
  node:install) npm ci --no-audit --no-fund ;;
  node:build) npm run build ;;
  node:test) npm run test:fixtures -- --run ;;
  rust:install) cargo fetch --locked ;;
  rust:build) cargo build --release --locked ;;
  rust:test) cargo test --release --locked ;;
  cpp:install)
    sudo apt-get update -qq
    sudo apt-get install -y -qq build-essential gcc-13 g++-13 cmake ninja-build ccache
    ;;
  cpp:build)
    cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DFMT_TEST=ON \
      -DFMT_DOC=OFF -DCMAKE_CXX_COMPILER=g++-13 -DCMAKE_C_COMPILER=gcc-13 \
      -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
    cmake --build build --parallel "$(nproc)"
    ;;
  cpp:test) ctest --test-dir build --no-tests=error --output-on-failure --parallel "$(nproc)" ;;
  java:install) ./gradlew --no-daemon dependencies --configuration testRuntimeClasspath ;;
  java:build) ./gradlew --no-daemon classes testClasses ;;
  java:test) ./gradlew --no-daemon test ;;
  go:install) go mod download ;;
  go:build) go build -o "$RUNNER_TEMP/benchmark-caddy" ./cmd/caddy ;;
  go:test) go test -count=1 ./modules/caddyhttp/... ;;
  *) echo "Unsupported target/stage: $BENCH_TARGET:$1" >&2; exit 2 ;;
esac
