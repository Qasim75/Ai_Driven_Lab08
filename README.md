# Lab 08: Research Brief Agent

**Goal:** Write a 5-sentence research brief on: unit testing

## Files

- `agent.py`: goal, system prompt and entry point.
- `agent_common.py`: model, memory and the three tools.
- `task1.py` to `task5.py`: the five graded tasks.

## Setup

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Put your API key in `.env`. Never submit `.env`. For Ollama, set `LAB08_PROVIDER=ollama` and `LAB08_MODEL` to a local model that supports tools.

## Run

```powershell
python task1.py
python task2.py
python task2.py --bad
python task3.py
python task4.py
python agent.py
python agent.py --goal "benefits of code review" --output second_brief.md
python agent.py --fail-tool --output failure_brief.md
```

## Memory

Short-term memory is the message list of the current run; only the last few messages and a short summary of earlier ones are sent, so the prompt stays small. Long-term memory is `memory.json`, which stores one fact per subtask so that a later run can reuse what an earlier run found.

## One problem and its fix

The step limit was checked only between subtasks and did not count planning or final-answer calls, so the agent could exceed it. A `Budget` class now counts every model call in the agent loop, and two calls are reserved for the brief and the completion check.
