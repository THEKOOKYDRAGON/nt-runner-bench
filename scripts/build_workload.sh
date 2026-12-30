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
  node-website:install|node-ethereum:install)
    pnpm install --frozen-lockfile --store-dir "$BENCH_CACHE_DIR/pnpm-store" ;;
  node-website:build) pnpm run build ;;
  node-website:test) pnpm run test ;;
  node-ethereum:build) NODE_OPTIONS=--max-old-space-size=8192 USE_MOCK_DATA=true NEXT_PUBLIC_BUILD_LOCALES=en pnpm run build ;;
  node-ethereum:test) USE_MOCK_DATA=true pnpm run test:unit ;;
  rust-ruff:install|rust-nushell:install) cargo fetch --locked ;;
  rust-ruff:build) cargo build --release --locked -p ruff ;;
  rust-ruff:test) cargo test --release --locked -p ruff ;;
  rust-nushell:build) cargo build --release --locked --bin nu ;;
  rust-nushell:test) cargo test --release --locked -p nu-cli ;;
  cpp-opencv:install|cpp-duckdb:install)
    sudo apt-get update -qq
    sudo apt-get install -y -qq build-essential gcc-13 g++-13 cmake ninja-build ccache
    ;;
  cpp-opencv:build)
    cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
      -DBUILD_LIST=core,imgproc,imgcodecs,ts -DBUILD_TESTS=ON -DBUILD_PERF_TESTS=OFF \
      -DBUILD_EXAMPLES=OFF -DBUILD_opencv_apps=OFF -DWITH_IPP=OFF \
      -DWITH_FFMPEG=OFF -DWITH_OPENCL=OFF -DCMAKE_CXX_COMPILER=g++-13 \
      -DCMAKE_C_COMPILER=gcc-13 -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
    cmake --build build --parallel "$(nproc)"
    ;;
  cpp-opencv:test) ./build/bin/opencv_test_core --gtest_filter='*Mat*' ;;
  cpp-duckdb:build)
    cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_UNITTESTS=OFF \
      -DCMAKE_CXX_COMPILER=g++-13 -DCMAKE_C_COMPILER=gcc-13 \
      -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
    cmake --build build --parallel "$(nproc)"
    ;;
  cpp-duckdb:test) test "$(./build/duckdb -csv -noheader -c 'SELECT 42')" = 42 ;;
  java-spring:install) ./gradlew --no-daemon :core:spring-boot:dependencies --configuration testRuntimeClasspath ;;
  java-spring:build) ./gradlew --no-daemon :core:spring-boot:classes :core:spring-boot:testClasses ;;
  java-spring:test) ./gradlew --no-daemon :core:spring-boot:test ;;
  java-conductor:install) ./gradlew --no-daemon :conductor-core:dependencies --configuration testRuntimeClasspath ;;
  java-conductor:build) ./gradlew --no-daemon :conductor-core:classes :conductor-core:testClasses ;;
  java-conductor:test) ./gradlew --no-daemon :conductor-core:test ;;
  go-prometheus:install) go mod download ;;
  go-prometheus:build) go build -o "$RUNNER_TEMP/benchmark-prometheus" ./cmd/prometheus ;;
  go-prometheus:test) go test -count=1 ./model/labels ;;
  go-kubernetes:install) go list -mod=vendor -deps ./cmd/kube-apiserver >/dev/null ;;
  go-kubernetes:build) go build -mod=vendor -o "$RUNNER_TEMP/benchmark-kube-apiserver" ./cmd/kube-apiserver ;;
  go-kubernetes:test) go test -mod=vendor -count=1 ./pkg/util/taints ;;
  *) echo "Unsupported target/stage: $BENCH_TARGET:$1" >&2; exit 2 ;;
esac
