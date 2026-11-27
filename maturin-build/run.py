import os, re, shlex, subprocess, sys
from pathlib import Path

cmd = os.environ.get("INPUT_COMMAND", "").strip() or "build"
args = shlex.split(os.environ.get("INPUT_ARGS", ""))
manylinux = os.environ.get("INPUT_MANYLINUX", "").strip()
target = os.environ.get("INPUT_TARGET", "").strip()
zig_in = os.environ.get("INPUT_ZIG", "").strip().lower()
workdir = os.environ.get("INPUT_WORKDIR", "").strip() or "."

is_linux, is_win = sys.platform.startswith("linux"), sys.platform == "win32"
ext = ".exe" if is_win else ""

# Fixed path keeps cargo-zigbuild's exe_hash constant so sccache hits across runs.
tool_dir = Path(os.environ.get("RUNNER_TEMP", r"C:\aai-maturin")) / "aai-maturin" if is_win else Path("/tmp/aai-maturin")
tools_dir, bin_dir = tool_dir / "tools", tool_dir / "bin"
maturin_bin = bin_dir / f"maturin{ext}"

need_patchelf = is_linux and cmd != "sdist"
want_zig = is_linux and (zig_in == "true" or "--zig" in args)
needed = [maturin_bin] + ([bin_dir / "patchelf"] if need_patchelf else []) + ([bin_dir / "cargo-zigbuild", bin_dir / "zig"] if want_zig else [])

if not all(p.exists() for p in needed):
    pkgs = (["patchelf"] if need_patchelf else []) + (["ziglang", "cargo-zigbuild"] if want_zig else [])
    execs = [p for p in pkgs if p != "ziglang"]
    install_cmd = ["uv", "tool", "install", "--force", "maturin"]
    for p in pkgs: install_cmd += ["--with", p]
    if execs: install_cmd += ["--with-executables-from", ",".join(execs)]
    subprocess.run(install_cmd, env=os.environ | {"UV_TOOL_DIR": str(tools_dir), "UV_TOOL_BIN_DIR": str(bin_dir)}, check=True)
    if want_zig:
        zig_path = subprocess.check_output(
            [str(tools_dir / "maturin" / "bin" / "python"), "-c", "import pathlib, ziglang; print(pathlib.Path(ziglang.__file__).parent / 'zig')"],
            text=True,
        ).strip()
        zig_link = bin_dir / "zig"
        zig_link.unlink(missing_ok=True)
        zig_link.symlink_to(zig_path)

if gh_path := os.environ.get("GITHUB_PATH"):
    with open(gh_path, "a", encoding="utf-8") as f: f.write(f"{bin_dir}\n")

run_env = os.environ | {"PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"}
run_env.setdefault("CARGO_INCREMENTAL", "0")
run_env.setdefault("CARGO_TERM_COLOR", "always")

subprocess.run([str(maturin_bin), "--version"], env=run_env, check=True)
if want_zig:
    subprocess.run([str(bin_dir / "cargo-zigbuild"), "--version"], env=run_env, check=True)
    subprocess.run([str(bin_dir / "zig"), "version"], env=run_env, check=True)

if cmd == "setup": sys.exit(0)

if cmd in ("build", "publish"):
    if not is_linux: args = [a for a in args if a != "--zig"]
    arg_target = (
        next((args[i + 1] for i, a in enumerate(args[:-1]) if a == "--target"), "")
        or next((a.split("=", 1)[1] for a in args if a.startswith("--target=")), "")
    )
    if eff_target := target or arg_target:
        libdir = subprocess.check_output(["rustc", "--print", "target-libdir", "--target", eff_target], env=run_env, text=True).strip()
        if not Path(libdir).is_dir(): subprocess.run(["rustup", "target", "add", eff_target], env=run_env, check=True)
        if not arg_target: args = ["--target", eff_target, *args]
    if is_linux and manylinux:
        ml = re.sub(r"^manylinux_?", "", manylinux)
        has_ml = any(a in ("--manylinux", "--compatibility") or a.startswith(("--manylinux=", "--compatibility=")) for a in args)
        if ml and ml != "auto" and not has_ml: args = ["--manylinux", ml, *args]

subprocess.run([str(maturin_bin), cmd, *args], cwd=workdir, env=run_env, check=True)
