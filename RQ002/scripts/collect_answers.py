"""Turn a finished workflow of model calls into an answers file for `rq2.llm record`.

    python -I scripts/collect_answers.py <transcript directory> <answers.json>

Each call ran in a fresh context. This reads what it returned, the tokens it used and
the tools it touched. An answer from a call that used any tool besides the one that
returns the answer is refused: such a call could have looked at other results.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

ALLOWED = {"StructuredOutput"}
TASK = "computed task]"  # marks the message that holds our prompt


def usage(transcript: Path) -> dict:
    messages, tools, stamps, other = {}, set(), [], 0
    for line in transcript.read_text().splitlines():
        d = json.loads(line)
        stamp = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")) if d.get("timestamp") else None
        if d.get("type") == "user" and isinstance(text := d["message"]["content"], str):
            if TASK in text:
                stamps = [stamp]  # the clock starts with our prompt, not with a request relayed earlier
            else:
                other += len(text)  # anything the harness said besides our prompt
        elif stamp and stamps:
            stamps.append(stamp)
        if d.get("type") == "assistant":
            m = d["message"]
            messages[m["id"]] = m["usage"]  # streamed parts of one message repeat its usage
            tools |= {c["name"] for c in m["content"] if c.get("type") == "tool_use"}
    total = lambda k: sum(u.get(k) or 0 for u in messages.values())  # noqa: E731
    return {"output_tokens": total("output_tokens"),
            "input_tokens": total("input_tokens") + total("cache_read_input_tokens") + total("cache_creation_input_tokens"),
            "messages": len(messages), "seconds": round((stamps[-1] - stamps[0]).total_seconds(), 1), "tools": sorted(tools),
            "other_user_characters": other}


def main() -> None:
    directory, out = Path(sys.argv[1]), Path(sys.argv[2])
    label, answers, refused = {}, {}, []
    for line in (directory / "journal.jsonl").read_text().splitlines():
        d = json.loads(line)
        if d["type"] == "started":
            label[d["agentId"]] = d["label"]
        elif d["type"] == "result" and d.get("result"):
            key, call = label[d["agentId"]], usage(directory / f"agent-{d['agentId']}.jsonl")
            if set(call["tools"]) - ALLOWED:
                refused.append((key, call["tools"]))
            else:
                answers[key] = {"answer": d["result"], "call": call}
    out.write_text(json.dumps(answers, ensure_ascii=False, indent=1))
    missing = sorted(set(label.values()) - set(answers) - {k for k, _ in refused})
    tokens = [a["call"]["output_tokens"] for a in answers.values()]
    print(f"{len(answers)} answers, {sum(tokens)} output tokens; refused {refused or 'none'}; missing {missing or 'none'}")


if __name__ == "__main__":
    main()
