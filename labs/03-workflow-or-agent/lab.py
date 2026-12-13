# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.14"]
# ///
"""AI Magic - Lab 3: Workflow or agent?

One task, solved twice:
  1. a WORKFLOW: your code decides the steps (a two-step prompt chain with a check in between)
  2. an AGENT: a 40-line loop where the model decides which tools to call, and when to stop
Then compare the answers, the number of model calls, the tokens and the time.

    uv run lab.py                 # Claude (needs ANTHROPIC_API_KEY)
    uv run lab.py --ollama        # free and local, needs Ollama + a tool-calling model
    uv run lab.py --only agent    # run just one of the two

Claude: claude-opus-5-5 at effort "medium". Cost: a few cents per run.
Ollama: `ollama pull qwen3:4b` first (or pass --model with another tool-calling model).
"""
import argparse, ast, csv, io, json, operator, os, sys, time, urllib.request

MODEL = "claude-opus-5-5"
EFFORT = "medium"
MAX_TURNS = 12

# A tiny shop, as three "files". The agent can only see them through its tools.
FILES = {
    "orders.csv": """order_id,customer_id,date,sku,qty,status
1001,C1,2026-02-27,MUG,2,shipped
1002,C2,2026-03-01,TEE,1,shipped
1003,C3,2026-03-03,HOOD,1,shipped
1004,C1,2026-03-07,TEE,3,shipped
1005,C2,2026-03-09,HOOD,2,cancelled
1006,C3,2026-03-14,MUG,4,shipped
1007,C2,2026-03-18,CAP,5,shipped
1008,C1,2026-03-22,CAP,1,shipped
1009,C3,2026-03-31,TEE,2,shipped
1010,C2,2026-04-01,HOOD,3,shipped
""",
    "prices.csv": "sku,price_gbp\nMUG,9.50\nTEE,18.00\nHOOD,42.00\nCAP,14.00\n",
    "customers.csv": "customer_id,name\nC1,Ada\nC2,Brook\nC3,Chidi\n",
}
TASK = ("Which customer spent the most in March 2026, not counting cancelled orders, "
        "and how much did they spend in pounds? Reply with the name and the amount.")


def truth() -> tuple[str, float]:
    """The right answer, worked out by plain code, so we can mark both runs."""
    price = {r["sku"]: float(r["price_gbp"]) for r in csv.DictReader(io.StringIO(FILES["prices.csv"]))}
    name = {r["customer_id"]: r["name"] for r in csv.DictReader(io.StringIO(FILES["customers.csv"]))}
    spent: dict[str, float] = {}
    for r in csv.DictReader(io.StringIO(FILES["orders.csv"])):
        if r["date"].startswith("2026-03") and r["status"] != "cancelled":
            spent[r["customer_id"]] = spent.get(r["customer_id"], 0) + int(r["qty"]) * price[r["sku"]]
    best = max(spent, key=spent.get)
    return name[best], spent[best]


# ---------- the agent's tools ----------
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def calc(expr: str) -> float:
    """Safe arithmetic: numbers and + - * / only (never eval() what a model sends you)."""
    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            return OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        raise ValueError("only numbers and + - * / are allowed")
    return ev(ast.parse(expr, mode="eval").body)


def run_tool(name: str, args: dict) -> str:
    try:
        if name == "list_files":
            return ", ".join(FILES)
        if name == "read_file":
            return FILES.get(args.get("name", ""), f"No file called {args.get('name')!r}.")
        if name == "calculate":
            return str(round(calc(args["expression"]), 2))
        return f"Unknown tool {name!r}."
    except Exception as e:  # a tool error goes back to the model as text, it does not crash the loop
        return f"Error: {e}"


TOOLS = [  # name, description, JSON Schema of the arguments
    ("list_files", "List the data files you can read.", {"type": "object", "properties": {}}),
    ("read_file", "Read one data file by name (as returned by list_files).",
     {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}),
    ("calculate", "Evaluate an arithmetic expression such as '3*18 + 1*14'. Use it for every sum.",
     {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}),
]
AGENT_SYSTEM = ("You answer questions about a small shop's data. Use the tools to look at the files and "
                "to do the arithmetic. When you know the answer, reply in one or two sentences.")


