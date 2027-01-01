"""Play a recording back, ask it everything the live shop was asked, compare.   python -m pager_replay.prove RECORDING KUBE_DIR OUT_DIR"""
from __future__ import annotations
import json
import subprocess
import sys
import time
from pathlib import Path

from .ask import ask_all, save
from .play import playing


def main(recording: Path, kube: Path, out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    asked, start = json.loads((recording / "questions.json").read_text()), time.time()
    with playing(recording, Path("/tmp/pager-play/work"), kube) as where:
        up = time.time() - start
        print(f"everything answers after {up:.0f} s", flush=True)
        where["kubectl"] = str(kube / "kubectl")
        start = time.time()
        save(out / "played.json.gz", ask_all(asked["questions"], where))
        print(f"{len(asked['questions'])} questions in {time.time() - start:.0f} s", flush=True)
    return subprocess.run([sys.executable, "-m", "pager_replay.same", str(recording), str(out / "played.json.gz"), str(out / "playback.json")], check=False).returncode


if __name__ == "__main__":
    sys.exit(main(*(Path(p) for p in sys.argv[1:4])))
