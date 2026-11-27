import json, os, subprocess, sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

u = urlsplit(os.environ["R2_URL"].strip())
parts = [p for p in u.path.strip("/").split("/") if p]
if u.scheme not in ("http", "https") or not u.hostname or not parts:
    raise SystemExit("Invalid r2-url: expected https://[key:secret@]<endpoint>/<bucket>[/prefix]")
if (u.username is None) != (u.password is None):
    raise SystemExit("Invalid r2-url: specify both access key and secret key, or neither")

endpoint = f"{u.scheme}://{u.hostname}" + (f":{u.port}" if u.port else "")
ak = unquote(u.username) if u.username is not None else None
sk = unquote(u.password) if u.password is not None else None
rw_mode = parse_qs(u.query).get("rw_mode", [None])[0]

s3 = dict(bucket=parts[0], endpoint=endpoint, region="auto", use_ssl=(u.scheme == "https"), no_credentials=(ak is None))
if len(parts) > 1: s3["key_prefix"] = "/".join(parts[1:])
if rw_mode or ak is None: s3["rw_mode"] = rw_mode or "READ_ONLY"

tmp = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
cfg, err_log = tmp / "sccache.toml", tmp / "sccache.log"
ws = os.environ.get("GITHUB_WORKSPACE")
header = f"basedirs = [{json.dumps(ws)}]\n\n" if ws else ""
cfg.write_text(header + "[cache.s3]\n" + "\n".join(f"{k} = {json.dumps(v)}" for k, v in s3.items()) + "\n", encoding="utf-8")

drop = {"R2_URL", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AWS_PROFILE"}
env = {k: v for k, v in os.environ.items() if k not in drop}
env.update(SCCACHE_CONF=str(cfg), SCCACHE_IDLE_TIMEOUT="0", SCCACHE_SKIP_CACHE_CHECK="1", SCCACHE_ERROR_LOG=str(err_log))
if ak is not None: env.update(AWS_ACCESS_KEY_ID=ak, AWS_SECRET_ACCESS_KEY=sk)

subprocess.run(["sccache", "--stop-server"], env=env, capture_output=True)
err_log.unlink(missing_ok=True)
r = subprocess.run(["sccache", "--start-server"], env=env)
if r.returncode:
    if err_log.exists() and (log := err_log.read_text(errors="replace")): print(log, file=sys.stderr)
    raise SystemExit(r.returncode)

if gh_env := os.environ.get("GITHUB_ENV"):
    with open(gh_env, "a", encoding="utf-8") as f: f.write("RUSTC_WRAPPER=sccache\nCARGO_INCREMENTAL=0\n")
