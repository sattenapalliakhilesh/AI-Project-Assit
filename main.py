#!/usr/bin/env python3
"""AI Project Manager — interactive CLI entry point."""

import sys
import os

# Load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.text import Text
from rich import box

import database as db
from agent import ProjectManagerAgent

console = Console()

BANNER = """
[bold cyan]╔══════════════════════════════════════════════╗[/bold cyan]
[bold cyan]║[/bold cyan]   [bold white]AI Project Manager Assistant[/bold white]               [bold cyan]║[/bold cyan]
[bold cyan]║[/bold cyan]   [dim]Powered by Claude claude-opus-4-6[/dim]                   [bold cyan]║[/bold cyan]
[bold cyan]╚══════════════════════════════════════════════╝[/bold cyan]
"""

HELP_TEXT = """\
**Available commands:**
- `/help`   — Show this help message
- `/reset`  — Clear conversation history
- `/quit`   — Exit the application
- Anything else is sent to the AI assistant

**Project management:**
- *"Create a project called Website Redesign, high priority, due 2025-06-30"*
- *"Show me all active projects"*
- *"Mark project 2 as completed"*

**Tasks:**
- *"Add tasks to project 1: design mockups (Alice), build frontend (Bob), deploy (Charlie)"*
- *"What tasks does Alice have?"*
- *"Move task 5 to in_progress"*
- *"Show all overdue tasks"*

**Sprints:**
- *"Create Sprint 1 for project 1, April 15–28, goal: ship MVP"*
- *"Show sprint 1 progress"*

**Blockers:**
- *"Log a blocker on project 1: waiting on API credentials from the client"*
- *"What blockers are open?"*
- *"Resolve blocker 3"*

**Meeting notes:**
- *"Save these meeting notes: [paste notes here]"*
- *"Show meeting notes for project 1"*

**Dashboard & reports:**
- *"Give me today's standup update"*
- *"What are the risks across all projects?"*
- *"Show me the workload summary"*
- *"What deadlines are coming up this week?"*
- *"Draft a stakeholder status update for project 1"*
"""


def print_response(text: str):
    """Render the assistant's markdown response inside a styled panel."""
    md = Markdown(text)
    console.print(
        Panel(md, title="[bold green]Assistant[/bold green]",
              border_style="green", padding=(1, 2))
    )


def main():
    console.print(BANNER)
    console.print("[dim]Type /help for usage info. Press Ctrl+C or type /quit to exit.[/dim]\n")

    # Initialise DB
    db.init_db()

    # Boot agent
    try:
        agent = ProjectManagerAgent()
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)

    # Interactive loop
    while True:
        try:
            user_input = Prompt.ask("\n[bold blue]You[/bold blue]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Goodbye![/dim]")
            break

        if not user_input:
            continue

        # Built-in commands
        if user_input.lower() in ("/quit", "/exit", "/q"):
            console.print("[dim]Goodbye![/dim]")
            break

        if user_input.lower() == "/help":
            console.print(Panel(Markdown(HELP_TEXT),
                                title="Help", border_style="cyan"))
            continue

        if user_input.lower() == "/reset":
            agent.reset()
            continue

        # Send to agent
        try:
            response = agent.chat(user_input)
            if response:
                print_response(response)
        except KeyboardInterrupt:
            console.print("\n[dim]Response interrupted.[/dim]")
        except Exception as e:
            console.print(f"[bold red]Error:[/bold red] {e}")


if __name__ == "__main__":
    main()
