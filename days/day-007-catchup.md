# Day 7 🕰️ Catch-up - Claude learns to use a computer

<p align="center"><img src="../assets/cards/day-007-catchup.png" width="820" alt="Day 7: Claude learns to use a computer"></p>

**Date:** 2026-11-29 · **Level:** Beginner · **Theme:** Computer use

**Source:** [Introducing computer use, a new Claude 3.5 Sonnet, and Claude 3.5 Haiku](https://www.anthropic.com/news/3-5-models-and-computer-use) - Anthropic, 22 Oct 2024 · 🕰️ Catch-up: what I missed in October 2024

> 🧒 **Like I'm 5:** Like teaching a friend to use your laptop by letting them look at the screen and move the mouse themselves.

## ⏱️ Where it is said

- [§ Teaching Claude to navigate computers, responsibly](https://www.anthropic.com/news/3-5-models-and-computer-use) - Scores, limits (scrolling, dragging, zooming) and the safety classifiers

## 📚 The lesson

- Developers could direct Claude to use computers "by looking at a screen, moving a cursor, clicking buttons, and typing text" (§ Introduction).
- Anthropic called Claude 3.5 Sonnet the first frontier AI model to offer computer use in public beta, and "at times cumbersome and error-prone" (§ Introduction).
- On OSWorld it scored 14.9% screenshot-only, against 7.8% for the next-best system, and 22.0% with more steps (§ Teaching Claude to navigate computers, responsibly).
- Scrolling, dragging and zooming were still hard, and Anthropic advised starting with low-risk tasks (§ Teaching Claude to navigate computers, responsibly).
- New classifiers were built to spot computer use being used for harm such as spam, misinformation or fraud (§ Teaching Claude to navigate computers, responsibly).

**Why it matters:** Every browser agent, coding agent and "agent with its own computer" of 2025 starts here: a model that acts through the same screen, mouse and keyboard you use, instead of a special API for each app.

**🕰️ Where it is now (2026):** one `computer_toolset_20260801` entry in a Claude API request gives the model 17 computer tools (screenshot, click, type, zoom and more), with no beta header. ([source](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool))

**Try it yourself:** Watch yourself do one small task on your computer, such as renaming a file, and count the looks, moves, clicks and keystrokes. That list is what a computer-use agent has to plan.

## 🔤 Words, explained simply

| Term | Like I'm 5 |
|---|---|
| Computer use | An AI controlling a computer through screenshots, mouse moves and key presses, like a person would. |
| OSWorld | A test of how well an AI can finish real tasks on a real computer desktop. |

<sub>🤝 <b>AI collaboration:</b> researched, drafted and illustrated with Claude Code; reviewed, edited and approved by me before publishing - see <a href="../README.md#-ai-collaboration">AI Collaboration</a>.</sub>
