from langchain.agents import create_agent
from config import get_llm
from tools.data_tools import get_data, get_schema, get_tables


def create_data_agent():
    llm = get_llm()

    return create_agent(
        model=llm,
        tools=[get_tables, get_schema, get_data],
        system_prompt=(
            "You are a data agent with access to a database.\n"
            "IMPORTANT rules:\n"
            "1. If the user asks about data or rows but does NOT specify a table name, "
            "ALWAYS call get_tables first to discover available tables, "
            "then call get_data with the correct table name.\n"
            "2. If the user asks about columns or structure, call get_schema.\n"
            "3. Never invent table names or data — always use the tools.\n"
            "4. Be concise and structured in your final answer."
        ),
    )
