"""The counting behind "can this model use tools?". Standard library only."""
import json

from pager_holmes.valid import UNREADABLE, count, judged

TOOLS = {"query": {"type": "object", "required": ["q", "start", "step"], "properties": {
    "q": {"type": "string"}, "start": {"type": ["string", "null"]}, "step": {"anyOf": [{"type": "integer"}, {"type": "null"}]}, "how": {"type": "string", "enum": ["Plain", "Bytes"]},
    "parts": {"type": "array", "items": {"type": "string"}}}}}


def ask(name="query", **arguments):
    return {"name": name, "arguments": json.dumps(arguments)}


def test_a_good_question():
    assert judged(ask(q="up", start=None, step=60), TOOLS) is None
    assert judged(ask(q="up"), TOOLS) is None                            # what may be nothing may be left out
    assert judged(ask(q="up", how="Bytes", parts=["a"]), TOOLS) is None


def test_every_way_to_get_it_wrong():
    assert judged(ask("bash", q="ls"), TOOLS) == "there is no such tool"
    assert judged({"name": "query", "arguments": '{"q": "up"'}, TOOLS) == "not JSON"
    assert judged({"name": "query", "arguments": '["up"]'}, TOOLS) == "not an object"
    assert judged(ask(start="-60"), TOOLS) == "q is missing"
    assert judged(ask(q="up", limit=3), TOOLS) == "there is no limit"
    assert judged(ask(q=3), TOOLS) == judged(ask(q=True), TOOLS) == "q is of the wrong kind"
    assert judged(ask(q="up", step="60"), TOOLS) == "step is of the wrong kind"
    assert judged(ask(q="up", how="Nice"), TOOLS) == "how is of the wrong kind"
    assert judged(ask(q="up", parts=[1]), TOOLS) == "parts is of the wrong kind"


def test_badly_written_isnt_the_same_as_finding_nothing():
    for text in ("Tempo API error 400: invalid TraceQL query: parse error at line 1", "Unexpected error executing query: Unknown string format: now",
                 "Failed to query Loki logs: 400 Client Error: Bad Request", 'Error: unknown flag: --all', "error: the server doesn't have a resource type \"podz\""):
        assert UNREADABLE.search(text), text
    for text in ("The prometheus query returned no result. Is the query correct?", 'Error from server (NotFound): pods "a" not found', "Read timed out."):
        assert not UNREADABLE.search(text), text


def test_the_count(tmp_path):
    (tmp_path / "tools.json").write_text(json.dumps([{"type": "function", "function": {"name": "query", "parameters": TOOLS["query"]}}]))
    (tmp_path / "calls.json").write_text(json.dumps([{"asks": [ask(q="up"), ask("bash", q="ls")]}, {"asks": [ask(q="{{")]}, {"asks": []}]))
    (tmp_path / "evidence.jsonl").write_text("\n".join(json.dumps(r) for r in [
        {"n": 1, "tool": "query", "asked": {"q": "up"}, "status": "success", "data": "1"}, {"n": 2, "tool": "query", "asked": {"q": "{{"}, "status": "error", "error": "parse error"}]))
    found = count(tmp_path)
    assert (found["asked"], found["valid"], found["reached"], found["understood"]) == (3, 2, 2, 1)
    assert found["bad"][0]["why"] == "there is no such tool" and found["not understood"][0]["error"] == "parse error"
