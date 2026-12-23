# MCP Web Research Agent

Autonomous, **zero-dependency** Python Model Context Protocol (MCP) server for **Deep Web Research, Live Search & URL-to-Markdown Extraction** — works with **Claude Desktop, Cursor, Windsurf & Antigravity** with **zero paid API keys**.

## Features
- **`web_search`** — Runs live DuckDuckGo HTML web search and returns clean titles & target URLs.
- **`web_fetch_markdown`** — Strips scripts/styles/boilerplate and converts any public webpage into LLM-ready Markdown + citation links.
- **Zero Pip Dependencies** — Built cleanly with Python 3 standard library (`urllib`, `html.parser`, `json`).
- **Stdio JSON-RPC (`2024-11-05`)** — Ready to plug into any MCP-compatible AI coding or research client.

## Quick Start

```bash
git clone https://github.com/Darkshanu/mcp-web-research-agent.git
cd mcp-web-research-agent
python3 server.py
```

### Add to Claude Desktop / Cursor MCP Config

```json
{
  "mcpServers": {
    "web-research-agent": {
      "command": "python3",
      "args": ["/path/to/mcp-web-research-agent/server.py"]
    }
  }
}
```

## License
MIT — Built by [@Darkshanu](https://github.com/Darkshanu) | More Free AI Tools at [darkshanu.github.io](https://darkshanu.github.io)
