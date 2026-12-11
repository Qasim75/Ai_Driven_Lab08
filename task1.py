from agent_common import GOAL, SYSTEM_PROMPT, get_llm, text_of

if __name__ == "__main__":
    reply = get_llm().invoke("Say hello in one sentence.")
    print("Test reply:", text_of(reply))
    print("\nGoal:\n" + GOAL)
    print("\nSystem prompt:\n" + SYSTEM_PROMPT)
