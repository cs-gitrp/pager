"""What can we afford?  Plan step 5: open models on Kaggle's two T4 cards, each asked the same recorded outages through HolmesGPT.

    python afford.py JOB.json      (on Kaggle; push.py sends it there)

JOB.json: {"models": [...], "recordings": [...], "tries": 2, "steps": 30, "tokens": 600000, "minutes": 20, "stop": 150, "speed": false}
  minutes  the most one investigation may take; then the model has to conclude          stop  no new model is started after so many minutes
  speed    only load each model and measure how fast it reads and writes: no investigations

Recordings play side by side on this machine (pager_replay), HolmesGPT runs untouched behind our gate (pager_holmes), llama.cpp serves the model. What was done to
the shop isn't on this machine at all: the recordings carry letters for names. Judged afterwards, at home, by afford_judge.py.
"""
from __future__ import annotations
import contextlib
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT, W, OUT = HERE.parents[2], Path("/tmp/pager"), Path("/kaggle/working")
sys.path[:0] = [str(ROOT / "packages/pager-replay")]
from pager_replay.play import playing                                                            # noqa: E402

LLAMA = "https://github.com/ggml-org/llama.cpp/releases/download/b13855/"
BUILDS = {True: [("llama-b13855-bin-ubuntu-cuda-12.8-x64.tar.gz", "8462b2ad145949ed14b6cc1f470fd41d9d9db05ce6af60a32bb63c16ea056267"),
                 ("cudart-llama-b13855-bin-ubuntu-cuda-12.8-x64.tar.gz", "bae829ac667fd19dac8f8eb023d9d53d98386b78a9fe3062e96d56224e17cebd")],
          False: [("llama-b13855-bin-ubuntu-x64.tar.gz", "5a4e12854444fdb50b095c83c4a7030526df5c60830e7c16e92a1289637bdf29")]}
PY = "/tmp/holmes/bin/python"
LIBS = f"{W}/llama:{os.environ.get('LD_LIBRARY_PATH', '')}"          # the machine's own list stays: the graphics driver is on it, and without it a model quietly runs on the processor
BEGAN = time.time()


def say(*words):
    print(f"[{(time.time() - BEGAN) / 60:5.1f}]", *words, flush=True)


def run(cmd: str, **more) -> str:
    r = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False, **more)           # noqa: S602 - commands written in this file
    say(f"$ {cmd[:150]} -> {r.returncode}")
    if r.returncode:
        raise SystemExit(r.stdout[-3000:])
    return r.stdout


def fetch(url: str, sha: str, to: Path) -> Path:
    if not to.exists():
        run(f"curl -fsSL --retry 5 -C - -o {to}.part '{url}'")
        h = hashlib.sha256()
        with open(f"{to}.part", "rb") as f:
            while block := f.read(1 << 24):
                h.update(block)
        if h.hexdigest() != sha:
            raise SystemExit(f"{url} is not the file we expect: {h.hexdigest()}")
        Path(f"{to}.part").rename(to)
    return to


def get(url: str, data=None, timeout=900):
    body = json.dumps(data).encode() if data is not None else None
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}), timeout=timeout) as r:
        return json.load(r)


def cards() -> list[dict]:
    try:
        rows = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=False).stdout.splitlines()
    except FileNotFoundError:
        return []
    return [dict(zip(("name", "used", "total", "busy"), (x.strip() for x in r.split(",")), strict=True)) for r in rows if r.strip()]


