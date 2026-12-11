from langchain_core.messages import AIMessage, HumanMessage

from agent_common import GOAL, get_llm, load_memory, save_memory, text_of


def build_context(messages, window=3):
    older = " ".join(str(message.content) for message in messages[:-window])
    recent = "\n".join(f"{message.type}: {message.content}" for message in messages[-window:])
    return f"Earlier summary: {older[:300] or 'none'}\nRecent messages:\n{recent or 'none'}"


def run(topic):
    memory = load_memory()
    print("Loaded from memory.json:", memory[-3:])
    messages = [HumanMessage(f"Research topic: {topic}")]
    questions = [
        "Give one key fact. If saved memory is relevant, build on it and say which saved fact you used.",
        "Give one practical example of that fact in one sentence.",
    ]
    answers = []
    for question in questions:
        messages.append(HumanMessage(question))
        prompt = f"Saved memory: {memory[-3:]}\n{build_context(messages)}"
        answer = text_of(get_llm().invoke(prompt))
        messages.append(AIMessage(answer))
        answers.append(answer)
        print(answer)
    memory.append({"goal": topic, "fact": answers[0]})
    save_memory(memory)
    print("memory.json now contains", len(memory), "facts")


if __name__ == "__main__":
    run(GOAL)
    print("\nSecond related run, using saved memory:")
    run("benefits of automated unit testing")
