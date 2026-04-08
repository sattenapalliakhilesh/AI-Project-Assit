"""Claude-powered agent for the AI Project Manager."""

import os
import anthropic
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.spinner import Spinner
from rich.live import Live
from rich.text import Text

from tools import TOOLS, execute_tool

console = Console()

MODEL = "claude-opus-4-6"

SYSTEM_PROMPT = """You are an expert AI Project Manager assistant. You help users plan, track, and manage software projects with clarity and efficiency.

You have access to a persistent project database and can:
- Create and manage **projects** (set priorities, due dates, statuses)
- Create and manage **tasks** within projects (assign owners, track progress)
- Organize work into **sprints** and track sprint progress
- Generate **status reports** summarizing project health

## Your personality
- Proactive: suggest next steps and improvements when relevant
- Concise but thorough: give clear, actionable responses
- Structured: use markdown lists, tables, and headers to organize information

## Workflow guidance
- When a user describes a new project, offer to break it into tasks
- When listing items, format them neatly with key details
- When a task is marked done, celebrate progress
- Suggest sprint planning when a project has many tasks

Today's date: {today}
"""


class ProjectManagerAgent:
    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY is not set. "
                "Please set it in your environment or .env file."
            )
        self.client = anthropic.Anthropic(api_key=api_key)
        self.conversation: list[dict] = []

    def _system_prompt(self) -> str:
        from datetime import date
        return SYSTEM_PROMPT.format(today=date.today().isoformat())

    def chat(self, user_message: str) -> str:
        """Send a message and stream the response, handling tool calls automatically."""
        self.conversation.append({"role": "user", "content": user_message})

        full_response = ""

        while True:
            # Stream the response
            response_content = []
            stop_reason = None

            with console.status("[bold cyan]Thinking...[/bold cyan]", spinner="dots"):
                with self.client.messages.stream(
                    model=MODEL,
                    max_tokens=4096,
                    thinking={"type": "adaptive"},
                    system=self._system_prompt(),
                    tools=TOOLS,
                    messages=self.conversation,
                ) as stream:
                    # Collect all content blocks from stream
                    final_msg = stream.get_final_message()
                    response_content = final_msg.content
                    stop_reason = final_msg.stop_reason

            # Append assistant response to history
            self.conversation.append({"role": "assistant", "content": response_content})

            # Extract and display text blocks
            for block in response_content:
                if block.type == "text" and block.text:
                    full_response = block.text

            # If no tool calls, we're done
            if stop_reason != "tool_use":
                break

            # Execute tool calls
            tool_results = []
            for block in response_content:
                if block.type == "tool_use":
                    console.print(
                        f"  [dim]→ Using tool:[/dim] [bold yellow]{block.name}[/bold yellow]",
                        highlight=False,
                    )
                    result_str = execute_tool(block.name, dict(block.input))
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_str,
                    })

            # Feed results back for next iteration
            self.conversation.append({"role": "user", "content": tool_results})

        return full_response

    def reset(self):
        """Clear conversation history."""
        self.conversation = []
        console.print("[dim]Conversation history cleared.[/dim]")
