import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool

from agent import GOAL, SYSTEM_PROMPT

BASE_DIR = Path(__file__).resolve().parent
MEMORY_FILE = BASE_DIR / "memory.json"
PROTECTED = {"memory.json", "agent_log.txt", "requirements.txt", "readme.md"}

load_dotenv(BASE_DIR / ".env")

MODEL = os.getenv("LAB08_MODEL", "gpt-4o-mini")
PROVIDER = os.getenv("LAB08_PROVIDER", "openai")


def get_llm():
    return init_chat_model(MODEL, model_provider=PROVIDER)


def text_of(message):
    content = message.content
    if isinstance(content, str):
        return content.strip()
    return "".join(
        part if isinstance(part, str) else part.get("text", "") for part in content
    ).strip()


def load_memory(path=MEMORY_FILE):
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_memory(facts, path=MEMORY_FILE):
    path.write_text(json.dumps(facts, indent=2, ensure_ascii=False), encoding="utf-8")


def safe_path(path):
    target = (BASE_DIR / path).resolve()
    if BASE_DIR not in target.parents:
        raise ValueError("Path must stay inside the lab08 folder")
    if target.name.lower().startswith(".env"):
        raise ValueError("Access to .env files is not allowed")
    return target


@tool(description="Return short research notes about the query.")
def search_notes(query: str) -> str:
    notes = {
        "unit test": "Unit tests check small pieces of code in isolation. They give fast feedback, document expected behavior and help catch regressions.",
        "pair programming": "Pair programming has two developers working on one task. It gives continuous review and shares knowledge, but uses more person-hours at a time.",
        "code review": "Code review has another developer inspect changes before merging. It helps find defects, keeps style consistent and shares knowledge.",
        "version control": "Version control records the history of changes. It supports collaboration, branching and rolling back mistakes.",
        "testing": "Automated tests check behavior repeatedly and consistently, which makes software changes safer.",
    }
    query_lower = query.lower()
    for key, text in notes.items():
        if key in query_lower:
            return text
    return f"No built-in notes found for: {query}"


@tool(description="Read a text file inside the lab08 folder.")
def read_file(path: str) -> str:
    return safe_path(path).read_text(encoding="utf-8")


@tool(description="Write a .md or .txt file inside the lab08 folder.")
def write_file(path: str, text: str) -> str:
    target = safe_path(path)
    if target.suffix.lower() not in {".md", ".txt"} or target.name.lower() in PROTECTED:
        raise ValueError("Only non-protected .md or .txt files can be written")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return f"Wrote {len(text)} characters to {target.name}"


TOOLS = {item.name: item for item in (search_notes, read_file, write_file)}
