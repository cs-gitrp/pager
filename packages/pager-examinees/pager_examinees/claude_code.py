"""Claude Code takes the exam: one recorded incident, HolmesGPT's read-only tools behind our gate, nothing else.

    python -m pager_examinees.claude_code REPOSITORY OUT_DIR [--model M] [--minutes 20] [--most 10] [--today]

It runs on a person's own plan, which others share, so it is careful with it: it reads the plan's usage first (that costs nothing), refuses to start when much is used,
looks again every minute, stops at a fixed time or a fixed share, runs at most three times a day, and keeps every answer so that nothing has to run twice.
"""
from __future__ import annotations
import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from .borrowed import latest_offer, token
from .post import Post

RUNS_A_DAY, SESSION, WEEK = 3, 50, 25              # don't start above these, in per cent of the plan
SCHEMA = {"type": "object", "required": ["suspects", "unsure"], "properties": {
    "suspects": {"type": "array", "maxItems": 5, "description": "possible root causes, the most likely first, at most five", "items": {
        "type": "object", "required": ["part", "what", "why"], "properties": {
            "part": {"type": "string", "description": "the service or component, by the name it has in the cluster"},
            "what": {"type": "string", "description": "what is wrong with it, in one short sentence"},
            "why": {"type": "string", "description": "the evidence, in one or two sentences"}}}},
    "unsure": {"type": "boolean", "description": "true if the evidence doesn't point to one cause"}}}
# Nothing of this may leave the machine but the questions to the model: no cloud session, no remote control, no published page, no connector, no saved session.
SETTINGS = {"enableArtifact": False, "disableRemoteControl": True, "remoteControlAtStartup": False, "autoUploadSessions": False, "disableClaudeAiConnectors": True,
            "autoMemoryEnabled": False, "permissions": {"allow": ["mcp__shop"]}}


def program() -> str:
    found = sorted(glob.glob(str(Path.home() / ".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude*")), key=os.path.getmtime)
    return found[-1] if found else "claude"


def clean_env() -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
    return env | {"ENABLE_TOOL_SEARCH": "false", "MCP_TOOL_TIMEOUT": "200000", "MAX_MCP_OUTPUT_TOKENS": "25000"}


def usage() -> dict:
    """{'session': 5, 'week': 69}: what the plan has used, read without asking the model anything."""
    with tempfile.TemporaryDirectory() as empty:
        r = subprocess.run([program(), "-p", "/usage", "--no-session-persistence", "--setting-sources", "", "--strict-mcp-config", "--tools", "", "--output-format", "json"],
                           capture_output=True, text=True, encoding="utf8", cwd=empty, env=clean_env(), timeout=90, stdin=subprocess.DEVNULL, check=False)
    said = json.loads(r.stdout)
    if said.get("local_command") != "usage":
        raise RuntimeError("the usage can't be read, so nothing is started")
    return read_usage(said["result"])


def read_usage(text: str) -> dict:
    session, week = re.search(r"Current session: (\d+)% used", text), re.search(r"Current week \(all models\): (\d+)% used", text)
    if not (session and week):
        raise RuntimeError("the usage can't be read, so nothing is started")
    return {"session": int(session[1]), "week": int(week[1])}


def may_start(now: dict, done_today: int, today: bool) -> str | None:
    """Why not, or nothing. today: the owner allowed it for today although much is used."""
    if done_today >= RUNS_A_DAY:
        return f"{done_today} runs today already"
    if not today and (now["session"] >= SESSION or now["week"] >= WEEK):
        return f"{now['session']}% of the 5 hours and {now['week']}% of the week are used"
    return None


def newest_issue(repository: str) -> int:
    r = subprocess.run(["gh", "api", f"repos/{repository}/issues?state=open&labels=examinee&per_page=1", "--jq", ".[0].number"], capture_output=True, text=True, timeout=60, check=True)
    return int(r.stdout)


