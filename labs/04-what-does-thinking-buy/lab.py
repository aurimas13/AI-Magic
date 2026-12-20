# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.14", "matplotlib>=3.8"]
# ///
"""AI Magic - Lab 4: What does thinking buy?

Eight puzzles with exact answers (worked out by plain Python), each asked at three effort
levels. The script marks every answer, counts the output tokens and draws one chart:
accuracy against tokens spent, one point per effort level.

    uv run lab.py                           # Claude at effort low, medium, high (needs ANTHROPIC_API_KEY)
    uv run lab.py --levels low,high,max     # pick your own levels (low medium high xhigh max)
    uv run lab.py --ollama                  # free and local: thinking off vs on (qwen3:4b)
    uv run lab.py --ollama --model gpt-oss:20b --levels low,medium,high
    uv run lab.py --plot results.json       # redraw the chart from a saved run, no model needed

Claude: claude-opus-5-5. 24 calls at the default levels; the script prints what the run cost.
"""
import argparse, datetime, json, os, re, sys, time, urllib.request

MODEL = "claude-opus-5-5"
PRICE_IN, PRICE_OUT = 4 / 1e6, 20 / 1e6  # Claude Opus 5.5, US$ per token (platform.claude.com/docs/en/about-claude/pricing)
SYSTEM = "Solve the problem. Keep any explanation short. The last line must be: ANSWER: <integer>"


def coins(total: int, parts=(1, 2, 5, 10, 20, 50)) -> int:
    ways = [1] + [0] * total
    for c in parts:
        for v in range(c, total + 1):
            ways[v] += ways[v - c]
    return ways[total]


def primes(n: int) -> list[int]:
    out, k = [], 2
    while len(out) < n:
        if all(k % p for p in out if p * p <= k):
            out.append(k)
        k += 1
    return out


SENTENCE = "Seventeen eager engineers needed eleven weeks to rebuild the steel bridge between the two streets."
# (question, exact answer computed here, so nobody has to trust a model to mark another model)
PUZZLES = [
    ("A train leaves at 09:47 and arrives at 14:18 the same day. How many minutes is the journey?",
     (14 * 60 + 18) - (9 * 60 + 47)),
    ("How many whole numbers from 1 to 1000 are divisible by 3 or by 5, but not by 15?",
     sum(1 for k in range(1, 1001) if (k % 3 == 0 or k % 5 == 0) and k % 15)),
    ("What is the sum of the digits of 2 to the power 50?", sum(map(int, str(2 ** 50)))),
    (f"How many times does the letter e (upper or lower case) appear in this sentence: '{SENTENCE}'",
     SENTENCE.lower().count("e")),
    ("How many different ways can you make 50p from 1p, 2p, 5p, 10p, 20p and 50p coins? "
     "(Order does not matter.)", coins(50)),
    ("Multiply the 20th prime number by the 10th prime number. What do you get?",
     primes(20)[19] * primes(10)[9]),
    ("How many months between January 2001 and December 2010 (inclusive) began on a Sunday?",
     sum(1 for y in range(2001, 2011) for m in range(1, 13) if datetime.date(y, m, 1).weekday() == 6)),
    ("How many of the whole numbers from 1 to 500 contain the digit 7 at least once?",
     sum(1 for k in range(1, 501) if "7" in str(k))),
]


