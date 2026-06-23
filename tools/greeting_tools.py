from langchain_core.tools import tool


@tool
def greet(name: str = "") -> str:
    """Generate a friendly greeting. Optionally accepts the user's name."""
    if name.strip():
        return f"Hello, {name.strip()}! How can I assist you today?"
    return "Hello! I'm your AI assistant. How can I help you today?"


@tool
def farewell(name: str = "") -> str:
    """Generate a friendly farewell message."""
    if name.strip():
        return f"Goodbye, {name.strip()}! Have a wonderful day!"
    return "Goodbye! Feel free to come back anytime. Have a great day!"
