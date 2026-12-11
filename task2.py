import json
import re
import sys

from agent_common import GOAL, get_llm, text_of


def parse_plan(raw):
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
    data = json.loads(cleaned)
    if not isinstance(data, list) or not 3 <= len(data) <= 5:
        raise ValueError("plan must be a list of 3 to 5 items")
    for item in data:
        if not isinstance(item, dict) or not str(item.get("description", "")).strip():
            raise ValueError("every item needs a non-empty description")
    return [{"id": number, "description": item["description"]} for number, item in enumerate(data, 1)]


def decompose(goal, ask=None, break_prompt=False):
    if ask is None:
        llm = get_llm()
        ask = llm.invoke
    prompt = f'Return JSON only as [{{"id": 1, "description": "..."}}]. Create 3-5 ordered subtasks for: {goal}'
    if break_prompt:
        prompt = f"Reply with one plain English sentence, no JSON, about: {goal}"
    for attempt in (1, 2):
        raw = text_of(ask(prompt))
        try:
            return parse_plan(raw)
        except ValueError as error:
            print(f"Invalid plan on attempt {attempt}: {error}")
            if attempt == 2:
                raise
            prompt = (
                "Return ONLY a valid JSON array, no markdown. Exactly 3 objects, each with an "
                f'integer "id" and a non-empty "description". Goal: {goal}'
            )


if __name__ == "__main__":
    for item in decompose(GOAL, break_prompt="--bad" in sys.argv):
        print(f"{item['id']}. {item['description']}")
