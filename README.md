# workflows

[Composite Actions](https://docs.github.com/en/actions/creating-actions/creating-a-composite-run-steps-action#testing-out-your-action-in-a-workflow) for fastai and Answer.AI projects.

## `setup-uv`

Installs `uv` using the organization's pinned `astral-sh/setup-uv` release.

```yaml
- uses: AnswerDotAI/workflows/setup-uv@master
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

## `fastship-docs`

Builds a pure-Markdown Quarto documentation site with `ship-docs` (no Jupyter) and deploys it to GitHub Pages. Optional inputs: `python-version` (default `'3.13'`), `fastship` (default `'fastship[docs]'`), `install` (default `'uv pip install --system -e .'`; pass `''` to skip package install), `rust` (default `'false'`), and `r2-url` (default `''`, used for `sccache` when `rust` is `'true'`). Output: `page_url`.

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
        uses: AnswerDotAI/workflows/fastship-docs@master
```

For Rust/maturin repositories, enable `rust` and pass `r2-url` (and override `install` when using `fastws.build_backend` + `cargo develop`):

```yaml
      - id: docs
        uses: AnswerDotAI/workflows/fastship-docs@master
        with:
          rust: 'true'
          r2-url: ${{ secrets.SCCACHE_R2 }}
          install: |
            uv pip install --system --config-settings-package my-project:metadata-only=1 -e . fastws-cli
            cargo develop
```

For pure-Markdown or crate-only repositories without a Python package to install, pass `install: ''`.