@contextlib.contextmanager
def served(name: str, m: dict, files: list[Path]):
    """The model behind one or two addresses: a small one on each card, a large one across both."""
    n = len(cards())
    many = n if m["cards"] == 1 else 1
    procs, urls = [], []
    try:
        for i in range(many):
            log = (OUT / f"server-{name}-{i}.log").open("wb")
            env = {**os.environ, "LD_LIBRARY_PATH": LIBS} | ({"CUDA_VISIBLE_DEVICES": str(i)} if m["cards"] == 1 else {})
            cmd = [f"{W}/llama/llama-server", "-m", files[0], "--alias", name, "-c", m["context"] * m["slots"], "-np", m["slots"], "--jinja", "--chat-template-kwargs", json.dumps(m["say"]),
                   "--host", "127.0.0.1", "--port", 8090 + i, "-t", max(1, (os.cpu_count() or 4) // many), *(["-ngl", 999] if n else []), *m["flags"]]
            procs.append(subprocess.Popen([str(c) for c in cmd], stdout=log, stderr=subprocess.STDOUT, env=env))
            urls.append(f"http://127.0.0.1:{8090 + i}")
        end = time.time() + 900
        for p, url in zip(procs, urls, strict=True):
            while True:
                try:
                    if get(url + "/health", timeout=5).get("status") == "ok":
                        break
                except OSError:
                    pass
                if p.poll() is not None or time.time() > end:
                    raise RuntimeError(f"{name} didn't start: " + (OUT / f"server-{name}-0.log").read_text(errors="replace")[-2500:])
                time.sleep(2)
        yield urls
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            with contextlib.suppress(subprocess.TimeoutExpired):
                p.wait(30)
            p.kill()


def speed(url: str, slots: int) -> dict:
    """How fast it reads and writes, alone and with every slot taken. Text that isn't in its cache, a little different each time."""
    def one(k, got):
        text = " ".join(f"{k}{i}: the order {i * 7919 % 10007} waited {i * 31 % 977} ms in the queue." for i in range(420))
        got.append(get(url + "/v1/chat/completions", {"messages": [{"role": "user", "content": text + "\nWrite 300 words about these orders."}], "max_tokens": 300})["timings"])
    out: dict = {}
    for together in [1, *sorted({1, slots})]:                # the first round only warms the card up (about a minute, once), and the next one replaces it
        got = []
        threads = [threading.Thread(target=one, args=(f"{together}{k}{len(out)}", got)) for k in range(together)]
        [t.start() for t in threads]; [t.join() for t in threads]
        out[str(together)] = [{"read": round(t["prompt_per_second"], 1), "read tokens": t["prompt_n"], "write": round(t["predicted_per_second"], 1)} for t in got]
    return out


def investigated(name, m, url, where: dict, letter: str, n: int, job: dict) -> dict:
    out = OUT / name / f"{letter}-{n}"
    out.mkdir(parents=True)
    env = {**os.environ, "PYTHONPATH": str(ROOT / "packages/pager-holmes"), "PAGER_MODEL_KEY": "none", "TEMPERATURE": "none", "LLM_REQUEST_TIMEOUT": "1800",
           "OVERRIDE_MAX_CONTENT_SIZE": str(m["context"]), "OVERRIDE_MAX_OUTPUT_TOKEN": "8192"}
    began = time.time()
    with (out / "said.log").open("wb") as log:
        cmd = [PY, "-m", "pager_holmes.investigate", W / f"where-{letter}.json", W / f"alert-{letter}.txt", out / "it", "--model", f"openai/{name}", "--api-base", url + "/v1",
               "--steps", job["steps"], "--tokens", job["tokens"], "--minutes", job["minutes"]]
        try:
            code = subprocess.run([str(c) for c in cmd], stdout=log, stderr=subprocess.STDOUT, env=env, timeout=60 * job["minutes"] * 2 + 300, check=False).returncode
        except subprocess.TimeoutExpired:
            code = "too long"
    return {"recording": letter, "try": n, "code": code, "began": round(began - BEGAN), "seconds": round(time.time() - began, 1)}


def asked(name: str, m: dict, urls: list[str], wheres: dict, job: dict) -> dict:
    """Every recording, `tries` times, as many at once as there are slots."""
    todo, done, lock = queue.Queue(), [], threading.Lock()
    for n in range(1, job["tries"] + 1):
        for letter in wheres:
            todo.put((letter, n))

    def work(url):
        while True:
            try:
                letter, n = todo.get_nowait()
            except queue.Empty:
                return
            row = investigated(name, m, url, wheres[letter], letter, n, job)
            with lock:
                done.append(row)
                say(name, row)

    began, busy, stop = time.time(), [], threading.Event()

    def watch():
        while not stop.wait(15):
            busy.append([[int(c["busy"]), int(c["used"])] for c in cards()])
    threading.Thread(target=watch, daemon=True).start()
    hands = [threading.Thread(target=work, args=(url,)) for url in urls for _ in range(m["slots"])]
    [h.start() for h in hands]; [h.join() for h in hands]
    stop.set()
    return {"seconds": round(time.time() - began, 1), "at once": len(hands), "investigations": done, "cards": busy[::4]}


def main():
    job = json.loads(Path(sys.argv[1]).read_text())
    models, gpu = json.loads((HERE / "models.json").read_text()), bool(cards())
    result = {"job": job, "cards": cards(), "cpus": os.cpu_count(), "commit": run(f"git -C {ROOT} rev-parse HEAD").strip(), "models": {}}
    say(result["cards"], shutil.disk_usage("/tmp"))
    save = lambda: (OUT / "result.json").write_text(json.dumps(result, indent=1))
    (W / "llama").mkdir(parents=True, exist_ok=True)
    for pack, sha in BUILDS[gpu]:
        run(f"tar xzf {fetch(LLAMA + pack, sha, W / pack)} -C {W}/llama --strip-components 1")
    say(run(f"{W}/llama/llama-server --version", env={**os.environ, "LD_LIBRARY_PATH": LIBS}).strip()[-300:])
    if gpu:
        seen = run(f"{W}/llama/llama-server --list-devices", env={**os.environ, "LD_LIBRARY_PATH": LIBS})
        say(seen.strip()[-600:])
        if "CUDA" not in seen:
            raise SystemExit("the model can't see the cards:\n" + run(f"ldd {W}/llama/libggml-cuda.so | grep 'not found'; find / -name 'libcuda.so*' 2>/dev/null; true", env={**os.environ, "LD_LIBRARY_PATH": LIBS}))
    with contextlib.ExitStack() as stack:
        wheres = {}
        if not job.get("speed"):
            run(f"{sys.executable} -m pip install -q uv==0.14.0 && uv venv -q --python 3.12 /tmp/holmes && "
                f"uv pip install -q --python /tmp/holmes --require-hashes -r {ROOT}/packages/pager-holmes/requirements.txt")
            pack = next(Path("/kaggle/input").rglob("recordings.bin"))
            with tarfile.open(pack) as t:
                t.extractall(W / "recordings", filter="data")
            run(f"chmod +x {W}/recordings/kube/*")
            for i, letter in enumerate(job["recordings"]):
                wheres[letter] = stack.enter_context(playing(W / "recordings" / letter, W / "play" / letter, W / "recordings/kube", port=41000 + 40 * i))
                (W / f"where-{letter}.json").write_text(json.dumps(wheres[letter]))
                text = run(f"{PY} -m pager_holmes.alert {W}/where-{letter}.json", env={**os.environ, "PYTHONPATH": str(ROOT / "packages/pager-holmes")})
                (W / f"alert-{letter}.txt").write_text(text)
                say(letter, text.strip())
        for name in job["models"]:
            if (time.time() - BEGAN) / 60 > job["stop"]:
                say("no time left for", name)
                break
            m, began = models[name], time.time()
            files = [fetch(url, sha, W / url.rsplit("/", 1)[1]) for url, sha in m["files"]]
            row = result["models"][name] = {"fetched in": round(time.time() - began)}
            began = time.time()
            try:
                with served(name, m, files) as urls:
                    row |= {"loaded in": round(time.time() - began), "on the cards": cards(), "speed": speed(urls[0], m["slots"])}
                    say(name, row)
                    save()
                    if not job.get("speed"):
                        row |= asked(name, m, urls, wheres, job)
            except Exception as e:                                                                 # noqa: BLE001 - one model that fails doesn't take the others with it
                row["failed"] = f"{type(e).__name__}: {e}"[:3000]
                say(name, "failed:", row["failed"])
            save()
            for f in files:
                f.unlink()
    say("done")


if __name__ == "__main__":
    main()
