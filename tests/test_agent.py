"""Fast tests: a scripted stand-in replaces the language model, so nothing is downloaded."""
import json

import pytest

from agent import Agent, tools


def call(name, **arguments):
    return f"<tool_call>\n{json.dumps({'name': name, 'arguments': arguments})}\n</tool_call>"


class Scripted:
    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def __call__(self, messages, schemas):
        self.seen.append([dict(m) for m in messages])
        return self.replies.pop(0)


def test_runs_the_tool_the_model_chose_and_returns_its_answer():
    model = Scripted(call("add", a=5, b=22), "The total is 27.")
    result = Agent(model).ask("add 5 and 22")
    assert result.answer == "The total is 27."
    assert [(s.tool, s.result) for s in result.steps] == [("add", "27")]
    assert model.seen[1][-1] == {"role": "tool", "content": "27"}


def test_the_model_decides_not_the_words_in_the_question():
    result = Agent(Scripted(call("multiply", a=2, b=3), "6")).ask("add 2 and 3")
    assert result.steps[0].tool == "multiply"


def test_no_tool_needed():
    result = Agent(Scripted("Hello!")).ask("hi")
    assert result.answer == "Hello!" and result.steps == []


def test_several_steps():
    result = Agent(Scripted(call("add", a=2, b=3), call("multiply", a=5, b=4), "20")).ask("(2+3)*4")
    assert [s.result for s in result.steps] == ["5", "20"]


@pytest.mark.parametrize("bad", [
    "<tool_call>not json</tool_call>", "<tool_call>[1]</tool_call>",
    call("launch_rocket"), call("add", a=1), call("add", a="x", b=1), call("divide", a=1, b=0),
])
def test_errors_are_reported_to_the_model(bad):
    model = Scripted(bad, "Sorry")
    result = Agent(model).ask("?")
    assert not result.steps[0].ok
    assert model.seen[1][-1]["content"].startswith("Error:")


def test_stops_after_the_turn_limit():
    result = Agent(Scripted(*[call("add", a=1, b=1)] * 3), max_turns=3).ask("loop")
    assert len(result.steps) == 3 and "step limit" in result.answer


@pytest.mark.parametrize("name,a,b,expected", [
    ("add", 0.1, 0.2, "0.3"), ("subtract", 5, 8, "-3"), ("multiply", 50, 10, "500"), ("divide", 7, 2, "3.5"),
])
def test_arithmetic(name, a, b, expected):
    assert tools.run(name, {"a": a, "b": b}) == expected


@pytest.mark.parametrize("city,zone", [
    ("Tokyo", "Asia/Tokyo"), ("new york", "America/New_York"), ("Islamabad", "Asia/Karachi"), ("Paris, France", "Europe/Paris"),
])
def test_city_zones(city, zone):
    assert tools._zone_for(city) == zone


def test_unknown_city():
    with pytest.raises(tools.ToolError):
        tools.run("get_current_time", {"city": "Atlantis"})
