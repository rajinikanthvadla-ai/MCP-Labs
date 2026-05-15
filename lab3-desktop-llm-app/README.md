# Lab 3: Build a Desktop LLM App with Claude & MCP

Build a complete desktop AI application with a beautiful terminal UI. The app connects Claude to three local MCP servers  - filesystem, weather, and notes  - giving it hands to interact with your computer and the internet.

## What You'll Build

A terminal-based chat app that looks like this:

```
┌──────────────────────────────────────┐
│    Desktop LLM App with MCP          │
└──────── Type 'quit' to exit ─────────┘
  ✓ filesystem: 4 tools
  ✓ weather: 2 tools
  ✓ notes: 4 tools

You: What's the weather in Tokyo? Save a note about it.
  Calling get_weather...
  Calling create_note...
┌─ Assistant ──────────────────────────┐
│ The weather in Tokyo is 22°C and     │
│ partly cloudy. I've saved a note     │
│ titled "Tokyo Weather" with the      │
│ details.                             │
└──────────────────────────────────────┘
```

### MCP Servers Included

| Server | Tools | What It Does |
|--------|-------|-------------|
| **Filesystem** | `read_file`, `list_directory`, `write_file`, `search_files` | Read/write files in your Documents folder |
| **Weather** | `get_weather`, `get_forecast` | Current weather and forecasts via OpenWeatherMap |
| **Notes** | `create_note`, `list_notes`, `get_note`, `search_notes` | Personal note-taking system stored as JSON |

---

## Prerequisites

- Python 3.10+
- An **Anthropic API key**  - get one at https://console.anthropic.com
- An **OpenWeatherMap API key** (free tier)  - get one at https://openweathermap.org/api

---

## Step 1: Setup

```bash
cd lab3-desktop-llm-app

# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## Step 2: Configure API Keys

```bash
# Copy the example env file
cp .env.example .env
```

Edit `.env` with your actual keys:

```
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key-here
WEATHER_API_KEY=your-openweathermap-key-here
```

### How to get the keys

**Anthropic API Key:**
1. Go to https://console.anthropic.com
2. Sign up or log in
3. Go to **API Keys** → **Create Key**
4. Copy the key (starts with `sk-ant-`)

**OpenWeatherMap API Key:**
1. Go to https://openweathermap.org/api
2. Sign up (free)
3. Go to **API Keys** in your account
4. Copy the default key or generate a new one

---

## Step 3: Run the Desktop App

```bash
python app.py
```

You should see:

```
┌──────────────────────────────────────┐
│    Desktop LLM App with MCP          │
└──────── Type 'quit' to exit ─────────┘
  ✓ filesystem: 4 tools
  ✓ weather: 2 tools
  ✓ notes: 4 tools

You: _
```

If a server fails to connect, you'll see a `✗` next to it. The app still works with the remaining servers.

---

## Step 4: Try These Conversations

### Weather

```
You: What's the weather in London right now?
You: Give me a 3-day forecast for Mumbai
You: Compare the weather in Tokyo and New York
```

### Files

```
You: List the files in my Documents folder
You: Read the file notes/todo.txt from my Documents
You: Create a file called meeting-notes.md with today's meeting summary
You: Search for any Python files in my Documents
```

### Notes

```
You: Create a note titled "Project Ideas" with content about building an AI chatbot
You: List all my notes
You: Search my notes for anything about "project"
You: Show me note #1
```

### Multi-Tool (the real magic)

```
You: What's the weather in Paris? Create a note about it tagged "travel"
You: List my Documents folder and create a note summarizing what's there
You: Check the weather for my trip to London next week and save a packing list note
```

---

## Step 5 (Optional): Connect Servers to Claude Desktop

Instead of using the custom app, you can connect the same servers directly to Claude Desktop.

Edit `claude_desktop_config.json`:

- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "python",
      "args": ["C:/full/path/to/lab3-desktop-llm-app/servers/filesystem_server.py"]
    },
    "weather": {
      "command": "python",
      "args": ["C:/full/path/to/lab3-desktop-llm-app/servers/weather_server.py"],
      "env": {
        "WEATHER_API_KEY": "your-key-here"
      }
    },
    "notes": {
      "command": "python",
      "args": ["C:/full/path/to/lab3-desktop-llm-app/servers/notes_server.py"]
    }
  }
}
```

Restart Claude Desktop and all three servers will be available.

---

## Step 6 (Optional): Test Individual Servers

You can test each MCP server independently using the MCP Inspector:

```bash
# Test filesystem server
mcp dev servers/filesystem_server.py

# Test weather server
mcp dev servers/weather_server.py

# Test notes server
mcp dev servers/notes_server.py
```

This opens a web UI where you can call each tool manually and see the JSON responses.

---

## How It Works

```
┌─────────────────────────────────────────┐
│           Your Terminal (app.py)        │
│                                         │
│  You type → Claude thinks → Calls tools │
│                                         │
│  ┌─────────┐  ┌─────────┐  ┌────────┐  │
│  │Filesystem│  │ Weather │  │ Notes  │  │
│  │ Server   │  │ Server  │  │ Server │  │
│  └────┬─────┘  └────┬────┘  └───┬────┘  │
│       │             │            │       │
│  Documents/    OpenWeather   ~/ai-notes/ │
│  folder        Map API       notes.json  │
└─────────────────────────────────────────┘
```

1. You type a message
2. The app sends it to Claude along with the list of available tools
3. Claude decides which tools to call (if any)
4. The MCP client routes each call to the right server
5. Results flow back → Claude generates a response → You see it

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: No module named 'anthropic'` | Run `pip install -r requirements.txt` with venv activated |
| `AuthenticationError` from Anthropic | Check your `ANTHROPIC_API_KEY` in `.env` is valid |
| Weather returns "City not found" | Use English city names: "Mumbai" not "Bombay" |
| Filesystem "Access denied" | The server only allows access within `~/Documents` for security |
| Notes not persisting | Notes are stored in `~/Documents/ai-notes/notes.json`  - check the folder exists |
| `rich` display issues on Windows | Try running in Windows Terminal instead of CMD |
| `mcp dev` not found | Install MCP CLI: `pip install "mcp[cli]"` |

---

## Files

```
lab3-desktop-llm-app/
├── README.md                          # This file
├── app.py                             # Main desktop chat application
├── requirements.txt                   # Python dependencies
├── .env.example                       # Template for API keys
└── servers/
    ├── filesystem_server.py           # Filesystem MCP server (4 tools)
    ├── weather_server.py              # Weather MCP server (2 tools)
    └── notes_server.py                # Notes MCP server (4 tools)
```

---

## Where Notes Are Stored

The notes server saves all notes to:

```
~/Documents/ai-notes/notes.json
```

This file is created automatically on first use. You can back it up, edit it manually, or delete it to start fresh.
