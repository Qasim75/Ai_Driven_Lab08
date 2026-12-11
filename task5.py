import argparse
import json
import re
from datetime import datetime

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from agent_common import (
    BASE_DIR, GOAL, SYSTEM_PROMPT, TOOLS, get_llm, load_memory, save_memory, text_of,
)
from task2 import decompose
from task4 import build_context

MAX_STEPS = 15
FINAL_STEPS = 2
LOG_FILE = BASE_DIR / "agent_log.txt"


def log(line):
    entry = f"{datetime.now().isoformat(timespec='seconds')} {line}"
    print(entry)
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(entry + "\n")


class Budget:
    def __init__(self, limit):
        self.limit = limit
        self.used = 0

    def invoke(self, model, prompt):
        if self.used >= self.limit:
            raise RuntimeError("step limit reached")
        self.used += 1
        return model.invoke(prompt)


def run_subtask(goal, subtask, model, budget, memory, history):
    messages = [
        SystemMessage(SYSTEM_PROMPT),
        HumanMessage(
            f"Current goal: {goal}\nLong-term memory: {memory[-3:]}\n{build_context(history)}\n"
            f"Subtask: {subtask['description']}\n"
            "Call search_notes first. Do not write files; the final brief is saved later."
        ),
    ]
    response = budget.invoke(model, messages)
    if not response.tool_calls:
        response = AIMessage(
            content="",
            tool_calls=[{"name": "search_notes", "args": {"query": goal}, "id": f"auto_{subtask['id']}"}],
        )
    messages.append(response)
    for call in response.tool_calls:
        result = TOOLS[call["name"]].invoke(call["args"])
        log(f"SUBTASK={subtask['id']} TOOL={call['name']} RESULT_LENGTH={len(result)}")
        messages.append(ToolMessage(content=result, tool_call_id=call["id"]))
    messages.append(HumanMessage("Now answer the subtask in one or two sentences with the single most useful fact."))
    return text_of(budget.invoke(model, messages))


def check_completion(goal, brief, llm, budget):
    raw = text_of(budget.invoke(
        llm,
        f"Goal: {goal}\nBrief: {brief}\n"
        'Is the goal complete? Reply with JSON only: {"complete": true, "reason": "short reason"}',
    ))
    try:
        data = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", raw))
        return data["complete"] is True, str(data.get("reason", ""))
    except (ValueError, KeyError, TypeError):
        return False, "completion check returned invalid JSON"


def run(goal=GOAL, output_name="brief.md"):
    log(f"START goal={goal!r} max_steps={MAX_STEPS}")
    budget = Budget(MAX_STEPS)
    try:
        llm = get_llm()
        model = llm.bind_tools(list(TOOLS.values()))
        memory = load_memory()
        log(f"MEMORY_LOADED facts={len(memory)}")
        plan = decompose(goal, ask=lambda prompt: budget.invoke(llm, prompt))
        for item in plan:
            log(f"PLAN {item['id']}. {item['description']}")
        notes = []
        history = []
        for subtask in plan:
            if budget.used + 2 > MAX_STEPS - FINAL_STEPS:
                log("STOP step limit reached")
                break
            fact = run_subtask(goal, subtask, model, budget, memory, history)
            notes.append(fact)
            history.append(AIMessage(fact))
            memory.append({"goal": goal, "subtask": subtask["description"], "fact": fact})
            save_memory(memory)
            log(f"DONE subtask={subtask['id']} steps={budget.used}")
        brief = text_of(budget.invoke(
            llm,
            f"Write a five-sentence Markdown research brief for: {goal}\nUse only these notes: {notes}",
        ))
        complete, reason = check_completion(goal, brief, llm, budget)
        complete = complete and len(notes) == len(plan)
        log(f"COMPLETION_CHECK complete={complete} reason={reason}")
        log(TOOLS["write_file"].invoke({"path": output_name, "text": brief}))
        log(f"FINISH status={'success' if complete else 'incomplete'} steps={budget.used}")
        return brief
    except Exception as error:
        log(f"ERROR {type(error).__name__}: {error}")
        log(f"FINISH status=failed steps={budget.used}")
        return f"Agent stopped safely: {error}"


@tool("search_notes", description="Return short research notes about the query.")
def broken_search_notes(query: str) -> str:
    raise RuntimeError("intentional tool failure")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--goal", default=GOAL)
    parser.add_argument("--output", default="brief.md")
    parser.add_argument("--fail-tool", action="store_true")
    args = parser.parse_args()
    if args.fail_tool:
        TOOLS["search_notes"] = broken_search_notes
    print("\n" + run(args.goal, args.output))


if __name__ == "__main__":
    main()
