"""The tools the agent can use.

To add one, write a function with type hints and a docstring, then put @tool
above it. The model is told about it automatically.
"""
import inspect
import json
import math
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo, available_timezones


class ToolError(Exception):
    """A problem the model should be told about, such as a missing argument."""


TOOLS = {}
JSON_TYPES = {float: "number", str: "string"}


def tool(func):
    """Register a function and build the JSON schema the model reads."""
    params = inspect.signature(func).parameters
    func.schema = {
        "type": "function",
        "function": {
            "name": func.__name__,
            "description": inspect.getdoc(func),
            "parameters": {
                "type": "object",
                "properties": {n: {"type": JSON_TYPES[p.annotation]} for n, p in params.items()},
                "required": list(params),
            },
        },
    }
    TOOLS[func.__name__] = func
    return func


def schemas():
    return [f.schema for f in TOOLS.values()]


def run(name, arguments):
    """Check a tool call from the model, then run it."""
    if name not in TOOLS:
        raise ToolError(f"There is no tool called {name!r}. Available: {', '.join(TOOLS)}")
    if not isinstance(arguments, dict):
        raise ToolError("Arguments must be a JSON object")
    params = inspect.signature(TOOLS[name]).parameters
    if set(arguments) != set(params):
        raise ToolError(f"{name} needs exactly these arguments: {', '.join(params)}")
    clean = {}
    for key, param in params.items():
        value = arguments[key]
        if param.annotation is float:
            try:
                value = float(value)
            except (TypeError, ValueError):
                raise ToolError(f"{key} must be a number, not {value!r}") from None
            if not math.isfinite(value):
                raise ToolError(f"{key} must be a finite number")
        elif not isinstance(value, str) or not value.strip():
            raise ToolError(f"{key} must be text")
        clean[key] = value
    return TOOLS[name](**clean)


def _number(value):
    """Show 27.0 as 27, and hide floating-point noise such as 0.30000000000000004."""
    return f"{value:.12g}"


@tool
def add(a: float, b: float) -> str:
    """Add two numbers: a + b."""
    return _number(a + b)


@tool
def subtract(a: float, b: float) -> str:
    """Subtract the second number from the first: a - b."""
    return _number(a - b)


@tool
def multiply(a: float, b: float) -> str:
    """Multiply two numbers: a * b."""
    return _number(a * b)


@tool
def divide(a: float, b: float) -> str:
    """Divide the first number by the second: a / b."""
    if b == 0:
        raise ToolError("Cannot divide by zero")
    return _number(a / b)


# Cities that are not the name of their own time zone.
CITY_ZONES = {
    "islamabad": "Asia/Karachi", "lahore": "Asia/Karachi", "rawalpindi": "Asia/Karachi",
    "delhi": "Asia/Kolkata", "new delhi": "Asia/Kolkata", "mumbai": "Asia/Kolkata",
    "beijing": "Asia/Shanghai", "osaka": "Asia/Tokyo", "abu dhabi": "Asia/Dubai",
    "washington": "America/New_York", "boston": "America/New_York", "miami": "America/New_York",
    "san francisco": "America/Los_Angeles", "seattle": "America/Los_Angeles",
    "barcelona": "Europe/Madrid", "milan": "Europe/Rome", "munich": "Europe/Berlin",
    "lyon": "Europe/Paris", "geneva": "Europe/Zurich",
}


def _zone_for(city):
    key = city.split(",")[0].strip().lower()
    if key in CITY_ZONES:
        return CITY_ZONES[key]
    for zone in sorted(available_timezones()):
        if "/" in zone and not zone.startswith("Etc/"):
            if zone.rsplit("/", 1)[1].replace("_", " ").lower() == key:
                return zone
    raise ToolError(f"No time zone found for {city!r}. Try a larger city nearby.")


@tool
def get_current_time(city: str) -> str:
    """Get the current local date and time in a city."""
    now = datetime.now(ZoneInfo(_zone_for(city)))
    return f"{now:%H:%M on %A} {now.day} {now:%B %Y}"


@tool
def search_wikipedia(topic: str) -> str:
    """Look up a short summary of a person, place or subject on Wikipedia."""
    title = urllib.parse.quote(topic.strip().replace(" ", "_"), safe="")
    request = urllib.request.Request(
        f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}",
        headers={"User-Agent": "simple-ai-agent/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            text = json.load(response).get("extract", "")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ToolError(f"Wikipedia has no page called {topic!r}") from None
        raise ToolError(f"Wikipedia returned error {error.code}") from None
    except OSError:
        raise ToolError("Could not reach Wikipedia") from None
    if not text:
        raise ToolError(f"No summary found for {topic!r}")
    return text if len(text) <= 600 else text[:600].rsplit(" ", 1)[0] + "..."
