# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.14"]
# ///
"""AI Magic - Lab 5: Run an open-weights reasoning model on your laptop.

Talks to Ollama on your own machine: streams a reasoning model's thinking and answer live,
then measures it (load time, prompt speed, generation speed in tokens per second), and runs
the same question again with thinking off so you can compare.

    uv run lab.py --list                     # what models you have locally, and how big they are
    uv run lab.py                            # qwen3:4b, thinking on, then off
    uv run lab.py --model deepseek-r1:1.5b   # a DeepSeek-R1 distilled model
    uv run lab.py --ask "your own question"
    uv run lab.py --claude                   # also ask Claude the same question (needs ANTHROPIC_API_KEY)

Needs Ollama (ollama.com) running, and the model pulled first: `ollama pull qwen3:4b`.
No API key and no cost, unless you add --claude (well under $0.05).
"""
import argparse, json, os, sys, time, urllib.error, urllib.request

MODEL = "claude-opus-5-5"  # only used with --claude
HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
QUESTION = ("A bat and a ball cost 1.10 pounds in total. The bat costs 1.00 pound more than the ball. "
            "How much does the ball cost? Answer in one short sentence.")
DIM, RESET = "\033[2m", "\033[0m"


def get(path: str) -> dict:
    with urllib.request.urlopen(f"{HOST}{path}", timeout=10) as r:
        return json.load(r)


def local_models() -> list[dict]:
    return get("/api/tags").get("models", [])


def stream_chat(model: str, question: str, think: bool) -> dict:
    """POST /api/chat with stream on: one JSON object per line, thinking first, then the answer."""
    body = {"model": model, "think": think, "stream": True, "messages": [{"role": "user", "content": question}]}
    req = urllib.request.Request(f"{HOST}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    thinking, answer, final, t0, first = [], [], {}, time.perf_counter(), None
    with urllib.request.urlopen(req, timeout=1800) as resp:
        for line in resp:
            if not line.strip():
                continue
            chunk = json.loads(line)
            m = chunk.get("message", {})
            if m.get("thinking"):
                if not thinking:
                    print(f"{DIM}[thinking]{RESET}")
                first = first or time.perf_counter()
                thinking.append(m["thinking"])
                print(f"{DIM}{m['thinking']}{RESET}", end="", flush=True)
            if m.get("content"):
                if not answer:
                    print("\n[answer]")
                first = first or time.perf_counter()
                answer.append(m["content"])
                print(m["content"], end="", flush=True)
            if chunk.get("done"):
                final = chunk
    print()
    ns = 1e9
    gen_s = final.get("eval_duration", 0) / ns
    pe_s = final.get("prompt_eval_duration", 0) / ns
    return {"think": think, "wall": time.perf_counter() - t0, "first_token": (first or t0) - t0,
            "load": final.get("load_duration", 0) / ns, "tokens": final.get("eval_count", 0),
            "tok_s": final.get("eval_count", 0) / gen_s if gen_s else 0.0,
            "prompt_tokens": final.get("prompt_eval_count", 0),
            "prompt_tok_s": final.get("prompt_eval_count", 0) / pe_s if pe_s else 0.0,
            "thinking_chars": len("".join(thinking)), "answer": "".join(answer).strip()}


def claude_run(question: str) -> dict:
    import anthropic
    client = anthropic.Anthropic()
    t0 = time.perf_counter()
    # Thinking is always on for Claude Opus 5.5; "summarized" returns a readable summary of it.
    # fallbacks="default": if a safety classifier declines, the API re-runs the request on a
    # fallback model inside the same call.
    r = client.beta.messages.create(
        model=MODEL, max_tokens=16000, messages=[{"role": "user", "content": question}],
        thinking={"type": "adaptive", "display": "summarized"}, output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    secs = time.perf_counter() - t0
    if r.stop_reason == "refusal":
        return {"answer": "(the model declined this request)", "secs": secs, "tokens": r.usage.output_tokens}
    return {"answer": "".join(b.text for b in r.content if b.type == "text").strip(), "secs": secs,
            "tokens": r.usage.output_tokens}


def main() -> None:
    ap = argparse.ArgumentParser(description="AI Magic Lab 5: an open-weights reasoning model on your laptop")
    ap.add_argument("--model", default="qwen3:4b", help="Ollama model (default qwen3:4b)")
    ap.add_argument("--ask", help="your own question")
    ap.add_argument("--list", action="store_true", help="list the models you have locally and stop")
    ap.add_argument("--no-compare", action="store_true", help="skip the second run with thinking off")
    ap.add_argument("--claude", action="store_true", help="also ask Claude the same question")
    a = ap.parse_args()
    try:
        version = get("/api/version").get("version", "?")
        models = local_models()
    except (urllib.error.URLError, OSError) as e:
        sys.exit(f"Cannot reach Ollama at {HOST} ({e}). Install it from ollama.com and make sure it is running.")
    print(f"Ollama {version} at {HOST}, {len(models)} model(s) on this machine.")
    if a.list:
        for m in models:
            d = m.get("details", {})
            print(f"  {m['name']:<28} {d.get('parameter_size', '?'):>7} params  {d.get('quantization_level', '?'):<8}"
                  f" {m.get('size', 0) / 1e9:5.1f} GB on disk")
        return
    names = {m["name"] for m in models} | {m["name"].removesuffix(":latest") for m in models}
    if a.model not in names:
        sys.exit(f"Model {a.model!r} is not on this machine yet. Run:  ollama pull {a.model}")
    if a.claude and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("--claude needs ANTHROPIC_API_KEY (console.anthropic.com).")
    q = a.ask or QUESTION
    print("Question:", q)
    runs = []
    try:
        for think in ([True] if a.no_compare else [True, False]):
            print(f"\n=== {a.model}, thinking {'ON' if think else 'OFF'} ===")
            runs.append(stream_chat(a.model, q, think))
        claude = claude_run(q) if a.claude else None
    except Exception as e:  # model failed to load, out of memory, network - say it plainly
        sys.exit(f"\nThe run failed: {type(e).__name__}: {e}")
    print("\n             wall s   first token s   load s   output tokens   tokens/s   prompt tokens/s")
    for r in runs:
        print(f"  think {'on ' if r['think'] else 'off'}  {r['wall']:>7.1f}   {r['first_token']:>13.1f}   {r['load']:>6.1f}"
              f"   {r['tokens']:>13,}   {r['tok_s']:>8.1f}   {r['prompt_tok_s']:>15.1f}")
    if claude:
        print(f"\n=== Claude ({MODEL}) ===  {claude['secs']:.1f}s, {claude['tokens']} output tokens\n{claude['answer']}")
    print(f"\nThe {a.model} runs never left your machine. Is the local answer right? Was it fast enough to use?")


if __name__ == "__main__":
    main()
