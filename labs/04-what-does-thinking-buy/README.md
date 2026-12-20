# Lab 4 - What does thinking buy? 🧪

<p align="center"><img src="../../assets/cards/lab-04.png" width="720" alt="AI Magic Lab 4 card: accuracy against tokens at three effort levels"/></p>

**🧒 Like I'm 5:** Like giving yourself one minute, five minutes or half an hour for the same homework, then checking which answers came out right.

**Time:** about 30 minutes. **Cost:** an estimate of a dollar or less with Claude (24 calls), free with Ollama. The script prints the real cost. **Level:** Beginner.

## Why

On 20 December 2024 the ARC Prize team [reported](https://arcprize.org/blog/oai-o3-pub-breakthrough) that OpenAI's o3 scored
75.7% on the ARC-AGI-1 semi-private set at about $26 per task, and 87.5% when it was allowed roughly 172 times as much compute,
at about $4,560 per task. The same model got better by spending far more on thinking. That is the trade this lab measures on
your own screen: how many more puzzles does extra thinking get right, and how many tokens does each extra one cost?

## Run it

You need [uv](https://docs.astral.sh/uv/). The script declares its own dependencies (the Anthropic SDK and matplotlib).

```bash
# with Claude: get a key at console.anthropic.com
export ANTHROPIC_API_KEY=...
uv run lab.py                          # effort low, medium, high
uv run lab.py --levels low,high,max    # your own choice of levels

# free and local, with Ollama (ollama.com)
ollama pull qwen3:4b
uv run lab.py --ollama                 # thinking off vs on
ollama pull gpt-oss:20b                # optional, about 14 GB: a model with named levels
uv run lab.py --ollama --model gpt-oss:20b --levels low,medium,high

uv run lab.py --plot results.json      # redraw the chart later, no model needed
```

Eight puzzles (a train timetable, coin combinations, letter counting, primes, calendar maths) each have an exact answer that
plain Python works out, so no model marks another model. Each puzzle is asked once per level. The script prints every verdict,
a summary table, the cost of a Claude run, and saves `effort_chart.png` (accuracy against mean output tokens, log scale) and `results.json`.

## What to look for

1. **Where does the line go flat?** If `medium` and `high` both get 8/8, the extra tokens at `high` bought nothing on these puzzles.
2. **Which puzzles fail at low effort?** Letter counting and coin combinations are the usual suspects: they need careful step-by-step work.
3. **Tokens grow faster than accuracy.** The x axis is a log scale for a reason. Compare the jump in tokens from one level to the next with the jump in right answers.
4. **One run is a small sample.** Run it twice. If a level gets 7/8 once and 8/8 the next time, that difference is noise, not a result.
5. **Make it harder.** Add your own puzzle to `PUZZLES`, with its answer computed in Python, and see whether the higher levels start to pull ahead.

## What changed by 2026

In 2024 you picked a reasoning model, or set a thinking budget in tokens. On current Claude models thinking is adaptive and you
steer it with one [effort](https://platform.claude.com/docs/en/build-with-claude/effort) setting, `low` to `max`. On Claude Opus 5.5
thinking cannot be switched off at all and the default effort is `medium`, so this lab sets it explicitly on every call. Ollama's
`think` field does the same job locally: `true` or `false` for most models, named levels such as `low`, `medium` and `high` for
the models that support them (ask `/api/show` which ones a model has).

## Read more

- [ARC Prize: OpenAI o3 breakthrough high score on ARC-AGI-Pub](https://arcprize.org/blog/oai-o3-pub-breakthrough) (December 2024)
- [Claude docs: effort](https://platform.claude.com/docs/en/build-with-claude/effort)
- [Ollama docs: thinking](https://docs.ollama.com/capabilities/thinking)

<details>
<summary><b>Answers (spoilers)</b></summary>

1. **271** minutes. 2. **401**. 3. **76**. 4. **28**. 5. **451** ways. 6. 71 x 29 = **2059**. 7. **17** months. 8. **95** numbers.

</details>

<sub>🤝 <b>AI collaboration:</b> lab script and page written with Claude Code; reviewed, edited and approved by me before publishing - see <a href="../../README.md#-ai-collaboration">AI Collaboration</a>.</sub>
