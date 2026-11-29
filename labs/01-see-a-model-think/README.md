# Lab 1 - See a model think 🧪

<p align="center"><img src="../../assets/cards/lab-01.png" width="720" alt="AI Magic Lab 1 card: thinking off versus thinking on"/></p>

**🧒 Like I'm 5:** Like asking a friend a riddle twice: once they must shout the first answer, once they may count on their fingers first.

**Time:** about 15 minutes. **Cost:** a few cents with Claude, free with Ollama. **Level:** Beginner.

## Why

Reasoning models were the biggest change of the 14 months from October 2024: OpenAI's o1 (December 2024),
DeepSeek-R1 (January 2025), Claude 3.7 Sonnet's extended thinking (February 2025). A model that "thinks"
writes out working before it answers. This lab shows you what that buys and what it costs, on your own screen.

## Run it

You need [uv](https://docs.astral.sh/uv/). The script declares its own dependency, so there is nothing to install.

```bash
# with Claude: get a key at console.anthropic.com
export ANTHROPIC_API_KEY=...
uv run lab.py                 # puzzle 1
uv run lab.py --puzzle 3      # the letter-counting one
uv run lab.py --ask "your own question"

# free and local, with Ollama (ollama.com)
ollama pull qwen3:4b
uv run lab.py --ollama
```

The script asks the same question twice and prints, for each run, the time taken, the output tokens,
a summary of what the model thought about (thinking on only) and the answer.

## What to look for

1. **Did both runs get it right?** Puzzles 2 and 3 are built to trip up a fast first answer.
2. **What did thinking cost?** Compare the seconds and the output tokens. You pay for thinking tokens even when you only read a summary of them.
3. **Read the thinking.** Does it check its own work? Does it try an answer, notice a problem and change course?
4. **Ask something simple** (`--ask "What is the capital of France?"`). A good thinking model spends very little on easy questions.

## What changed by 2026

On Claude you no longer set a thinking budget by hand: thinking is *adaptive*, the model decides how much
to think, and you steer it with an effort level (`low` to `max`). On some current models, such as
Claude Opus 5.5, thinking cannot be switched off at all, only turned down. That is why this lab uses
Claude Sonnet 5.5, where `{"type": "between_tools"}` really does switch it off. Ollama's `think` flag does
the same for local models such as Qwen3.

## Read more

- [OpenAI: Learning to reason with LLMs](https://openai.com/index/learning-to-reason-with-llms/) (o1, September 2024)
- [DeepSeek-R1 paper](https://arxiv.org/abs/2501.12948) (January 2025)
- [Anthropic: Claude 3.7 Sonnet and extended thinking](https://www.anthropic.com/news/claude-3-7-sonnet) (February 2025)

<details>
<summary><b>Answers (spoilers)</b></summary>

1. Three packs of 3 and one pack of 5 = 14 pens for **£9** (the only way to make exactly 14).
2. **20p and 10p**: the coin that is not a 20p is the 10p.
3. **13** letters r.

</details>

<sub>🤝 <b>AI collaboration:</b> lab script and page written with Claude Code; reviewed, edited and approved by me before publishing - see <a href="../../README.md#-ai-collaboration">AI Collaboration</a>.</sub>
