import os
import json
import base64
import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_API = "https://api.github.com"
HEADERS = {
    "Authorization": f"token {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "MCP-GitHub-Server"
}

mcp = FastMCP("github-mcp-server")


@mcp.tool()
async def list_repositories(username: str = None) -> str:
    """List GitHub repositories for a user.
    If no username provided, lists repos for authenticated user."""
    url = f"{GITHUB_API}/users/{username}/repos" if username else f"{GITHUB_API}/user/repos"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, headers=HEADERS, params={"sort": "updated", "per_page": 10})
        resp.raise_for_status()
    return json.dumps([{
        "name": r["full_name"],
        "description": r.get("description", ""),
        "stars": r["stargazers_count"],
        "language": r.get("language", "")
    } for r in resp.json()], indent=2)


@mcp.tool()
async def create_issue(repo: str, title: str, body: str = "") -> str:
    """Create a new issue in a GitHub repository.

    Args:
        repo: Repository in 'owner/repo' format (e.g., 'acme-corp/webapp')
        title: Title of the issue
        body: Body/description of the issue (markdown supported)
    """
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{GITHUB_API}/repos/{repo}/issues",
            headers=HEADERS,
            json={"title": title, "body": body}
        )
        resp.raise_for_status()
        issue = resp.json()
    return json.dumps({"number": issue["number"], "url": issue["html_url"]}, indent=2)


@mcp.tool()
async def list_pull_requests(repo: str, state: str = "open") -> str:
    """List pull requests for a GitHub repository.

    Args:
        repo: Repository in 'owner/repo' format
        state: PR state - 'open', 'closed', or 'all'
    """
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{GITHUB_API}/repos/{repo}/pulls",
            headers=HEADERS,
            params={"state": state, "per_page": 10}
        )
        resp.raise_for_status()
    return json.dumps([{
        "number": p["number"],
        "title": p["title"],
        "author": p["user"]["login"],
        "url": p["html_url"]
    } for p in resp.json()], indent=2)


@mcp.tool()
async def get_file_contents(repo: str, path: str, branch: str = "main") -> str:
    """Get the contents of a file from a GitHub repository.

    Args:
        repo: Repository in 'owner/repo' format
        path: Path to the file (e.g., 'src/main.py')
        branch: Branch name (defaults to 'main')
    """
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{GITHUB_API}/repos/{repo}/contents/{path}",
            headers=HEADERS,
            params={"ref": branch}
        )
        resp.raise_for_status()
        data = resp.json()
    content = base64.b64decode(data["content"]).decode("utf-8")
    return json.dumps({"file": data["name"], "content": content}, indent=2)


@mcp.tool()
async def search_repositories(query: str, max_results: int = 5) -> str:
    """Search for GitHub repositories matching a query.

    Args:
        query: Search query (e.g., 'machine learning python')
        max_results: Maximum number of results to return (default: 5)
    """
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{GITHUB_API}/search/repositories",
            headers=HEADERS,
            params={"q": query, "per_page": max_results, "sort": "stars"}
        )
        resp.raise_for_status()
    return json.dumps([{
        "name": r["full_name"],
        "stars": r["stargazers_count"],
        "url": r["html_url"]
    } for r in resp.json().get("items", [])], indent=2)


@mcp.tool()
async def create_pull_request(
    repo: str, title: str, head: str, base: str = "main", body: str = ""
) -> str:
    """Create a pull request in a GitHub repository.

    Args:
        repo: Repository in 'owner/repo' format
        title: PR title
        head: The branch that contains your changes
        base: The branch you want to merge into (default: 'main')
        body: PR description (markdown supported)
    """
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{GITHUB_API}/repos/{repo}/pulls",
            headers=HEADERS,
            json={"title": title, "head": head, "base": base, "body": body}
        )
        resp.raise_for_status()
        pr = resp.json()
    return json.dumps({"number": pr["number"], "url": pr["html_url"]}, indent=2)


@mcp.resource("github://user/profile")
async def get_user_profile() -> str:
    """Get authenticated user's GitHub profile"""
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{GITHUB_API}/user", headers=HEADERS)
        resp.raise_for_status()
        user = resp.json()
    return json.dumps({
        "login": user["login"],
        "name": user.get("name"),
        "repos": user["public_repos"]
    }, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
