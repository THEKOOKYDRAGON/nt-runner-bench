# Standard build performance

This manually triggered workflow checks out five public upstream repositories at fixed commits and compares the same workload on the supplied Linux x86-64 runner labels. It does not alter upstream source files. These pins were selected for this implementation; the four pins other than ripgrep were not verified against the separate Miro card.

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
2. Run **Actions → Standard build performance → Run workflow**. Set `runner_labels` to a JSON array such as `["monkci-ubuntu-24.04-4", "ACTUAL_AVREA_LABEL", "ACTUAL_DEPOT_LABEL"]`, replacing placeholders with actual labels. Choose 1–10 repetitions; start with 1 to smoke-test.
3. Read **Compare stage timings** in the workflow summary and download the `build-metadata-*` artifacts for raw stage timings and environment metadata. Inspect failures in individual jobs.

Each repetition creates five cold jobs and five warm jobs **per label**: 30 jobs for three labels at one repetition; 300 at ten repetitions. Each stage has `max-parallel: 3`. Unavailable runner labels can remain queued, and workflow runs incur provider, GitHub and network charges. Cancel the workflow if it is not progressing as expected.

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
