# MCP Labs - Model Context Protocol Hands-On Labs

A collection of executable, step-by-step labs for building real-world MCP (Model Context Protocol) integrations  - from a GitHub MCP server to enterprise-grade multi-tool AI agents.

## Labs Overview

| Lab | What You Build | Key Skills |
|-----|---------------|------------|
| [Lab 1](./lab1-github-mcp-server/) | GitHub MCP Server | MCP fundamentals, tool creation, Claude Desktop integration |
| [Lab 2](./lab2-enterprise-mcp/) | Enterprise MCP (Slack + DB + Google Drive) | Multi-server architecture, enterprise integrations, unified agent |
| [Lab 3](./lab3-desktop-llm-app/) | Desktop LLM App with MCP | Desktop AI apps, multi-server client, Rich terminal UI |
| [Lab 4](./lab4-aws-cloud-mcp/) | AWS Cloud MCP on EC2 | AWS EC2/S3 management, remote SSE deployment, IAM roles, Claude Desktop remote |

## Prerequisites

Before starting any lab, make sure you have:

- **Python 3.10+**  - [Download](https://www.python.org/downloads/)
- **Git**  - [Download](https://git-scm.com/downloads)
- **A code editor**  - VS Code or Cursor recommended
- **Claude Desktop** (optional, for connecting servers to Claude)  - [Download](https://claude.ai/download)

Verify your setup:

```bash
python --version    # Should be 3.10+
git --version       # Any recent version
```

## Quick Start

Each lab is self-contained. Pick any lab and follow its README:

```bash
# Lab 1 - GitHub MCP Server
cd lab1-github-mcp-server
cat README.md

# Lab 2 - Enterprise MCP Integration
cd lab2-enterprise-mcp
cat README.md

# Lab 3 - Desktop LLM App
cd lab3-desktop-llm-app
cat README.md

# Lab 4 - AWS Cloud MCP on EC2
cd lab4-aws-cloud-mcp
cat README.md
```

## Project Structure

```
MCP-Labs/
├── README.md                          # This file
├── lab1-github-mcp-server/            # Lab 1: GitHub MCP Server
│   ├── README.md
│   ├── server.py                      # The MCP server (6 tools)
│   ├── requirements.txt
│   └── .env.example
├── lab2-enterprise-mcp/               # Lab 2: Enterprise Integration
│   ├── README.md
│   ├── agent.py                       # Unified agent connecting all servers
│   ├── requirements.txt
│   ├── .env.example
│   ├── slack-server/
│   │   └── slack_server.py            # Slack MCP server (4 tools)
│   ├── database-server/
│   │   └── database_server.py         # PostgreSQL MCP server (4 tools)
│   └── drive-server/
│       └── drive_server.py            # Google Drive MCP server (4 tools)
├── lab3-desktop-llm-app/              # Lab 3: Desktop LLM App
│   ├── README.md
│   ├── app.py                         # Desktop chat app
│   ├── requirements.txt
│   ├── .env.example
│   └── servers/
│       ├── filesystem_server.py       # Filesystem MCP server (4 tools)
│       ├── weather_server.py          # Weather MCP server (2 tools)
│       └── notes_server.py            # Notes MCP server (4 tools)
└── lab4-aws-cloud-mcp/                # Lab 4: AWS Cloud MCP on EC2
    ├── README.md
    ├── server.py                      # AWS MCP server (15 tools)
    ├── requirements.txt
    ├── .env.example
    ├── ec2-setup.sh                   # Automated EC2 setup script
    ├── systemd-service.conf           # Keep server running as service
    └── nginx-proxy.conf               # Nginx reverse proxy for HTTPS
```

## Companion Notes

Full deep-dive notes, architecture diagrams, and enterprise blueprints are available on Notion:

**[MCP Deep Dive - Architecture, Agents & Enterprise Labs](https://www.notion.so/360701731377811789dadb09d339b9df)**

Covers:
- MCP Fundamentals & Architecture
- MCP Servers & Clients  - How They Really Work
- How AI Agents Use MCP in Real-Time
- Enterprise Blueprint  - Building MCP for Your Company
- AWS Cloud MCP  - Deploy on EC2 and Connect Remotely
