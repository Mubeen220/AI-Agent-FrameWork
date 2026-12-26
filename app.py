"""Start the agent: `python app.py` for the web page, `python app.py --cli` for the terminal."""
import argparse
import json

from agent import Agent
from agent.model import LocalModel

EXAMPLES = [
    "What is 48 times 17?",
    "What time is it in Tokyo?",
    "I had 250 rupees and spent 85. How much is left?",
    "Look up Alan Turing on Wikipedia",
]


def format_steps(steps):
    if not steps:
        return "No tool was needed."
    return "\n".join(
        f"{i}. {s.tool}({json.dumps(s.arguments, ensure_ascii=False)})\n   -> {s.result}"
        for i, s in enumerate(steps, 1)
    )


def run_cli(agent):
    print("Ask a question, or press Enter on an empty line to quit.")
    while question := input("\nYou: ").strip():
        result = agent.ask(question)
        print(format_steps(result.steps))
        print("Agent:", result.answer)


def run_web(agent):
    import gradio as gr

    def respond(question):
        if not question.strip():
            return "Please type a question.", ""
        result = agent.ask(question)
        return result.answer, format_steps(result.steps)

    with gr.Blocks(title="AI Agent") as page:
        gr.Markdown("# AI Agent\nAsk a question. The model picks a tool, runs it and answers.")
        question = gr.Textbox(label="Your question", placeholder="What time is it in Tokyo?")
        button = gr.Button("Ask", variant="primary")
        answer = gr.Textbox(label="Answer", lines=2)
        steps = gr.Textbox(label="What the agent did", lines=4)
        gr.Examples(EXAMPLES, question)
        gr.on([button.click, question.submit], respond, question, [answer, steps])
    page.launch()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", action="store_true", help="use the terminal instead of the web page")
    args = parser.parse_args()
    print("Loading the model (the first run downloads about 3 GB)...")
    agent = Agent(LocalModel())
    print("Getting ready (up to a minute on a laptop)...")
    agent.warm_up()
    (run_cli if args.cli else run_web)(agent)
