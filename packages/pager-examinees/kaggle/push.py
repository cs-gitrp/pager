"""Sends a job to Kaggle, private, waits for it, brings the results back. Runs at home.

    python push.py send NAME models=gpt-oss-20b,qwen3.5-9b recordings=a,b tries=2 ... [--hours 1] [--gpu]
    python push.py wait NAME
    python push.py pull NAME FOLDER

Kaggle fetches our code from the public repository at the exact commit that is pushed here. No key of ours goes there.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KAGGLE, OWNER, DATA = "E:/chandan/.tools/trainenv/Scripts/kaggle.exe", "chandan294", "chandan294/pager-recordings"
ROOT = Path(__file__).resolve().parents[3]
JOB = {"models": [], "recordings": [], "tries": 1, "steps": 30, "tokens": 600_000, "minutes": 20, "stop": 150, "speed": False}
SCRIPT = """import json, subprocess, sys
JOB = {job!r}
open("/tmp/job.json", "w").write(json.dumps(JOB))
subprocess.run("git clone -q https://github.com/cs-gitrp/pager /tmp/src && git -C /tmp/src checkout -q {commit}", shell=True, check=True)
sys.exit(subprocess.run([sys.executable, "/tmp/src/packages/pager-examinees/kaggle/afford.py", "/tmp/job.json"]).returncode)
"""


def kaggle(*args) -> str:
    import os
    r = subprocess.run([KAGGLE, *args], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"}, check=False)
    return "\n".join(x for x in (r.stdout + r.stderr).splitlines() if "outdated `kaggle`" not in x)


def git(*args) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


def send(a):
    commit = git("rev-parse", "HEAD")
    if git("status", "--porcelain", "packages") or "origin/main" not in git("branch", "-r", "--contains", commit):
        sys.exit("commit and push first: Kaggle fetches the code from the public repository")
    job = dict(JOB)
    for item in a.set:
        key, value = item.split("=", 1)
        if key not in JOB:
            sys.exit(f"there is no {key}")
        job[key] = value.split(",") if isinstance(JOB[key], list) else type(JOB[key])(json.loads(value))
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "job.py").write_text(SCRIPT.format(job=job, commit=commit), encoding="utf-8")
        Path(folder, "kernel-metadata.json").write_text(json.dumps({
            "id": f"{OWNER}/{a.name}", "title": a.name, "code_file": "job.py", "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": a.gpu,
            "enable_tpu": False, "enable_internet": True, "dataset_sources": [] if job["speed"] else [DATA], "competition_sources": [], "kernel_sources": []}))
        said = kaggle("kernels", "push", "-p", folder, "-t", str(int(a.hours * 3600)), *(["--accelerator", "NvidiaTeslaT4"] if a.gpu else []))
    print(said)
    sys.exit("successfully pushed" not in said.lower())


def wait(a):
    seen, began = "", time.monotonic()
    while True:
        said = kaggle("kernels", "status", f"{OWNER}/{a.name}")
        found = re.search(r"KernelWorkerStatus\.(\w+)", said)
        status = found[1] if found else said.strip()[-200:]
        if status != seen:
            print(f"{(time.monotonic() - began) / 60:5.1f} min  {status}", flush=True)
            seen = status
        if status in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCELLED"):
            sys.exit(status != "COMPLETE")
        time.sleep(30)


def pull(a):
    Path(a.folder).mkdir(parents=True, exist_ok=True)
    print(kaggle("kernels", "output", f"{OWNER}/{a.name}", "-p", a.folder, "-o")[-1500:])


p = argparse.ArgumentParser()
sub = p.add_subparsers(required=True)
for name, what in (("send", send), ("wait", wait), ("pull", pull)):
    s = sub.add_parser(name)
    s.add_argument("name")
    if name == "send":
        s.add_argument("set", nargs="*"); s.add_argument("--gpu", action="store_true"); s.add_argument("--hours", type=float, default=1)
    if name == "pull":
        s.add_argument("folder")
    s.set_defaults(run=what)
if __name__ == "__main__":
    a = p.parse_args()
    a.run(a)