# ---------- backends: Claude and Ollama ----------
class Claude:
    def __init__(self):
        import anthropic
        self.client, self.calls, self.tokens = anthropic.Anthropic(), 0, 0

    def create(self, **kw):
        # fallbacks="default": if a safety classifier declines, the API re-runs the
        # request on a fallback model inside the same call.
        r = self.client.beta.messages.create(
            model=MODEL, max_tokens=16000, output_config={"effort": EFFORT},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
        self.calls += 1
        self.tokens += r.usage.input_tokens + r.usage.output_tokens
        if r.stop_reason == "refusal":
            raise RuntimeError("the model declined this request")
        return r

    def ask(self, system: str, prompt: str) -> str:
        r = self.create(system=system, messages=[{"role": "user", "content": prompt}])
        return "".join(b.text for b in r.content if b.type == "text").strip()

    def agent(self, task: str) -> str:
        """THE AGENT LOOP: call the model, run the tools it asks for, repeat until it stops asking."""
        tools = [{"name": n, "description": d, "input_schema": s} for n, d, s in TOOLS]
        messages = [{"role": "user", "content": task}]
        for turn in range(1, MAX_TURNS + 1):
            r = self.create(system=AGENT_SYSTEM, tools=tools, messages=messages)
            messages.append({"role": "assistant", "content": r.content})  # keep every block, thinking included
            if r.stop_reason != "tool_use":  # no more tool calls: the model has decided it is done
                return "".join(b.text for b in r.content if b.type == "text").strip()
            results = []
            for b in r.content:
                if b.type == "tool_use":
                    out = run_tool(b.name, b.input)
                    print(f"  turn {turn}: {b.name}({json.dumps(b.input)}) -> {out[:60]!r}")
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": out})
            messages.append({"role": "user", "content": results})  # all results in ONE user message
        return f"(stopped after {MAX_TURNS} turns without an answer)"


class Ollama:
    def __init__(self, model: str):
        self.model, self.calls, self.tokens = model, 0, 0
        self.host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

    def chat(self, messages: list, tools: list | None = None) -> dict:
        body = {"model": self.model, "messages": messages, "stream": False, "think": True}
        if tools:
            body["tools"] = tools
        req = urllib.request.Request(f"{self.host}/api/chat", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as resp:
            d = json.load(resp)
        self.calls += 1
        self.tokens += d.get("prompt_eval_count", 0) + d.get("eval_count", 0)
        return d.get("message", {})

    def ask(self, system: str, prompt: str) -> str:
        m = self.chat([{"role": "system", "content": system}, {"role": "user", "content": prompt}])
        return (m.get("content") or "").strip()

    def agent(self, task: str) -> str:
        """The same loop in Ollama's format: tool_calls out, role "tool" messages back."""
        tools = [{"type": "function", "function": {"name": n, "description": d, "parameters": s}}
                 for n, d, s in TOOLS]
        messages = [{"role": "system", "content": AGENT_SYSTEM}, {"role": "user", "content": task}]
        for turn in range(1, MAX_TURNS + 1):
            m = self.chat(messages, tools)
            messages.append(m)
            if not m.get("tool_calls"):
                return (m.get("content") or "").strip()
            for call in m["tool_calls"]:
                fn = call["function"]
                out = run_tool(fn["name"], fn.get("arguments") or {})
                print(f"  turn {turn}: {fn['name']}({json.dumps(fn.get('arguments'))}) -> {out[:60]!r}")
                messages.append({"role": "tool", "content": out, "tool_name": fn["name"]})
        return f"(stopped after {MAX_TURNS} turns without an answer)"


# ---------- the workflow: a fixed two-step prompt chain with a check in between ----------
def workflow(llm) -> str:
    data = "\n\n".join(f"--- {n} ---\n{t}" for n, t in FILES.items())  # code fetches the data, not the model
    step1 = llm.ask("You convert shop data to CSV. Output only CSV, no commentary, no code fences.",
                    f"{data}\n\nList every order dated in March 2026 whose status is not cancelled, as CSV "
                    "with the header customer_id,line_total_gbp where line_total_gbp = qty * price.")
    rows = [r for r in step1.strip().splitlines()[1:] if r.strip()]
    expected = sum(1 for r in csv.DictReader(io.StringIO(FILES["orders.csv"]))
                   if r["date"].startswith("2026-03") and r["status"] != "cancelled")
    gate = "ok" if len(rows) == expected else f"MISMATCH: got {len(rows)} rows, expected {expected}"
    print(f"  step 1 gave {len(rows)} order lines (gate check: {gate})")
    return llm.ask("You answer in one or two sentences.",
                   f"Customers:\n{FILES['customers.csv']}\nMarch order lines:\n{step1}\n\n{TASK}")


def mark(answer: str) -> str:
    name, amount = truth()
    ok = name.lower() in answer.lower() and (f"{amount:.2f}" in answer or f"{amount:g}" in answer)
    return "RIGHT" if ok else f"CHECK IT (the right answer is {name}, £{amount:.2f})"


def main() -> None:
    ap = argparse.ArgumentParser(description="AI Magic Lab 3: workflow or agent?")
    ap.add_argument("--ollama", action="store_true", help="run locally with Ollama instead of Claude")
    ap.add_argument("--model", default="qwen3:4b", help="Ollama model (default qwen3:4b)")
    ap.add_argument("--only", choices=["workflow", "agent"], help="run just one of the two")
    a = ap.parse_args()
    if not a.ollama and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("No ANTHROPIC_API_KEY set. Export one (console.anthropic.com), or run with --ollama.")
    print("Task:", TASK)
    rows = []
    for label, fn in (("WORKFLOW", workflow), ("AGENT", lambda llm: llm.agent(TASK))):
        if a.only and a.only != label.lower():
            continue
        llm = Ollama(a.model) if a.ollama else Claude()
        print(f"\n=== {label} ===")
        t0 = time.perf_counter()
        try:
            answer = fn(llm)
        except Exception as e:  # network, auth, model not pulled - say it plainly
            sys.exit(f"\nThe run failed: {type(e).__name__}: {e}")
        rows.append((label, llm.calls, llm.tokens, time.perf_counter() - t0, answer))
        print(f"  answer: {answer}\n  verdict: {mark(answer)}")
    print("\n            model calls   tokens (in+out)   seconds")
    for label, calls, tokens, secs, _ in rows:
        print(f"  {label:<9} {calls:>8}   {tokens:>15,}   {secs:>7.1f}")
    print("\nWhich one would you trust in production? Which one would you use for a task you cannot script?")


if __name__ == "__main__":
    main()
