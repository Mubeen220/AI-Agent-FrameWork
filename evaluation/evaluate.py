"""Compare the model-driven agent with the original keyword version.

Scores the first decision only: the right tool with the right arguments, or no
tool when none is needed. Run from the repository root:  python -m evaluation.evaluate
"""
import json
import re
import time
from pathlib import Path

from agent import tools
from agent.core import SYSTEM_PROMPT, TOOL_CALL
from agent.model import LocalModel

HERE = Path(__file__).parent


def keyword_choice(question):
    """The decision rules of original/keyword_agent.py, unchanged except for tool names."""
    text = question.lower()
    numbers = [float(n) for n in re.findall(r"-?\d+\.?\d*", text)]
    for word in ("add", "multiply"):
        if word in text and len(numbers) >= 2:
            return word, {"a": numbers[0], "b": numbers[1]}
    if "time" in text:
        match = re.search(r"time in ([a-zA-Z ]+)", text)
        return "get_current_time", {"city": match.group(1).strip() if match else "London"}
    return None, {}


def model_choice(model, question):
    reply = model([{"role": "system", "content": SYSTEM_PROMPT},
                   {"role": "user", "content": question}], tools.schemas())
    calls = TOOL_CALL.findall(reply)
    if not calls:
        return None, {}
    try:
        data = json.loads(calls[0])
        return data["name"], data.get("arguments", {})
    except (json.JSONDecodeError, KeyError, TypeError):
        return "invalid call", {}


def correct(item, name, arguments):
    if name != item["tool"]:
        return False
    if name is None:
        return True
    want = item["args"]
    if not isinstance(arguments, dict) or set(arguments) != set(want):
        return False
    if "a" in want:
        try:
            got = [float(arguments["a"]), float(arguments["b"])]
        except (TypeError, ValueError):
            return False
        need = [want["a"], want["b"]]
        return sorted(got) == sorted(need) if name in ("add", "multiply") else got == need
    key = next(iter(want))
    return str(arguments[key]).split(",")[0].strip().lower() == want[key]


def main():
    items = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    model = LocalModel()
    model_choice(model, "Hello")  # the first call also reads the instructions; do not time it
    rows, seconds = [], 0
    for item in items:
        old = keyword_choice(item["q"])
        start = time.perf_counter()
        new = model_choice(model, item["q"])
        seconds += time.perf_counter() - start
        rows.append({"question": item["q"], "expected": item["tool"],
                     "keyword": old, "keyword_ok": correct(item, *old),
                     "model": new, "model_ok": correct(item, *new)})
        print("ok  " if rows[-1]["model_ok"] else "MISS", item["q"], "->", *new, flush=True)
    summary = {"model_name": model.name, "questions": len(rows),
               "keyword_correct": sum(r["keyword_ok"] for r in rows),
               "model_correct": sum(r["model_ok"] for r in rows),
               "seconds_per_decision": round(seconds / len(rows), 1)}
    print(summary)
    (HERE / "results.json").write_text(
        json.dumps({**summary, "rows": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
