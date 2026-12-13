# Lab 3 - Workflow or agent? 🧪

<p align="center"><img src="../../assets/cards/lab-03.png" width="720" alt="AI Magic Lab 3 card: a prompt chain versus an agent loop on the same task"/></p>

**🧒 Like I'm 5:** A workflow is a recipe card you follow step by step. An agent is a cook you hand the kitchen to and say "make dinner".

**Time:** about 25 minutes. **Cost:** a few cents with Claude, free with Ollama. **Level:** Beginner.

## Why

On 19 December 2024 Anthropic published [Building effective agents](https://www.anthropic.com/research/building-effective-agents),
the most-quoted agent design guide of the period. Its key line is a distinction: *workflows* are "systems where LLMs and tools
are orchestrated through predefined code paths", while *agents* are "systems where LLMs dynamically direct their own processes
and tool usage". Its advice: find "the simplest solution possible, and only increasing complexity when needed", because
"agentic systems often trade latency and cost for better task performance". This lab puts both on the same small task so you can see that trade for yourself.

## Run it

You need [uv](https://docs.astral.sh/uv/). The script declares its own dependency, so there is nothing to install.

```bash
# with Claude: get a key at console.anthropic.com
export ANTHROPIC_API_KEY=...
uv run lab.py                  # workflow, then agent
uv run lab.py --only agent     # just the agent

# free and local, with Ollama (ollama.com)
ollama pull qwen3:4b
uv run lab.py --ollama
```

The task: three tiny CSV "files" for a shop (orders, prices, customers), and one question: who spent the most in March 2026,
not counting cancelled orders? The data has two traps: a cancelled order that would change the winner, and an order dated 1 April.

- **The workflow** is a two-step *prompt chain*. Your code hands the model all the data, step 1 turns March orders into line
  totals, a plain-code *gate* checks that the right number of lines came back, and step 2 writes the answer.
- **The agent** gets three tools (`list_files`, `read_file`, `calculate`) and a loop of about 20 lines (`Claude.agent` in
  `lab.py`): call the model, run whatever tools it asks for, send the results back, stop when it stops asking.

At the end the script marks both answers against the right one (worked out by plain code) and prints a table of model calls, tokens and seconds.

## What to look for

1. **Count the calls.** The workflow always makes 2. The agent decides for itself: watch the `turn N:` lines to see what it chose to look at, and in what order.
2. **Compare the tokens.** Every agent turn re-sends the whole conversation so far, so tokens grow with each turn. That is the cost the guide warns about.
3. **Who is in control?** In the workflow, your code fetched the data and checked the middle step. In the agent, the model picked every step. Which would you rather debug at 2am?
4. **Break the gate.** Change `expected` in `workflow()` and watch the check fail. A workflow can verify each step in code; an agent can only be checked at the end.
5. **The calculator refuses anything but arithmetic.** `calc()` parses the expression itself instead of calling `eval()`. A tool must never trust what a model sends it.
6. **Make the task open-ended.** Ask a question the chain was not written for (edit `TASK`). The agent adapts; the workflow cannot, because its steps are fixed.

## What changed by 2026

The loop in this lab is the "manual" agent loop, written out so you can read every line. The Anthropic Python SDK now ships a
[tool runner](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-runner) (`client.beta.messages.tool_runner`) that
runs the same loop for you from decorated Python functions. Two details here are 2026-specific: Claude Opus 5.5 no longer
accepts a forced `tool_choice` (so the model is free to answer without a tool), and its thinking blocks come back inside
`r.content`, which is why the loop appends the whole content, not just the text.

## Read more

- [Anthropic: Building effective agents](https://www.anthropic.com/research/building-effective-agents) (December 2024)
- [Claude docs: tool use overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)
- [Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling)

<details>
<summary><b>Answer (spoiler)</b></summary>

**Chidi, £116.00** (hoodie £42 + four mugs £38 + two T-shirts £36). Counting the cancelled order would make Brook the winner
with £172, and counting the 1 April order would push Brook higher still.

</details>

<sub>🤝 <b>AI collaboration:</b> lab script and page written with Claude Code; reviewed, edited and approved by me before publishing - see <a href="../../README.md#-ai-collaboration">AI Collaboration</a>.</sub>
