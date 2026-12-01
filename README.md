# workflows

[Composite Actions](https://docs.github.com/en/actions/creating-actions/creating-a-composite-run-steps-action#testing-out-your-action-in-a-workflow) for fastai and Answer.AI projects.

## `setup-uv`

Installs `uv` via `astral-sh/setup-uv@v10.4.0`, optionally sets up Python (`actions/setup-python@v7`) when `python-version` is provided, forwards `enable-cache` (default `'auto'`), and exports `UV_TORCH_BACKEND=cpu` via `$GITHUB_ENV` unless already set.

```yaml
- uses: AnswerDotAI/workflows/setup-uv@master
  with:
    python-version: '3.13'
```

## `sccache`

Installs `sccache` and starts its server backed by a Cloudflare R2 URL. Skips setup when `r2-url` is empty so external fork pull requests fall back to plain `rustc`.

```yaml
- uses: AnswerDotAI/workflows/sccache@master
  with:
    r2-url: ${{ secrets.SCCACHE_R2 }}
```

## `maturin-build`

Installs `maturin` (plus `patchelf`, `ziglang`, and `cargo-zigbuild` on Linux when `--zig` or `zig: true` is set) into a fixed path (`/tmp/aai-maturin` on Unix, `$RUNNER_TEMP/aai-maturin` on Windows) so `cargo-zigbuild`'s `CARGO_TARGET_*_LINKER` wrapper hits `sccache` across runs. Adds its `bin` directory to `PATH` and runs `maturin` (`command: setup` installs tools onto `PATH` without running `maturin`).

```yaml
- uses: AnswerDotAI/workflows/maturin-build@master
  with:
    args: --profile dist --out dist ${{ runner.os == 'Linux' && '--zig' || '' }}
    manylinux: '2_31'
```

## `octavo-docs`

Builds a documentation site with Octavo (`octavo-build`, or `nbdev-docs` when `[tool.nbdev]` is in `pyproject.toml`) and deploys it to GitHub Pages. Optional inputs: `python-version` (default `'3.13'`), `octavo` (default `'aai-octavo>=0.0.8'`), `nbdev` (default `'nbdev>=3.3.38'`), `install` (default `'auto'`, installing `.[dev]` for nbdev projects with a `dev` extra and `.` otherwise; pass `''` to skip package install or a custom command), `path` (default `'.'`), `output` (default `'_docs'`), `rust` (default `'auto'`, enabled when `r2-url` is set or `Cargo.toml` exists; pass `'true'` or `'false'` to override), and `r2-url` (default `''`, used for `sccache` when Rust is enabled). Output: `page_url`.

```yaml
name: Docs

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: false

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.docs.outputs.page_url }}
    steps:
      - id: docs
        uses: AnswerDotAI/workflows/octavo-docs@master
```

For Rust/maturin repositories, pass `r2-url` (Rust and `sccache` enable automatically when `Cargo.toml` exists or `r2-url` is set; override `install` only if you need a custom build step):

```yaml
      - id: docs
        uses: AnswerDotAI/workflows/octavo-docs@master
        with:
          r2-url: ${{ secrets.SCCACHE_R2 }}
```

For pure-Markdown or crate-only repositories without a Python package to install, pass `install: ''`.

## `ship-setup`

Shared setup action used by `ship-docs` and `ship-ci`. Checks out the repository (unless `skip-checkout: 'true'`), sets up `uv` and Python (`python-version`, default `'3.13'`), enables Rust and `sccache` when `rust: 'true'` or when `rust: 'auto'` with `r2-url` or both `Cargo.toml` and `pyproject.toml`, and installs `fastship` plus the project package (`install: 'auto'` installs `.[dev]` when a `dev` extra exists, `.` when `pyproject.toml` exists, and skips otherwise; pass `''` to skip or a custom shell command to override).

## `ship-docs`

Builds a documentation site with `ship-docs` and deploys it to GitHub Pages. Calls `ship-setup` (forwarding `python-version`, `fastship`, `install`, `rust`, `r2-url`, and `enable-cache`) plus `path` (default `'.'`), `output` (default `'_docs'`), and `strict` (default `'true'`, passes `--strict` to fail on unresolved document links). Pass `fastship: ''` when building `fastship` itself. Output: `page_url`.

```yaml
name: Docs

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: false

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.docs.outputs.page_url }}
    steps:
      - id: docs
        uses: AnswerDotAI/workflows/ship-docs@master
```

For Rust/maturin repositories, pass `r2-url` (Rust and `sccache` enable automatically when `Cargo.toml` and `pyproject.toml` exist or `r2-url` is set; override `install` only if you need a custom build step):

```yaml
      - id: docs
        uses: AnswerDotAI/workflows/ship-docs@master
        with:
          r2-url: ${{ secrets.SCCACHE_R2 }}
```

## `ship-ci`

Calls `ship-setup`, checks notebook cleanliness (`ship-clean`) and generated-file sync (`ship-export`, failing on both modified tracked files and untracked non-ignored outputs), then runs `ship-test` once (covering notebooks, literate `.py` modules, and `pytest`). Forwards all `ship-setup` inputs (`python-version`, `fastship`, `install`, `rust`, `r2-url`, `enable-cache`, `skip-checkout`) plus `strip` (default `'true'`), `check-export` (default `'true'`), `skip-test` (default `'false'`), `flags` (default `''`), `setup` (default `''`), and `test-args` (default `''`).

```yaml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: AnswerDotAI/workflows/ship-ci@master
```
