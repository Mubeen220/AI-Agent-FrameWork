"""The agent loop: ask the model, run the tool it picks, show it the result, repeat."""
import json
import re
from dataclasses import dataclass, field

from . import tools

SYSTEM_PROMPT = (
    "You are a helpful assistant with tools. "
    "Always use a tool for arithmetic, the current time and facts to look up; never guess these. "
    "If no tool is needed, answer directly. "
    "After a tool gives a result, answer in one or two short sentences using that result."
)
TOOL_CALL = re.compile(r"<tool_call>\s*(.*?)\s*(?:</tool_call>|$)", re.DOTALL)


@dataclass
class Step:
    """One tool call and what came back."""
    tool: str
    arguments: dict
    result: str
    ok: bool = True


@dataclass
class Result:
    answer: str
    steps: list = field(default_factory=list)


class Agent:
    """`model` is any function that takes (messages, tool_schemas) and returns text."""

    def __init__(self, model, max_turns=5):
        self.model = model
        self.max_turns = max_turns

    def warm_up(self):
        """Read the instructions once before the first question, so it is answered faster."""
        self.model([{"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": "Hello"}], tools.schemas())

    def ask(self, question):
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ]
        steps = []
        for _ in range(self.max_turns):
            reply = self.model(messages, tools.schemas())
            calls = TOOL_CALL.findall(reply)
            if not calls:
                return Result(reply.strip(), steps)
            messages.append({"role": "assistant", "content": reply})
            for call in calls:
                step = self._run(call)
                steps.append(step)
                messages.append({"role": "tool", "content": step.result})
        return Result("I could not finish this within the step limit.", steps)

    @staticmethod
    def _run(call):
        """Run one call. Errors go back to the model so it can correct itself."""
        name, arguments = "invalid call", {}
        try:
            data = json.loads(call)
            name, arguments = str(data["name"]), data.get("arguments", {})
            return Step(name, arguments, tools.run(name, arguments))
        except tools.ToolError as error:
            return Step(name, arguments, f"Error: {error}", ok=False)
        except (json.JSONDecodeError, KeyError, TypeError):
            return Step(name, arguments, "Error: the tool call was not valid JSON", ok=False)
