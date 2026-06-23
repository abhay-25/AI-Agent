import json
from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from agents.calculator_agent import create_calculator_agent
from agents.data_agent import create_data_agent
from agents.greeting_agent import create_greeting_agent
from config import get_llm

data_agent = create_data_agent()
calc_agent = create_calculator_agent()
greeting_agent = create_greeting_agent()
_planner_llm = get_llm()

AGENTS = {
    "greeting": {
        "agent": greeting_agent,
        "name": "Greeting Agent",
        "description": "Handles greetings, small talk, and farewells (hi, hello, bye, how are you, etc.).",
    },
    "data": {
        "agent": data_agent,
        "name": "Data Agent",
        "description": "Answers questions about tables, schemas, and database records.",
    },
    "calculator": {
        "agent": calc_agent,
        "name": "Calculator Agent",
        "description": "Computes statistics (sum, avg, mean, median, mode) on numeric input.",
    },
}

_AGENT_DESC = "\n".join(f"- {k}: {v['description']}" for k, v in AGENTS.items())

_planner_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a query planner. Decide which agents are needed to answer the query.\n\n"
        "Available agents:\n{agent_desc}\n\n"
        "Rules:\n"
        "- If the query is a greeting, farewell, or small talk (hi, hello, bye, how are you, etc.), return [\"greeting\"]\n"
        "- If the query needs data retrieval AND statistics on that data, return [\"data\", \"calculator\"]\n"
        "- If only data / tables / schema needed, return [\"data\"]\n"
        "- If only statistics / calculations on given numbers, return [\"calculator\"]\n"
        "- If the query does not fit any agent, return [\"none\"]\n\n"
        "Return ONLY a valid JSON array. No explanation, no markdown.",
    ),
    ("human", "{query}"),
]).partial(agent_desc=_AGENT_DESC)

_planner_chain = _planner_prompt | _planner_llm | StrOutputParser()


def _plan(query: str) -> list:
    raw = _planner_chain.invoke({"query": query}).strip()
    print(f"\n[Planner] raw -> {raw!r}")
    try:
        start, end = raw.index("["), raw.rindex("]") + 1
        plan = json.loads(raw[start:end])
        valid = [p for p in plan if p in AGENTS]
        return valid if valid else ["none"]
    except Exception:
        return ["none"]


def _extract_content(content) -> str:
    if isinstance(content, list):
        return " ".join(
            c.get("text", "") for c in content if isinstance(c, dict)
        )
    return str(content or "")


def run_agent_with_steps(agent, query: str, agent_name: str) -> tuple:
    """Stream a LangGraph agent, print every step to terminal.

    Returns (final_response, steps, tool_results).
    - final_response : last AIMessage text (falls back to last tool result)
    - steps          : list of human-readable step strings for the UI
    - tool_results   : raw tool outputs, used for agent chaining
    """
    steps = []
    tool_results = []
    final_response = ""

    print(f"\n{'='*60}")
    print(f"  Agent : {agent_name}")
    print(f"  Input : {query[:120]}")
    print("=" * 60)

    for event in agent.stream({"messages": [HumanMessage(content=query)]}):

        # LangGraph uses "agent" when tools are present, "model" when there are none
        agent_msgs = (
            event.get("agent", {}).get("messages", [])
            or event.get("model", {}).get("messages", [])
        )

        for msg in agent_msgs:
            # Tool call requests (LLM decided to call a tool)
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    step = f"Tool call -> {tc['name']}  args={tc['args']}"
                    steps.append(step)
                    print(f"  [TOOL]  {step}")
            # Final text answer (no tool calls, just text)
            content = _extract_content(getattr(msg, "content", ""))
            no_tool_calls = not (hasattr(msg, "tool_calls") and msg.tool_calls)
            if content and no_tool_calls:
                final_response = content
                print(f"  [REPLY] {content[:160]}")

        if "tools" in event:
            for msg in event["tools"]["messages"]:
                content = _extract_content(getattr(msg, "content", ""))
                tool_name = getattr(msg, "name", "?")
                step = f"Tool result <- {tool_name}  ->  {content[:300]}"
                steps.append(step)
                tool_results.append((tool_name, content))
                print(f"  [RESULT] {step}")

    # Some LLM / agent combos skip the final text and rely on the last tool
    # result being self-explanatory.  Fall back so chaining always has data.
    if not final_response and tool_results:
        _, last_result = tool_results[-1]
        final_response = last_result
        print(f"  [FALLBACK] Using last tool result as response")

    print("=" * 60)
    return final_response, steps, tool_results


def route_query(query: str) -> tuple:
    """Returns (response, agents_label, all_steps).

    Chains agents when the plan has multiple steps.
    The raw tool results from agent N are forwarded as context to agent N+1,
    which is more reliable than passing the LLM-generated summary text.
    """
    plan = _plan(query)
    print(f"[Planner] Plan: {plan}")

    if plan == ["none"]:
        return (
            "Sorry, I could not determine the correct agent for this query.",
            "None",
            [],
        )

    all_steps = []
    agents_used = []
    current_input = query
    response = ""
    prev_tool_results = []

    for i, agent_key in enumerate(plan):
        meta = AGENTS[agent_key]
        name = meta["name"]
        agents_used.append(name)

        response, steps, tool_results = run_agent_with_steps(
            meta["agent"], current_input, name
        )
        all_steps.extend([f"[{name}] {s}" for s in steps])

        # Build context for the next agent using the raw tool results
        if i < len(plan) - 1:
            prev_tool_results = tool_results
            data_summary = "\n".join(
                f"{tname}: {val}" for tname, val in prev_tool_results
            )
            current_input = (
                f"Original question: {query}\n\n"
                f"The {name} retrieved the following data:\n{data_summary}\n\n"
                f"Using this data, answer the original question."
            )

    return response, " -> ".join(agents_used), all_steps
