from langchain.agents import create_agent

from config import get_llm
from tools.calculator_tools import calculate_stats


def create_calculator_agent():
    llm = get_llm()

    return create_agent(
        model=llm,
        tools=[calculate_stats],
        system_prompt=(
            "You are a calculator agent. For any numeric statistics question, "
            "call the calculate_stats tool with a comma-separated list of numbers."
        ),
    )