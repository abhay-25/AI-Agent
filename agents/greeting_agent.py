from langchain.agents import create_agent
from config import get_llm


def create_greeting_agent():
    llm = get_llm()

    return create_agent(
        model=llm,
        tools=[],
        system_prompt=(
            "You are a warm and friendly conversational assistant. "
            "Respond naturally to greetings, small talk, and farewells. "
            "Keep replies concise, cheerful, and personal — address the user "
            "by name if they mention it. Never use tool calls."
        ),
    )