def run(repository: str, out: Path, model: str, effort: str, minutes: int, most: int, turns: int, today: bool) -> dict:
    day = datetime.date.today().isoformat()
    before = usage()
    if why := may_start(before, len(list(out.glob(f"{day}-*/result.json"))), today):
        raise SystemExit(f"not started: {why}")
    issue = newest_issue(repository)
    offer = latest_offer(Post(repository, issue, token(), ("github-actions[bot]",)))
    here = out / f"{day}-{datetime.datetime.now():%H%M}"
    (here / "empty").mkdir(parents=True)
    borrowed = Path(__file__).with_name("borrowed.py")
    (here / "tools.json").write_text(json.dumps({"mcpServers": {"shop": {"command": sys.executable, "args": [str(borrowed), repository, str(issue)]}}}))
    (here / "settings.json").write_text(json.dumps(SETTINGS))
    cmd = [program(), "-p", offer["alert"], "--model", model, "--effort", effort, "--tools", "", "--strict-mcp-config", "--mcp-config", str(here / "tools.json"), "--setting-sources", "",
           "--settings", str(here / "settings.json"), "--disable-slash-commands", "--no-session-persistence", "--max-turns", str(turns), "--json-schema", json.dumps(SCHEMA),
           "--output-format", "stream-json", "--verbose"]
    began, stopped, seen = time.monotonic(), None, [before]
    with (here / "stream.jsonl").open("wb") as said, (here / "errors.txt").open("wb") as bad:
        proc = subprocess.Popen(cmd, stdout=said, stderr=bad, stdin=subprocess.DEVNULL, cwd=here / "empty", env=clean_env())

        def watch():
            nonlocal stopped
            while proc.poll() is None:
                time.sleep(60)
                try:
                    seen.append(usage())
                except Exception as e:                              # noqa: BLE001 - one reading may fail; the time limit still holds
                    print("the usage couldn't be read:", str(e)[:200], flush=True)
                    continue
                if proc.poll() is None and max(seen[-1][k] - before[k] for k in before) >= most:
                    stopped = f"{most}% of the plan used"
                    proc.kill()
        threading.Thread(target=watch, daemon=True).start()
        try:
            proc.wait(60 * minutes)
        except subprocess.TimeoutExpired:
            stopped = f"{minutes} minutes are over"
            proc.kill()
    seconds = round(time.monotonic() - began, 1)
    Post(repository, issue, token(), ()).send("STOP", "end", {})
    lines = [json.loads(x) for x in (here / "stream.jsonl").read_text(encoding="utf8").splitlines() if x.startswith("{")]
    last: dict = next((x for x in reversed(lines) if x.get("type") == "result"), {})
    asked = [b["name"] for x in lines if x.get("type") == "assistant" for b in x["message"]["content"] if b.get("type") == "tool_use" and b["name"].startswith("mcp__")]
    start: dict = next((x for x in lines if x.get("subtype") == "init"), {})
    result = {"examinee": "Claude Code " + start.get("claude_code_version", "?"), "model": model, "effort": effort, "alert": offer["alert"], "answer": last.get("structured_output"), "report": last.get("result"),
              "tool calls": len(asked), "turns": last.get("num_turns"), "seconds": seconds, "stopped": stopped, "tools it had": start.get("tools"), "cost at list price": last.get("total_cost_usd"),
              "tokens": last.get("usage"), "plan before": before, "plan after": usage(), "plan on the way": seen}
    (here / "result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf8")
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("repository"); p.add_argument("out", type=Path)
    p.add_argument("--model", default="claude-sonnet-5-6"); p.add_argument("--effort", default="medium")
    p.add_argument("--minutes", type=int, default=20); p.add_argument("--most", type=int, default=10); p.add_argument("--turns", type=int, default=40)
    p.add_argument("--today", action="store_true", help="the owner allowed runs today although much of the plan is used")
    a = p.parse_args()
    print(json.dumps(run(a.repository, a.out, a.model, a.effort, a.minutes, a.most, a.turns, a.today), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
