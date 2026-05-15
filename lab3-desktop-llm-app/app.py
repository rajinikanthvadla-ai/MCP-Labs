import asyncio
import os
from dotenv import load_dotenv
from anthropic import Anthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

load_dotenv()

console = Console()

SERVERS = {
    "filesystem": {
        "command": "python",
        "args": ["servers/filesystem_server.py"]
    },
    "weather": {
        "command": "python",
        "args": ["servers/weather_server.py"]
    },
    "notes": {
        "command": "python",
        "args": ["servers/notes_server.py"]
    }
}

SYSTEM_PROMPT = """You are a helpful desktop assistant with access to:
- File system (read/write/search files in Documents)
- Weather information (current weather and forecasts)
- Notes system (create, search, and manage personal notes)

Use these tools naturally when the user's request requires them.
Be concise and helpful."""


class DesktopLLMApp:
    def __init__(self):
        self.anthropic = Anthropic()
        self.sessions = {}
        self.tools = []
        self.messages = []

    async def start(self):
        console.print(Panel(
            "Desktop LLM App with MCP",
            subtitle="Type 'quit' to exit",
            style="bold blue"
        ))

        for name, config in SERVERS.items():
            try:
                params = StdioServerParameters(
                    command=config["command"], args=config["args"]
                )
                read, write = await stdio_client(params).__aenter__()
                session = await ClientSession(read, write).__aenter__()
                await session.initialize()
                self.sessions[name] = session

                tools_resp = await session.list_tools()
                for tool in tools_resp.tools:
                    self.tools.append({
                        "name": tool.name,
                        "description": tool.description,
                        "input_schema": tool.inputSchema,
                        "_server": name
                    })
                console.print(f"  [green]\u2713[/green] {name}: {len(tools_resp.tools)} tools")
            except Exception as e:
                console.print(f"  [red]\u2717[/red] {name}: {e}")

        console.print()

    async def chat(self, user_input: str) -> str:
        self.messages.append({"role": "user", "content": user_input})

        claude_tools = [{
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["input_schema"]
        } for t in self.tools]

        while True:
            response = self.anthropic.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=claude_tools,
                messages=self.messages
            )

            if response.stop_reason == "end_turn":
                text = "\n".join(
                    b.text for b in response.content if hasattr(b, "text")
                )
                self.messages.append({
                    "role": "assistant",
                    "content": response.content
                })
                return text

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    server = next(
                        t["_server"] for t in self.tools
                        if t["name"] == block.name
                    )
                    console.print(f"  [dim]Calling {block.name}...[/dim]")

                    result = await self.sessions[server].call_tool(
                        block.name, arguments=block.input
                    )
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result.content[0].text
                    })

            self.messages.append({
                "role": "assistant",
                "content": response.content
            })
            self.messages.append({
                "role": "user",
                "content": tool_results
            })


async def main():
    app = DesktopLLMApp()
    await app.start()

    while True:
        try:
            user_input = console.input("[bold cyan]You:[/bold cyan] ")
            if user_input.lower() in ["quit", "exit"]:
                console.print("[dim]Goodbye![/dim]")
                break

            response = await app.chat(user_input)
            console.print(Panel(
                Markdown(response),
                title="Assistant",
                border_style="green"
            ))
        except KeyboardInterrupt:
            break


if __name__ == "__main__":
    asyncio.run(main())
