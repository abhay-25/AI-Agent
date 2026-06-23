from langchain_core.tools import tool

DATABASE = {
    "sales": {
        "columns": ["id", "amount", "region"],
        "data": [
            {"id": 1, "amount": 100, "region": "US"},
            {"id": 2, "amount": 200, "region": "EU"},
            {"id": 3, "amount": 300, "region": "IN"},
        ],
    }
}


@tool
def get_tables() -> list[str]:
    """List all available table names in the database."""
    return list(DATABASE.keys())


@tool
def get_schema(table: str) -> list[str] | str:
    """Return the column names for the given table."""
    entry = DATABASE.get(table.lower())
    return entry["columns"] if entry else "Table not found"


@tool
def get_data(table: str) -> list[dict] | str:
    """Return all rows for the given table."""
    entry = DATABASE.get(table.lower())
    return entry["data"] if entry else "No data found"