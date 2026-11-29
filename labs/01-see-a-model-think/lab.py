# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.14"]
# ///
"""AI Magic - Lab 1: See a model think.

Ask the same puzzle twice: once with thinking OFF, once with thinking ON.
Then compare the answer, the time taken and the tokens used, and read
a summary of what the model thought about before it answered.

    uv run lab.py                      # Claude (needs ANTHROPIC_API_KEY)
    uv run lab.py --ollama             # free and local, needs Ollama + a thinking model
    uv run lab.py --puzzle 2           # pick one of the built-in puzzles (1-3)
    uv run lab.py --ask "your own question"

Claude: uses claude-sonnet-5-5, because it is a current model where thinking can
really be switched off ({"type": "between_tools"}). On Claude Opus 5.5 thinking is
always on and you can only turn its effort down. Cost: well under $0.05 per run.
Ollama: `ollama pull qwen3:4b` first (or pass --model with another thinking model).
"""
import argparse, json, os, sys, time, urllib.request

PUZZLES = {
    1: "A shop sells pens in packs of 3 for 2 pounds and packs of 5 for 3 pounds. "
       "What is the cheapest way to buy exactly 14 pens, and what does it cost?",
    2: "I have two coins that add up to 30 pence. One of them is not a 20p coin. "
       "What are the two coins? (UK coins: 1p, 2p, 5p, 10p, 20p, 50p.)",
    3: "Count the letter r in this sentence exactly: "
       "'The rarer berry from the raspberry farm ran out by early afternoon.'",
}
SYSTEM = "Answer in at most three sentences. End with the final answer on its own line."
CLAUDE_MODEL = "claude-sonnet-5-5"


def claude_run(question: str, think: bool) -> dict:
    import anthropic

    client = anthropic.Anthropic()
    kw = dict(model=CLAUDE_MODEL, max_tokens=16000, system=SYSTEM,
              messages=[{"role": "user", "content": question}],
              output_config={"effort": "high"})
    t0 = time.perf_counter()
    if think:
        # Thinking ON: adaptive thinking, with a readable summary of it returned.
        # fallbacks="default": if a safety classifier declines, the API re-runs the
        # request on a fallback model inside the same call.
        r = client.beta.messages.create(
            **kw, thinking={"type": "adaptive", "display": "summarized"},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    else:
        # Thinking OFF on Sonnet 5.5 ("disabled" is rejected with a 400 on this model).
        r = client.messages.create(**kw, thinking={"type": "between_tools"})
    secs = time.perf_counter() - t0
    if r.stop_reason == "refusal":
        return {"answer": "(the model declined this request)", "thinking": "", "secs": secs,
                "out_tokens": r.usage.output_tokens, "model": r.model}
    answer = "".join(b.text for b in r.content if b.type == "text").strip()
    thinking = "\n".join(b.thinking for b in r.content if b.type == "thinking" and b.thinking).strip()
    return {"answer": answer, "thinking": thinking, "secs": secs,
            "out_tokens": r.usage.output_tokens, "model": r.model}


def ollama_run(question: str, think: bool, model: str) -> dict:
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    body = {"model": model, "stream": False, "think": think,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]}
    req = urllib.request.Request(f"{host}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=600) as resp:
        d = json.load(resp)
    secs = time.perf_counter() - t0
    m = d.get("message", {})
    return {"answer": (m.get("content") or "").strip(), "thinking": (m.get("thinking") or "").strip(),
            "secs": secs, "out_tokens": d.get("eval_count", 0), "model": model}


def show(label: str, r: dict) -> None:
    print(f"\n=== {label} ===  ({r['model']}, {r['secs']:.1f}s, {r['out_tokens']} output tokens)")
    if r["thinking"]:
        t = r["thinking"]
        print("\n[what it thought about]\n" + (t if len(t) < 1500 else t[:1500] + " ..."))
    print("\n[answer]\n" + r["answer"])


def main() -> None:
    ap = argparse.ArgumentParser(description="AI Magic Lab 1: see a model think")
    ap.add_argument("--puzzle", type=int, choices=sorted(PUZZLES), default=1)
    ap.add_argument("--ask", help="your own question instead of a built-in puzzle")
    ap.add_argument("--ollama", action="store_true", help="run locally with Ollama instead of Claude")
    ap.add_argument("--model", default="qwen3:4b", help="Ollama model (default qwen3:4b)")
    a = ap.parse_args()
    q = a.ask or PUZZLES[a.puzzle]
    if not a.ollama and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("No ANTHROPIC_API_KEY set. Export one (console.anthropic.com), or run with --ollama.")
    run = (lambda t: ollama_run(q, t, a.model)) if a.ollama else (lambda t: claude_run(q, t))
    print("Question:", q)
    try:
        off, on = run(False), run(True)
    except Exception as e:  # network, auth, model not pulled - say it plainly
        sys.exit(f"\nThe run failed: {type(e).__name__}: {e}")
    show("THINKING OFF", off)
    show("THINKING ON", on)
    print(f"\nThinking cost {on['secs'] - off['secs']:+.1f}s and {on['out_tokens'] - off['out_tokens']:+d} output tokens.")
    print("Same answer? Which one is right? Write down what you saw: that is the lab.")


if __name__ == "__main__":
    main()
