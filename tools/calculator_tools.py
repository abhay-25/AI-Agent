import statistics

from langchain_core.tools import tool


@tool
def calculate_stats(numbers: str) -> dict:
    """Compute sum, avg, mean, median, mode for a comma-separated list of numbers (e.g. '1,2,3')."""
    nums = [float(x) for x in numbers.split(",") if x.strip()]

    return {
        "sum": sum(nums),
        "avg": sum(nums) / len(nums),
        "mean": statistics.mean(nums),
        "median": statistics.median(nums),
        "mode": statistics.mode(nums) if len(nums) > 1 else nums[0],
    }