def claude_ask(client, q: str, effort: str) -> tuple[str, int]:
    # Thinking is always on for Claude Opus 5.5: effort is the only dial (default "medium").
    # fallbacks="default": if a safety classifier declines, the API re-runs the request on a
    # fallback model inside the same call.
    r = client.beta.messages.create(
        model=MODEL, max_tokens=16000, system=SYSTEM, messages=[{"role": "user", "content": q}],
        output_config={"effort": effort}, betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    if r.stop_reason == "refusal":
        return "(declined)", r.usage.output_tokens
    text = "".join(b.text for b in r.content if b.type == "text")
    claude_ask.cost += r.usage.input_tokens * PRICE_IN + r.usage.output_tokens * PRICE_OUT
    return text, r.usage.output_tokens


claude_ask.cost = 0.0


def ollama_ask(model: str, q: str, think) -> tuple[str, int]:
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    body = {"model": model, "stream": False, "think": think,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q}]}
    req = urllib.request.Request(f"{host}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as resp:
        d = json.load(resp)
    return d.get("message", {}).get("content") or "", d.get("eval_count", 0)  # eval_count includes thinking tokens


def parse(text: str):
    hits = re.findall(r"ANSWER:\s*\**\s*(-?[\d,]+)", text)
    return int(hits[-1].replace(",", "")) if hits else None


def plot(results: dict, path: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker
    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    xs = [r["mean_tokens"] for r in results["levels"]]
    ys = [100 * r["correct"] / r["total"] for r in results["levels"]]
    ax.plot(xs, ys, "-o", color="#006A44", lw=2, ms=9)
    for r, x, y in zip(results["levels"], xs, ys):
        name = {True: "think on", False: "think off"}.get(r["level"], r["level"])
        ax.annotate(str(name), (x, y), textcoords="offset points", xytext=(0, -20), ha="center", fontsize=11)
    ax.set_xscale("log")
    ax.margins(x=0.15)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel("output tokens per question (mean, log scale)")
    ax.set_ylabel("puzzles right (%)")
    ax.set_ylim(-5, 105)
    ax.set_title(f"What does thinking buy?  {results['model']}", loc="left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    print(f"Chart saved to {path}")


def main() -> None:
    ap = argparse.ArgumentParser(description="AI Magic Lab 4: what does thinking buy?")
    ap.add_argument("--levels", help="comma-separated effort levels (Claude default low,medium,high; Ollama default false,true)")
    ap.add_argument("--ollama", action="store_true", help="run locally with Ollama instead of Claude")
    ap.add_argument("--model", default="qwen3:4b", help="Ollama model (default qwen3:4b)")
    ap.add_argument("--plot", metavar="RESULTS_JSON", help="only redraw the chart from a saved results file")
    ap.add_argument("--out", default="effort_chart.png", help="where to save the chart")
    a = ap.parse_args()
    if a.plot:
        return plot(json.load(open(a.plot)), a.out)
    if not a.ollama and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("No ANTHROPIC_API_KEY set. Export one (console.anthropic.com), or run with --ollama.")
    raw = (a.levels or ("false,true" if a.ollama else "low,medium,high")).split(",")
    levels = [{"true": True, "false": False}.get(x.strip().lower(), x.strip()) for x in raw]
    if not a.ollama:
        import anthropic
        client = anthropic.Anthropic()
        bad = [x for x in levels if x not in ("low", "medium", "high", "xhigh", "max")]
        if bad:
            sys.exit(f"Unknown effort level(s) {bad}: use low, medium, high, xhigh or max.")
    ask = (lambda q, lv: ollama_ask(a.model, q, lv)) if a.ollama else (lambda q, lv: claude_ask(client, q, lv))
    results = {"model": a.model if a.ollama else MODEL, "levels": []}
    for lv in levels:
        print(f"\n=== {'think' if a.ollama else 'effort'} = {lv} ===")
        right = toks = 0
        t0 = time.perf_counter()
        for i, (q, truth) in enumerate(PUZZLES, 1):
            try:
                text, n = ask(q, lv)
            except Exception as e:  # network, auth, model not pulled - say it plainly
                sys.exit(f"\nThe run failed: {type(e).__name__}: {e}")
            got = parse(text)
            right += got == truth
            toks += n
            print(f"  {i}. {'RIGHT' if got == truth else 'wrong'}  got {got}, expected {truth}  ({n} tokens)")
        results["levels"].append({"level": lv, "correct": right, "total": len(PUZZLES),
                                  "mean_tokens": toks / len(PUZZLES), "secs": time.perf_counter() - t0})
    print("\n  level      right   tokens/question   seconds")
    for r in results["levels"]:
        print(f"  {str(r['level']):<9} {r['correct']:>2}/{r['total']}   {r['mean_tokens']:>15,.0f}   {r['secs']:>7.1f}")
    if not a.ollama:
        print(f"\nThis run cost about ${claude_ask.cost:.2f}.")
    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)
    plot(results, a.out)
    print("Where does the line go flat? That is the point where more thinking stops paying.")


if __name__ == "__main__":
    main()
