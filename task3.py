from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from agent_common import GOAL, SYSTEM_PROMPT, TOOLS, get_llm, text_of


def run_subtask(subtask):
    llm = get_llm()
    model = llm.bind_tools(list(TOOLS.values()))
    messages = [
        SystemMessage(SYSTEM_PROMPT),
        HumanMessage(f"Subtask: {subtask}. Use a tool, then answer."),
    ]
    first = model.invoke(messages)
    print("Model tool calls:", first.tool_calls)
    messages.append(first)
    for call in first.tool_calls:
        try:
            result = TOOLS[call["name"]].invoke(call["args"])
        except Exception as error:
            result = f"Tool error: {error}"
        print("Tool result:", result)
        messages.append(ToolMessage(content=result, tool_call_id=call["id"]))
    answer = text_of(model.invoke(messages) if first.tool_calls else first)
    print("Final answer:", answer)
    return answer


if __name__ == "__main__":
    run_subtask(f"Find three useful facts for this goal: {GOAL}")
