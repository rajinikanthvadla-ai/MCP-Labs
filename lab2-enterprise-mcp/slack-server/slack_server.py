import os
import json
import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

SLACK_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_API = "https://slack.com/api"
HEADERS = {"Authorization": f"Bearer {SLACK_TOKEN}"}

mcp = FastMCP("slack-mcp-server")


@mcp.tool()
async def list_channels(limit: int = 20) -> str:
    """List public Slack channels in the workspace."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{SLACK_API}/conversations.list",
            headers=HEADERS,
            params={"types": "public_channel", "limit": limit}
        )
        data = resp.json()

    if not data.get("ok"):
        return json.dumps({"error": data.get("error", "Unknown error")})

    channels = [{
        "name": c["name"],
        "id": c["id"],
        "topic": c.get("topic", {}).get("value", ""),
        "members": c["num_members"]
    } for c in data["channels"]]
    return json.dumps(channels, indent=2)


@mcp.tool()
async def get_channel_history(channel: str, limit: int = 10) -> str:
    """Get recent messages from a Slack channel.

    Args:
        channel: Channel ID (e.g., 'C01ABCDEF') or channel name
        limit: Number of messages to retrieve (default: 10)
    """
    if not channel.startswith("C"):
        channel_id = await _resolve_channel(channel)
        if not channel_id:
            return json.dumps({"error": f"Channel '{channel}' not found"})
    else:
        channel_id = channel

    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{SLACK_API}/conversations.history",
            headers=HEADERS,
            params={"channel": channel_id, "limit": limit}
        )
        data = resp.json()

    if not data.get("ok"):
        return json.dumps({"error": data.get("error")})

    messages = [{
        "user": m.get("user", "bot"),
        "text": m["text"],
        "timestamp": m["ts"]
    } for m in data["messages"]]
    return json.dumps(messages, indent=2)


@mcp.tool()
async def send_message(channel: str, text: str) -> str:
    """Send a message to a Slack channel.

    Args:
        channel: Channel name or ID
        text: Message text (supports Slack markdown)
    """
    if not channel.startswith("C"):
        channel_id = await _resolve_channel(channel)
        if not channel_id:
            return json.dumps({"error": f"Channel '{channel}' not found"})
    else:
        channel_id = channel

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{SLACK_API}/chat.postMessage",
            headers={**HEADERS, "Content-Type": "application/json"},
            json={"channel": channel_id, "text": text}
        )
        data = resp.json()

    if data.get("ok"):
        return json.dumps({"success": True, "channel": channel, "message": "sent"})
    return json.dumps({"error": data.get("error")})


@mcp.tool()
async def search_messages(query: str, count: int = 5) -> str:
    """Search for messages across all Slack channels.

    Args:
        query: Search query text
        count: Number of results to return
    """
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{SLACK_API}/search.messages",
            headers=HEADERS,
            params={"query": query, "count": count}
        )
        data = resp.json()

    if not data.get("ok"):
        return json.dumps({"error": data.get("error")})

    matches = data.get("messages", {}).get("matches", [])
    results = [{
        "text": m["text"],
        "channel": m["channel"]["name"],
        "user": m.get("username", "unknown"),
        "timestamp": m["ts"]
    } for m in matches]
    return json.dumps(results, indent=2)


async def _resolve_channel(name: str) -> str:
    """Resolve channel name to ID"""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{SLACK_API}/conversations.list",
            headers=HEADERS,
            params={"types": "public_channel", "limit": 200}
        )
        data = resp.json()
    for ch in data.get("channels", []):
        if ch["name"] == name.lstrip("#"):
            return ch["id"]
    return None


if __name__ == "__main__":
    mcp.run(transport="stdio")
