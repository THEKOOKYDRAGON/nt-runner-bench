# Standard build performance

By default, this manually triggered workflow checks out five public upstream repositories at fixed commits and compares the same workload on the supplied Linux x86-64 runner labels. It does not alter upstream source files. These pins were selected for this implementation; the four pins other than ripgrep were not verified against the separate Miro card.

| Workload | Repository | Commit | Toolchain |
| --- | --- | --- | --- |
| Node / Next.js | github/docs | `4810584fb4e8cbac9a162cda0bdcad0b35de0dea` | Node 26.0.0 |
| Rust | BurntSushi/ripgrep | `af60c2de9d85e7f3d81c78601669468cf02dabab` | Rust 1.85.1 |
| C++ | fmtlib/fmt | `9c5558403cd34cd812b3add6416bd9faec6f6fb6` | GCC 13, CMake, Ninja and ccache from the runner's configured apt repositories |
| Java | spring-projects/spring-petclinic | `3be767b4d6ebde5e331302c546d31a3e6884737c` | Temurin JDK 17.0.15+6; upstream Gradle wrapper |
| Go | caddyserver/caddy | `63fe2f3ccfdd6c49650e3b7feb8528291bdd6023` | Go 1.26.0 |

The exact commands are in [`scripts/build_workload.sh`](../scripts/build_workload.sh). The Java dependency command resolves `testRuntimeClasspath`, but Gradle may download additional dependencies during compilation or testing. The C++ install step includes `apt update` and tool installation; its build step includes CMake configuration and test binary compilation. GCC is constrained to major version 13, but exact compiler, CMake, Ninja and ccache versions depend on the image's apt repositories and are recorded in the artifact. The Go and Rust test stages can compile additional test code. These are useful stage boundaries, not perfectly independent measurements of network, compilation and execution.

## Run

1. Push this directory to the intended GitHub repository and make sure each provider's runner is available to it. Verify the labels and sizes in each provider's configuration; labels are inputs and no provider names are hardcoded.
2. Run **Actions → Standard build performance → Run workflow**. Set `runner_labels` to a JSON array of up to 10 labels such as `["monkci-ubuntu-24.04-4", "ACTUAL_AVREA_LABEL", "ACTUAL_DEPOT_LABEL"]`, replacing placeholders with actual labels. Choose 1–10 repetitions; start with 1 to smoke-test. Each cold or warm matrix must contain at most 256 jobs: `labels × selected targets × repetitions`. With the default five targets, seven labels and up to seven repetitions fit.
3. Read **Compare stage timings** in the workflow summary and download the `build-metadata-*` artifacts for raw stage timings and environment metadata. Inspect failures in individual jobs.

With the default five targets, each repetition creates five cold jobs and five warm jobs **per label**: 30 jobs for three labels at one repetition; 70 for seven labels. Each stage has `max-parallel: 20`. Unavailable runner labels can remain queued, and workflow runs incur provider, GitHub and network charges. Cancel the workflow if it is not progressing as expected.

## What is measured

Each cold job creates an initially empty, job-specific cache directory, installs dependencies, builds and tests, and saves the cache via `actions/cache`. A separate warm job for the same target, label and repetition restores the exact key, then repeats the same install, build and test commands. A missing cache makes the warm job fail instead of appearing as a successful warm sample. Cache keys include the workflow run, run attempt, target, runner label hash and repetition. Each provider must support the Actions cache API for warm runs.

- Node caches npm downloads, not `node_modules` or Next.js build output. `npm ci` still performs installation on warm runs.
- Rust caches Cargo registry and git sources, not `target` build outputs.
- C++ caches ccache compiler results; apt-installed packages are not cached.
- Java caches Gradle user-home dependencies and wrapper distributions, not the project `build` directory.
- Go caches downloaded modules and Go build outputs.

These are different cache types across languages; compare the **same target across providers**, not Rust's warm build against Go's. Cold here means the specified benchmark cache directories start empty; runner image contents, OS page cache, toolchain download caches and network intermediaries may still be warm. Warm runs occur in separate jobs, but the provider determines whether those jobs use different VMs. GitHub Actions cache restore/save step duration includes compression and transfer; it is not pure storage throughput.

The summary reports medians and sample counts for each successful stage. It shows job failures separately and keeps partial stage results for diagnosis. Use end-to-end job and queued/start timestamps in GitHub Actions or the existing allocation workflow; stage medians do not add up to end-to-end time. `max-parallel` is shared across the matrix, so execution time and load need consideration when comparing providers. Repeat across time and record matched machine sizes, architecture, CPU, memory, filesystem, region, installed package versions, cache hit status, actual commands, failures and cost.

