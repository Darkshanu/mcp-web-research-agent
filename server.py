#!/usr/bin/env python3
"""
MCP Web Research Agent (Zero-Dependency Stdio MCP Server)
Converts any webpage into clean LLM-ready Markdown, extracts citations,
and runs live web search without requiring paid API keys.
"""

import html
import json
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser


USER_AGENT = "Mozilla/5.0 (compatible; MCPWebResearchAgent/1.0; +https://github.com/Darkshanu/mcp-web-research-agent)"


class CleanTextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self._skip = False
        self._skip_tags = {"script", "style", "noscript", "svg", "nav", "footer"}
        self.parts = []
        self.links = []
        self._current_href = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self._skip_tags:
            self._skip = True
            return
        if self._skip:
            return
        attr_map = dict(attrs)
        if tag in {"h1", "h2", "h3"}:
            self.parts.append("\n" + "#" * int(tag[1]) + " ")
        elif tag in {"p", "div", "section", "article", "li", "tr", "br"}:
            self.parts.append("\n- " if tag == "li" else "\n")
        elif tag == "a" and "href" in attr_map:
            self._current_href = attr_map["href"]

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self._skip_tags:
            self._skip = False
        elif tag == "a":
            self._current_href = None

    def handle_data(self, data):
        if self._skip:
            return
        text = " ".join(data.split())
        if not text:
            return
        self.parts.append(text + " ")
        if self._current_href and self._current_href.startswith("http"):
            self.links.append({"text": text[:120], "url": self._current_href})


def fetch_url_markdown(url: str, max_chars: int = 12000) -> dict:
    if not url.startswith(("http://", "https://")):
        raise ValueError("URL must start with http:// or https://")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    parser = CleanTextParser()
    parser.feed(raw)
    body = html.unescape("".join(parser.parts))
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    return {
        "url": url,
        "chars": min(len(body), max_chars),
        "markdown": body[:max_chars],
        "links": parser.links[:25],
    }


def search_duckduckgo(query: str, max_results: int = 8) -> dict:
    q = urllib.parse.quote_plus(query)
    url = f"https://html.duckduckgo.com/html/?q={q}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        page = resp.read().decode("utf-8", errors="replace")
    pattern = re.compile(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S)
    results = []
    for href, title in pattern.findall(page):
        clean_title = html.unescape(re.sub(r"<[^>]+>", "", title)).strip()
        parsed = urllib.parse.urlparse(href)
        qs = urllib.parse.parse_qs(parsed.query)
        target = qs.get("uddg", [href])[0]
        if target.startswith("http") and clean_title:
            results.append({"title": clean_title, "url": target})
        if len(results) >= max_results:
            break
    return {"query": query, "count": len(results), "results": results}


TOOLS = [
    {
        "name": "web_fetch_markdown",
        "description": "Fetch any public URL and convert it to clean Markdown plus citation links.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "HTTP/HTTPS URL to fetch"},
                "max_chars": {"type": "integer", "default": 12000},
            },
            "required": ["url"],
        },
    },
    {
        "name": "web_search",
        "description": "Search the live web via DuckDuckGo HTML and return top clean URLs & titles.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "max_results": {"type": "integer", "default": 8},
            },
            "required": ["query"],
        },
    },
]


def handle_request(req: dict) -> dict | None:
    method = req.get("method")
    req_id = req.get("id")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "mcp-web-research-agent", "version": "1.0.0"},
        }
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = req.get("params", {})
        name = params.get("name")
        args = params.get("arguments", {})
        try:
            if name == "web_fetch_markdown":
                data = fetch_url_markdown(args["url"], int(args.get("max_chars", 12000)))
            elif name == "web_search":
                data = search_duckduckgo(args["query"], int(args.get("max_results", 8)))
            else:
                raise ValueError(f"Unknown tool: {name}")
            result = {"content": [{"type": "text", "text": json.dumps(data, indent=2)}]}
        except Exception as exc:
            result = {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True}
    else:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            resp = handle_request(req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            sys.stderr.write(f"MCP error: {exc}\n")


if __name__ == "__main__":
    main()
