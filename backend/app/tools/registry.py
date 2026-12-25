from langchain_core.tools import tool
from app.api.schemas import HoursInput

@tool(args_schema=HoursInput)
def calculate_hours(days: int, hours: float) -> float:
    """Multiply number of days by hours per day to calculate a time budget."""
    return round(days * hours, 4)

TOOLS = {"calculate_hours": calculate_hours}

def execute_tool(name, args):
    if name not in TOOLS:
        raise ValueError("Tool not permitted")
    validated = HoursInput.model_validate(args)
    return TOOLS[name].invoke(validated.model_dump())
