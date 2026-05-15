# Lab 2: Enterprise MCP Integration  - Slack, Database & Google Drive

Build three MCP servers that represent a real enterprise setup, then connect them all to a single AI agent that can work across Slack, your database, and Google Drive simultaneously.

## What You'll Build

### Slack MCP Server (4 tools)

| Tool | What It Does |
|------|-------------|
| `list_channels` | List public Slack channels |
| `get_channel_history` | Read recent messages from a channel |
| `send_message` | Send a message to any channel |
| `search_messages` | Search messages across Slack |

### Database MCP Server (4 tools)

| Tool | What It Does |
|------|-------------|
| `list_tables` | List all tables with row counts |
| `describe_table` | Show columns and types of a table |
| `run_query` | Run read-only SQL queries (SELECT only) |
| `get_table_sample` | Get sample rows from a table |

### Google Drive MCP Server (4 tools)

| Tool | What It Does |
|------|-------------|
| `search_files` | Search files by name/content |
| `read_document` | Read a Google Doc's content |
| `list_recent_files` | List recently modified files |
| `list_folder_contents` | Browse folder contents |

### Unified Agent

A Python agent (`agent.py`) that connects to all three servers and lets you interact with them through natural language.

---

## Prerequisites

- Python 3.10+
- A Slack workspace where you can create apps (for Slack server)
- PostgreSQL database running locally or remotely (for Database server)
- Google Cloud project with Drive API enabled (for Drive server)
- Anthropic API key (for the unified agent)

> **Note:** You can run any single server independently. You don't need all three to get started. Pick whichever integration matters most to you.

---

## Quick Setup (All Servers)

```bash
cd lab2-enterprise-mcp

# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install all dependencies
pip install -r requirements.txt

# Copy env template
cp .env.example .env
```

Edit `.env` with your actual credentials (see each server section below).

---

## Server A: Slack MCP Server

### Get a Slack Bot Token

1. Go to https://api.slack.com/apps
2. Click **Create New App** → **From scratch**
3. Name it `MCP Bot`, select your workspace
4. Go to **OAuth & Permissions**
5. Add Bot Token Scopes: `channels:read`, `channels:history`, `chat:write`, `search:read`, `users:read`
6. Click **Install to Workspace**
7. Copy the **Bot User OAuth Token** (starts with `xoxb-`)

### Configure

Add to your `.env`:

```
SLACK_BOT_TOKEN=xoxb-your-token-here
```

### Test

```bash
mcp dev slack-server/slack_server.py
```

Try calling `list_channels` in the inspector to see your Slack channels.

### Connect to Claude Desktop

```json
{
  "mcpServers": {
    "slack": {
      "command": "python",
      "args": ["C:/full/path/to/lab2-enterprise-mcp/slack-server/slack_server.py"],
      "env": {
        "SLACK_BOT_TOKEN": "xoxb-your-token"
      }
    }
  }
}
```

---

## Server B: Database MCP Server

### Prerequisites

You need a running PostgreSQL instance. If you don't have one:

```bash
# Using Docker (quickest way)
docker run --name mcp-postgres -e POSTGRES_PASSWORD=password -p 5432:5432 -d postgres:16

# Create a test database
docker exec -it mcp-postgres psql -U postgres -c "CREATE DATABASE testdb;"

# Create a sample table
docker exec -it mcp-postgres psql -U postgres -d testdb -c "
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW()
);
INSERT INTO users (name, email) VALUES
    ('Alice', 'alice@example.com'),
    ('Bob', 'bob@example.com'),
    ('Charlie', 'charlie@example.com');
"
```

### Configure

Add to your `.env`:

```
DATABASE_URL=postgresql://postgres:password@localhost:5432/testdb
```

### Test

```bash
mcp dev database-server/database_server.py
```

Try `list_tables` or `run_query` with `SELECT * FROM users`.

### Connect to Claude Desktop

```json
{
  "mcpServers": {
    "database": {
      "command": "python",
      "args": ["C:/full/path/to/lab2-enterprise-mcp/database-server/database_server.py"],
      "env": {
        "DATABASE_URL": "postgresql://postgres:password@localhost:5432/testdb"
      }
    }
  }
}
```

---

## Server C: Google Drive MCP Server

### Get Google API Credentials

1. Go to https://console.cloud.google.com
2. Create a new project (or select existing)
3. Enable the **Google Drive API** (APIs & Services → Library → search "Drive")
4. Go to **Credentials** → **Create Credentials** → **OAuth 2.0 Client ID**
5. Application type: **Desktop app**
6. Download the JSON file
7. Save it as `drive-server/credentials.json`

### Test

```bash
mcp dev drive-server/drive_server.py
```

On first run, a browser window opens for Google OAuth. After authorizing, a `token.pickle` file is saved for future use.

### Connect to Claude Desktop

```json
{
  "mcpServers": {
    "google-drive": {
      "command": "python",
      "args": ["C:/full/path/to/lab2-enterprise-mcp/drive-server/drive_server.py"]
    }
  }
}
```

---

## Run the Unified Agent

The unified agent connects to all three servers and gives you a single chat interface.

### Configure

Make sure `.env` has all credentials:

```
SLACK_BOT_TOKEN=xoxb-your-token
DATABASE_URL=postgresql://postgres:password@localhost:5432/testdb
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

### Run

```bash
python agent.py
```

You'll see:

```
==================================================
  Enterprise MCP Agent
  Connecting to Slack, Database, Google Drive...
==================================================
  Connected to slack: 4 tools
  Connected to database: 4 tools
  Connected to drive: 4 tools

Ready! Type your questions (type 'quit' to exit)

You: _
```

### Try These Prompts

- "List all my Slack channels"
- "Show me the tables in the database and their row counts"
- "Search Slack for any discussion about the migration"
- "How many users are in the database? Post the count to #general on Slack"
- "Find the Q4 report on Google Drive and summarize it"

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: No module named 'asyncpg'` | Run `pip install -r requirements.txt` with venv activated |
| Slack `not_authed` error | Check your `SLACK_BOT_TOKEN` is correct and starts with `xoxb-` |
| Database connection refused | Make sure PostgreSQL is running: `docker ps` or check your connection string |
| Google Drive `credentials.json` not found | Download OAuth credentials from Google Cloud Console and save to `drive-server/credentials.json` |
| Agent only connects to 2/3 servers | That's fine  - it works with whatever servers connect successfully |

---

## Files

```
lab2-enterprise-mcp/
├── README.md                          # This file
├── agent.py                           # Unified agent (connects all 3 servers)
├── requirements.txt                   # All Python dependencies
├── .env.example                       # Template for credentials
├── slack-server/
│   └── slack_server.py                # Slack MCP server
├── database-server/
│   └── database_server.py            # PostgreSQL MCP server
└── drive-server/
    └── drive_server.py                # Google Drive MCP server
```
