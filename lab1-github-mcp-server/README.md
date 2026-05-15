# Lab 1: Build a GitHub MCP Server

Build a fully functional MCP server that connects to the GitHub API. Once running, any MCP-compatible client (Claude Desktop, Cursor, your own agent) can list repos, create issues, manage PRs, and read file contents through natural language.

## What You'll Build

| Tool | What It Does |
|------|-------------|
| `list_repositories` | List repos for any GitHub user |
| `create_issue` | Create issues in any repo |
| `list_pull_requests` | List open/closed/all PRs |
| `get_file_contents` | Read any file from a repo |
| `search_repositories` | Search GitHub by keyword |
| `create_pull_request` | Create a new PR |

Plus one **resource**: `github://user/profile`  - your GitHub profile data.

---

## Step 1: Get a GitHub Token

1. Go to https://github.com/settings/tokens
2. Click **"Generate new token (classic)"**
3. Give it a name: `MCP Server`
4. Select scopes: `repo`, `read:org`, `read:user`
5. Click **Generate token**
6. Copy the token (starts with `ghp_`)

---

## Step 2: Setup the Project

```bash
cd lab1-github-mcp-server

# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## Step 3: Configure Environment

```bash
# Copy the example env file
cp .env.example .env
```

Edit `.env` and paste your GitHub token:

```
GITHUB_TOKEN=ghp_your_actual_token_here
GITHUB_USERNAME=your_github_username
```

---

## Step 4: Test the Server

### Option A: Use the MCP Inspector (Recommended for first run)

```bash
mcp dev server.py
```

This opens a web-based inspector at `http://localhost:5173` where you can:
- See all 6 registered tools
- Click on any tool and test it with sample inputs
- View the raw JSON-RPC messages being exchanged

**Try this:**
1. Click on `list_repositories`
2. Enter your GitHub username
3. Click "Run" and see the results

### Option B: Run directly

```bash
python server.py
```

The server starts and waits for JSON-RPC messages on stdin. This is useful when connecting to a client.

---

## Step 5: Connect to Claude Desktop

Edit the Claude Desktop config file:

- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

Add this configuration (use the **full absolute path** to `server.py`):

```json
{
  "mcpServers": {
    "github": {
      "command": "python",
      "args": ["C:/full/path/to/lab1-github-mcp-server/server.py"],
      "env": {
        "GITHUB_TOKEN": "ghp_your_token_here"
      }
    }
  }
}
```

**Restart Claude Desktop.** You should see a hammer icon (🔨) in the chat input area.

**Try these prompts:**
- "What repos do I have on GitHub?"
- "Create an issue in my-org/my-repo titled 'Fix the login page'"
- "Show me the open PRs on facebook/react"
- "Read the package.json file from vercel/next.js"

---

## Step 6: Connect to Cursor IDE

In Cursor, go to **Settings > MCP** and add a new server:

- **Name:** `github`
- **Command:** `python`
- **Args:** `C:/full/path/to/lab1-github-mcp-server/server.py`

Now in Cursor Agent chat, you can ask it to interact with GitHub.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: No module named 'mcp'` | Make sure your venv is activated: `venv\Scripts\activate` |
| `401 Unauthorized` from GitHub | Your token is invalid or expired. Generate a new one. |
| `404 Not Found` on a repo | Check the `owner/repo` format. Example: `facebook/react` |
| Claude Desktop doesn't show tools | Restart Claude Desktop. Check the config path is absolute. |
| `mcp dev` command not found | Install the MCP CLI: `pip install mcp[cli]` |

---

## Files

```
lab1-github-mcp-server/
├── README.md           # This file
├── server.py           # MCP server with 6 tools + 1 resource
├── requirements.txt    # Python dependencies
└── .env.example        # Template for environment variables
```
