<h1 align="center">AI Agent</h1>

<p align="center"><img src="docs/images/banner.svg" width="100%" alt="AI Agent: a local language model that chooses the right tool, runs it and answers"></p>

<p align="center">
  <a href="https://github.com/Mubeen220/AI-Agent-FrameWork/actions/workflows/tests.yml"><img src="https://github.com/Mubeen220/AI-Agent-FrameWork/actions/workflows/tests.yml/badge.svg" alt="Test status"></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11 or later">
  <img src="https://img.shields.io/badge/Model-Qwen2.5%201.5B-B45309" alt="Model: Qwen2.5 1.5B">
  <img src="https://img.shields.io/badge/API%20key-not%20needed-15803D" alt="No API key needed">
</p>

<p align="center">
  <a href="#demo"><b>Demo</b></a> ·
  <a href="#how-it-works"><b>How it works</b></a> ·
  <a href="#results"><b>Results</b></a> ·
  <a href="#run-it"><b>Run it</b></a> ·
  <a href="#add-your-own-tool"><b>Add a tool</b></a>
</p>

Ask a question in everyday words. A small open language model running **on your own computer** decides which tool it needs, Python runs that tool, and the model answers from the result. The agent loop is plain Python, with no agent framework.

## Demo

<p align="center"><a href="https://cdn.jsdelivr.net/gh/Mubeen220/AI-Agent-FrameWork@main/media/ai-agent-demo.mp4"><img src="docs/images/demo.gif" width="90%" alt="The agent answers 48 times 17 with the multiply tool, then works out that 250 rupees minus 85 is 165"></a></p>

<p align="center"><b><a href="https://cdn.jsdelivr.net/gh/Mubeen220/AI-Agent-FrameWork@main/media/ai-agent-demo.mp4">▶ Watch the full demo (47 seconds, captions, no sound)</a></b></p>

This is a real recording with the waiting time shortened. On the test laptop (Ryzen 7 7730U, no graphics card), most answers took about 10 seconds and the Wikipedia one took 23.

## How it works

<p align="center"><img src="docs/images/how-it-works.svg" width="100%" alt="The question goes to the model, which either calls a tool and reads the result, or gives the final answer"></p>

1. **Decide.** The model reads the question and a description of every tool. It replies with an answer or a tool call, such as `{"name": "multiply", "arguments": {"a": 48, "b": 17}}`.
2. **Check and run.** Python checks the tool name and arguments, then runs the function.
3. **Read the result.** The result goes back to the model. If something failed, it sees the error and can try again.
4. **Answer.** The loop ends when the model stops asking for tools, or after five turns.

| Tool | What it does |
|---|---|
| `add`, `subtract`, `multiply`, `divide` | Exact arithmetic, so the model doesn't have to guess |
| `get_current_time` | Local time in a city |
| `search_wikipedia` | A short summary of a topic (needs internet) |

## Results

The first version of this project loaded a language model but **never used its output**: keyword rules made every decision. In this version, the model decides. Both were given the same 20 questions, scored on choosing the right tool with the right arguments, or no tool when none was needed.

| Version | Correct decisions |
|---|:---:|
| Original keyword rules | 6 / 20 |
| **Model-driven agent** | **19 / 20** |

| Question | Keyword rules | Model |
|---|---|---|
| What is 48 times 17? | ❌ gave the time in London | ✅ `multiply(48, 17)` |
| time dubai | ❌ gave the time in London | ✅ `get_current_time("dubai")` |
| I had 250 rupees and spent 85. How much is left? | ❌ not understood | ✅ `subtract(250, 85)` |
| Sometimes I add 2 sugars and 3 spoons of milk to my tea. Is that a nice drink? | ❌ `add(2, 3)` | ❌ `add(2, 3)` |

Each decision took 4.5 seconds on average, after start-up. This is a small, hand-written test, so treat it as a comparison and not as a general accuracy figure. See the [questions](evaluation/questions.json) and [full results](evaluation/results.json).

**Making it usable on a laptop:** reading the instructions and tool list took about 35 seconds per question. They never change, so the agent now reads them once at start-up and [reuses that work](agent/model.py).

## Run it

You need Python 3.11 or later, about 4 GB of free memory and 5 GB of disk space.

```bash
git clone https://github.com/Mubeen220/AI-Agent-FrameWork.git
cd AI-Agent-FrameWork
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:7860. The first run downloads the model (about 3 GB). For the terminal version, use `python app.py --cli`.

**Tests**, which need no model: `pip install pytest`, then `python -m pytest`. **Comparison:** `python -m evaluation.evaluate`

## Add your own tool

Write a function in [`agent/tools.py`](agent/tools.py) and put `@tool` above it. The model learns about it from the name, type hints and docstring.

```python
@tool
def celsius_to_fahrenheit(celsius: float) -> str:
    """Convert a temperature from Celsius to Fahrenheit."""
    return _number(celsius * 9 / 5 + 32)
```

<details>
<summary><b>Project structure</b></summary>

```
├── app.py               # Web page and terminal app
├── agent/
│   ├── core.py          # The agent loop
│   ├── tools.py         # The tools and their checks
│   └── model.py         # Runs the language model locally
├── evaluation/          # 20 questions, comparison script and results
├── tests/               # Fast tests with a stand-in for the model
└── original/            # First version, notebook and assignment brief
```

</details>

## Limitations

- A model this small can call a tool when it shouldn't, as in the last question above.
- It can also reword a result inaccurately. The app shows what each tool returned, so you can check.
- Each question is separate; the agent doesn't remember earlier ones.

## Credits

Built by **Muhammad Mubeen Rubbani** ([@Mubeen220](https://github.com/Mubeen220)) as a Master's course project in Mechatronics and AI. Language model: [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) (Apache-2.0).