The workflows have not been smoke-tested on all three providers. In particular, the selected Node fixtures/Next.js build, exact toolchain releases, external dependencies, cache integration and C++ package versions need verification in CI. Passing a smoke test does not guarantee identical hardware, network or cache state across providers.


## Additional workload targets

The `targets` workflow input accepts a JSON array of target IDs. Leave it blank to retain the original five workloads. Select one or more from the following list to add or isolate workloads; the same selected targets run on every supplied runner label.

| Target ID | Upstream and pinned commit | Workload scope |
| --- | --- | --- |
| `node-website` | [nodejs/nodejs.org](https://github.com/nodejs/nodejs.org/tree/5a995877ff897ef4c69e76f483dd6836f86b7f37) | pnpm install, website build and unit tests |
| `node-ethereum` | [ethereum/ethereum-org-website](https://github.com/ethereum/ethereum-org-website/tree/26880cd95bd4878d64705b57793fb338d5cab5fb) | pnpm install, English-locale build with mock data and 8 GiB Node heap limit, unit tests |
| `rust-ruff` | [astral-sh/ruff](https://github.com/astral-sh/ruff/tree/a9021780829f902e04e3ab0f1991c66e1f09c220) | Cargo fetch, release build and tests of `ruff` package |
| `rust-nushell` | [nushell/nushell](https://github.com/nushell/nushell/tree/34843aa109ed922699c4a9d17d7747205d728177) | Cargo fetch, release build of `nu`, tests of `nu-cli` package |
| `cpp-opencv` | [opencv/opencv](https://github.com/opencv/opencv/tree/51dbdba9f5e4e3e5611e8025b24b26debf56d045) | Core, imgproc and imgcodecs; selected core matrix tests |
| `cpp-duckdb` | [duckdb/duckdb](https://github.com/duckdb/duckdb/tree/dcb7f0c7bbab3f71f5e589a5cc7b2313efc31695) | Release build and a SQL smoke test; not the full unit suite |
| `java-spring` | [spring-projects/spring-boot](https://github.com/spring-projects/spring-boot/tree/f92bec5ab820fa1a8792bcae369f93748d67206e) | Spring Boot core module and its tests, not all modules |
| `java-conductor` | [conductor-oss/conductor](https://github.com/conductor-oss/conductor/tree/3d53b1b3965d33d3d5fca41ba5aac81fb46be8b6) | Conductor core module and its tests, not the entire server |
| `go-prometheus` | [prometheus/prometheus](https://github.com/prometheus/prometheus/tree/6aea7b8faf8afab2bc49c1466eb2978a8523ca48) | Prometheus binary and model/labels tests |
| `go-kubernetes` | [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes/tree/9480e9938fca1537028d590d2e266f0b73108c19) | kube-apiserver and pkg/util/taints tests, using vendored dependencies |

The original IDs remain `node`, `rust`, `cpp`, `java` and `go`. To run all 15, enter this in **targets**:

```json
["node","node-website","node-ethereum","rust","rust-ruff","rust-nushell","cpp","cpp-opencv","cpp-duckdb","java","java-spring","java-conductor","go","go-prometheus","go-kubernetes"]
```

For an initial smoke test select one target (for example `["rust-ruff"]`), one available runner and one repetition. For seven labels and one repetition, all 15 targets create 105 cold and 105 warm jobs, plus orchestration jobs. The 256-job limit applies separately to each matrix; seven labels and three repetitions would exceed it. Larger builds can need considerable disk, memory, time and paid runner capacity; each benchmark job has a 180-minute timeout. The warm matrix waits for all cold jobs, so an unavailable label can hold up the entire warm phase.

The new Node targets use their respective pinned pnpm versions and store dependencies under the benchmark cache directory. Rust, Go, Java and C++ use the isolated caches described above. `go-kubernetes` uses the repository's vendored dependencies; its install stage measures dependency package loading, not a network download. `cpp-duckdb` uses a SQL smoke test rather than a full test suite. Toolchains can differ between targets to meet upstream requirements, so compare a target across providers rather than across different projects. Compiler, dependency and provider-level caches still need inspection: in particular, the earlier Avrea C++ measurements used remote compiler-cache hits even in cold-labelled jobs.

The initial GitHub smoke tests passed all ten targets after correcting the Node.js website toolchain and OpenCV test-support configuration. The first Ethereum.org runs on Monk CI 4-vCPU and Avrea 4-vCPU failed with a JavaScript heap out-of-memory error; its build now uses the same explicit 8 GiB heap limit on all providers and needs a fresh comparison. Projects can require additional setup or external services; inspect job logs and resolve failures before interpreting results.
