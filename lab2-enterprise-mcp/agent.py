"""
Enterprise MCP Agent - Connects to Slack, Database, and Google Drive MCP servers.
Run this to interact with all three servers through a single AI agent.
"""
import asyncio
import json
from anthropic import Anthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class EnterpriseAgent:
    def __init__(self):
        self.anthropic = Anthropic()
        self.sessions = {}
        self.all_tools = []

    async def connect_servers(self):
        servers = {
            "slack": {"command": "python", "args": ["slack-server/slack_server.py"]},
            "database": {"command": "python", "args": ["database-server/database_server.py"]},
            "drive": {"command": "python", "args": ["drive-server/drive_server.py"]}
        }

        for name, config in servers.items():
            try:
                params = StdioServerParameters(
                    command=config["command"], args=config["args"]
                )
                read, write = await stdio_client(params).__aenter__()
                session = await ClientSession(read, write).__aenter__()
                await session.initialize()
                self.sessions[name] = session

                tools = await session.list_tools()
                for tool in tools.tools:
                    self.all_tools.append({
                        "name": tool.name,
                        "description": tool.description,
                        "input_schema": tool.inputSchema,
                        "_server": name
                    })
                print(f"  Connected to {name}: {len(tools.tools)} tools")
            except Exception as e:
                print(f"  Failed to connect to {name}: {e}")

    async def chat(self, message: str) -> str:
        messages = [{"role": "user", "content": message}]
        claude_tools = [{
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["input_schema"]
        } for t in self.all_tools]

        while True:
            response = self.anthropic.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                system="You are an enterprise assistant with access to Slack, Database, and Google Drive.",
                tools=claude_tools,
                messages=messages
            )

            if response.stop_reason == "end_turn":
                final = [b.text for b in response.content if hasattr(b, "text")]
                return "\n".join(final)

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    server = next(
                        t["_server"] for t in self.all_tools
                        if t["name"] == block.name
                    )
                    print(f"  Calling {block.name} on {server}...")
                    result = await self.sessions[server].call_tool(
                        block.name, arguments=block.input
                    )
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result.content[0].text
                    })

            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})


async def main():
    print("=" * 50)
    print("  Enterprise MCP Agent")
    print("  Connecting to Slack, Database, Google Drive...")
    print("=" * 50)

    agent = EnterpriseAgent()
    await agent.connect_servers()

    print("\nReady! Type your questions (type 'quit' to exit)\n")

    while True:
        query = input("You: ")
        if query.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break
        response = await agent.chat(query)
        print(f"\nAgent: {response}\n")


if __name__ == "__main__":
    asyncio.run(main())
