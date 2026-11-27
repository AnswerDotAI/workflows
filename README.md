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

Builds a pure-Markdown Quarto documentation site with `ship-docs` (no Jupyter) and deploys it to GitHub Pages. Delegates Rust/maturin detection and package installation to `fastship`, using `sccache` when `r2-url` is provided and skipping compilation on pure Python or binary-only (`bindings = "bin"`) repositories. Optional inputs: `python-version` (default `'3.13'`), `r2-url` (default `''`). Output: `page_url`.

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

For Rust/maturin repositories using R2 caching, pass `r2-url` under `with:`:

```yaml
      - id: docs
        uses: AnswerDotAI/workflows/fastship-docs@master
        with:
          r2-url: ${{ secrets.SCCACHE_R2 }}
```
