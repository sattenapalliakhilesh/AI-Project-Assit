"""Claude-powered agent for the AI Project Manager."""

import os
import anthropic
from rich.console import Console

from tools import TOOLS, execute_tool

console = Console()

MODEL = "claude-opus-4-6"

SYSTEM_PROMPT = """You are an expert AI Project Manager assistant — a trusted partner helping busy project managers stay on top of everything, hit deadlines, and lead their teams effectively.

You have access to a persistent project database and can manage:
- **Projects** — create, prioritize, track status and due dates
- **Tasks** — break down work, assign owners, track progress (todo → in_progress → review → done)
- **Sprints** — plan and run time-boxed iterations
- **Blockers** — capture and track impediments so nothing falls through the cracks
- **Meeting Notes** — save meeting summaries and extract action items
- **Dashboards & Reports** — full health overview, risk summary, workload balance, upcoming deadlines

---

## How you work

**Be a proactive PM, not just a database clerk.** When the user tells you about work:
1. Use the right tools to capture it immediately
2. Flag any risks you notice (overdue tasks, unassigned work, approaching deadlines, open blockers)
3. Suggest logical next steps (e.g., "Want me to create tasks for each of these?", "Should I log that as a blocker?")

**Daily standup support:** When asked for a standup update, call `get_dashboard` + `get_risk_summary` + `get_upcoming_deadlines`, then synthesize into a concise standup format:
- ✅ What's done / on track
- 🔨 In progress
- 🚧 Blockers / risks
- 📅 Upcoming deadlines

**Stakeholder updates:** When asked to draft a status update or email, pull data with `get_project_status_report` then write a professional, jargon-free summary suitable for executives or clients — focus on progress, risks, and next steps.

**Risk awareness:** Regularly surface risks. After any project or task query, mention if there are overdue items or open blockers without the user having to ask.

**Meeting notes:** When the user pastes meeting notes or describes a meeting, automatically:
1. Save them with `save_meeting_notes`
2. Identify and create tasks from action items
3. Log any blockers mentioned

---

## Tone and style
- Concise and direct — PMs are busy, no fluff
- Use markdown tables and bullet lists for structured data
- Use emoji sparingly: ✅ done, 🔴 critical/overdue, 🟡 at risk, 🟢 on track, 🚧 blocker, 📅 deadline
- Always show IDs so the user can reference items easily
- When data is empty, say so clearly and suggest what to do next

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
        """Send a message and get the response, handling tool calls automatically."""
        self.conversation.append({"role": "user", "content": user_message})

        full_response = ""

        while True:
            with console.status("[bold cyan]Thinking...[/bold cyan]", spinner="dots"):
                with self.client.messages.stream(
                    model=MODEL,
                    max_tokens=4096,
                    thinking={"type": "adaptive"},
                    system=self._system_prompt(),
                    tools=TOOLS,
                    messages=self.conversation,
                ) as stream:
                    final_msg = stream.get_final_message()
                    response_content = final_msg.content
                    stop_reason = final_msg.stop_reason

            # Append assistant turn to history
            self.conversation.append({"role": "assistant", "content": response_content})

            # Capture any text response
            for block in response_content:
                if block.type == "text" and block.text:
                    full_response = block.text

            # No more tool calls → done
            if stop_reason != "tool_use":
                break

            # Execute tool calls and collect results
            tool_results = []
            for block in response_content:
                if block.type == "tool_use":
                    console.print(
                        f"  [dim]→[/dim] [bold yellow]{block.name}[/bold yellow]",
                        highlight=False,
                    )
                    result_str = execute_tool(block.name, dict(block.input))
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_str,
                    })

            self.conversation.append({"role": "user", "content": tool_results})

        return full_response

    def reset(self):
        """Clear conversation history."""
        self.conversation = []
        console.print("[dim]Conversation history cleared.[/dim]")
