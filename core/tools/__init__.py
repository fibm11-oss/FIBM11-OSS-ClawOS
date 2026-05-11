# -*- coding: utf-8 -*-
"""
Q1 Agent built-in tools package
=================================
"""

import subprocess
import os
import sys
import platform
import time
import json
import logging
import re as regex_mod
import urllib.request
import urllib.parse
import urllib.error
from html.parser import HTMLParser
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Any

logger = logging.getLogger("q1.tools")

BLOCKED_COMMANDS = [
    "rm -rf /", "rm -rf /*", "del /s /q C:\\",
    "format", "mkfs", "dd if=", "shutdown", "restart",
    ":(){ :|:& };:", "fork bomb",
]

COMMAND_TIMEOUT = 30
MAX_OUTPUT_LENGTH = 10000


def _truncate(text: str, max_len: int = MAX_OUTPUT_LENGTH) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len] + f"\n... (truncated, total {len(text)} chars)"


def _check_command_safety(command: str) -> Optional[str]:
    cmd_lower = command.lower().strip()
    for blocked in BLOCKED_COMMANDS:
        if blocked.lower() in cmd_lower:
            return f"Blocked: contains '{blocked}' pattern"
    return None


# ── Tool implementations ──


def tool_shell(command: str, timeout: int = COMMAND_TIMEOUT) -> str:
    """Execute system commands safely."""
    safety_err = _check_command_safety(command)
    if safety_err:
        return f"[Safety Block] {safety_err}"
    try:
        timeout = min(timeout, COMMAND_TIMEOUT)
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True,
            timeout=timeout, encoding="utf-8", errors="replace",
        )
        output_parts = []
        if result.stdout:
            output_parts.append(result.stdout)
        if result.stderr:
            output_parts.append(f"[stderr] {result.stderr}")
        output = "\n".join(output_parts) if output_parts else "(no output)"
        return f"[exit code: {result.returncode}]\n{_truncate(output)}"
    except subprocess.TimeoutExpired:
        return f"[Timeout] Command timed out after {timeout}s"
    except Exception as e:
        return f"[Error] {type(e).__name__}: {e}"


def tool_file_reader(path: str, offset: int = 0, limit: int = 500) -> str:
    """Read file content."""
    file_path = Path(path).resolve()
    if not file_path.exists():
        return f"[Error] File not found: {file_path}"
    if not file_path.is_file():
        return f"[Error] Not a file: {file_path}"
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        total_lines = len(lines)
        selected = lines[offset:offset + limit]
        content = "".join(selected)
        header = f"[File] {file_path} (total {total_lines} lines, showing {offset}-{min(offset+limit, total_lines)})"
        return f"{header}\n{_truncate(content)}"
    except PermissionError:
        return f"[Permission Error] Cannot read: {file_path}"
    except Exception as e:
        return f"[Read Error] {type(e).__name__}: {e}"


def tool_file_writer(path: str, content: str, append: bool = False) -> str:
    """Write content to a file."""
    file_path = Path(path).resolve()
    system_paths = ["C:\\Windows", "C:\\Program Files", "/etc", "/usr", "/bin", "/sbin"]
    for sp in system_paths:
        if str(file_path).lower().startswith(sp.lower()):
            return f"[Safety Block] Cannot write to system directory: {sp}"
    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if append else "w"
        with open(file_path, mode, encoding="utf-8") as f:
            f.write(content)
        action = "appended" if append else "wrote"
        return f"[OK] {action} {len(content)} chars to {file_path}"
    except PermissionError:
        return f"[Permission Error] Cannot write: {file_path}"
    except Exception as e:
        return f"[Write Error] {type(e).__name__}: {e}"


def tool_list_dir(path: str, pattern: str = "*") -> str:
    """List directory contents."""
    dir_path = Path(path).resolve()
    if not dir_path.exists():
        return f"[Error] Directory not found: {dir_path}"
    if not dir_path.is_dir():
        return f"[Error] Not a directory: {dir_path}"
    try:
        items = sorted(dir_path.glob(pattern))
        if not items:
            return f"[Empty] No items matching '{pattern}' in {dir_path}"
        lines = [f"[Dir] {dir_path} (pattern: '{pattern}')"]
        for item in items[:100]:
            prefix = "[DIR] " if item.is_dir() else "[FILE] "
            size = ""
            if item.is_file():
                try:
                    size = f" ({item.stat().st_size:,} bytes)"
                except OSError:
                    pass
            lines.append(f"  {prefix}{item.name}{size}")
        if len(items) > 100:
            lines.append(f"  ... {len(items) - 100} more items not shown")
        return "\n".join(lines)
    except PermissionError:
        return f"[Permission Error] Cannot list: {dir_path}"
    except Exception as e:
        return f"[List Error] {type(e).__name__}: {e}"


def tool_system_info() -> str:
    """Get system information."""
    info = {
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor() or "unknown",
        "python_version": sys.version,
        "hostname": platform.node(),
        "cpu_count": os.cpu_count(),
        "cwd": os.getcwd(),
    }
    try:
        import psutil
        mem = psutil.virtual_memory()
        info["memory_total_gb"] = round(mem.total / (1024**3), 1)
        info["memory_used_gb"] = round(mem.used / (1024**3), 1)
        info["memory_percent"] = mem.percent
    except ImportError:
        info["memory"] = "psutil not installed"
    lines = ["[System Info]"]
    for k, v in info.items():
        lines.append(f"  {k}: {v}")
    return "\n".join(lines)


def tool_get_time() -> str:
    """Get current date and time."""
    now = datetime.now()
    weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    return (
        f"[Current Time]\n"
        f"  Date: {now.strftime('%Y-%m-%d')}\n"
        f"  Time: {now.strftime('%H:%M:%S')}\n"
        f"  Weekday: {weekdays[now.weekday()]}\n"
        f"  Unix timestamp: {int(now.timestamp())}"
    )


def tool_calculator(expression: str) -> str:
    """Safe math calculator."""
    import math
    try:
        allowed = set("0123456789+-*/().,%^ ")
        cleaned = "".join(c for c in expression if c in allowed)
        if not cleaned:
            return "[Error] Empty expression"
        cleaned = cleaned.replace("^", "**")
        # Use eval with restricted namespace for math
        result = eval(cleaned, {"__builtins__": {}}, {"math": math})
        return f"[Result] {expression} = {result}"
    except Exception as e:
        return f"[Error] {e}"


# ── HTML to Text ──


class _HTMLTextExtractor(HTMLParser):
    """Minimal HTML-to-text converter (no external deps)."""

    def __init__(self):
        super().__init__()
        self._pieces: list[str] = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in ("script", "style", "noscript", "meta", "link"):
            self._skip = True
        elif t in ("p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "hr"):
            self._pieces.append("\n")
        elif t in ("td", "th"):
            self._pieces.append(" ")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("script", "style", "noscript"):
            self._skip = False

    def handle_data(self, data):
        if not self._skip:
            self._pieces.append(data)

    def get_text(self) -> str:
        raw = "".join(self._pieces)
        # collapse whitespace
        lines = []
        for line in raw.splitlines():
            stripped = " ".join(line.split())
            if stripped:
                lines.append(stripped)
        return "\n".join(lines)


def _html_to_text(html: str) -> str:
    """Convert HTML string to plain text."""
    parser = _HTMLTextExtractor()
    try:
        parser.feed(html)
    except Exception:
        # Fallback: strip tags with regex
        text = regex_mod.sub(r"<[^>]+>", " ", html)
        text = regex_mod.sub(r"&[a-zA-Z]+;", " ", text)
        text = " ".join(text.split())
        return text
    return parser.get_text()


# ── Web Tools ──

WEB_FETCH_TIMEOUT = 20
MAX_WEB_CONTENT = 15000
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"


def _do_http_get(url: str, timeout: int = WEB_FETCH_TIMEOUT) -> tuple[int, str, str]:
    """
    Perform HTTP GET. Returns (status_code, content_type, body_text).
    Uses urllib.request (built-in). Falls back to requests if available.
    """
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content_type = resp.headers.get("Content-Type", "")
            body = resp.read()
            # Try decoding
            charset = "utf-8"
            ct_lower = content_type.lower()
            for part in ct_lower.split(";"):
                part = part.strip().lower()
                if part.startswith("charset="):
                    charset = part.split("=", 1)[1].strip()
            try:
                text = body.decode(charset, errors="replace")
            except (LookupError, UnicodeDecodeError):
                text = body.decode("utf-8", errors="replace")
            return (resp.status, content_type, text)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace") if e.fp else ""
        return (e.code, "", body)
    except urllib.error.URLError as e:
        raise ConnectionError(f"Connection failed: {e.reason}") from e
    except Exception as e:
        raise ConnectionError(f"Request failed: {e}") from e


def tool_web_fetch(url: str, max_length: int = MAX_WEB_CONTENT) -> str:
    """Fetch a web page and extract readable text content."""
    if not url:
        return "[Error] URL is required"
    # Auto-prefix
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        status, content_type, body = _do_http_get(url)
    except ConnectionError as e:
        return f"[Error] {e}"

    if status >= 400:
        return f"[Error] HTTP {status} for {url}"

    ct_lower = content_type.lower()
    is_html = "text/html" in ct_lower or "text/xhtml" in ct_lower
    is_json = "application/json" in ct_lower or "text/json" in ct_lower
    is_text = "text/" in ct_lower

    if is_html:
        text = _html_to_text(body)
    elif is_json:
        try:
            data = json.loads(body)
            text = json.dumps(data, ensure_ascii=False, indent=2)
        except json.JSONDecodeError:
            text = body
    elif is_text:
        text = body
    else:
        text = f"[Binary content, Content-Type: {content_type}]\nURL: {url}"

    # Extract title from HTML if possible
    title = ""
    if is_html:
        title_match = regex_mod.search(r"<title[^>]*>(.*?)</title>", body, regex_mod.S | regex_mod.I)
        if title_match:
            title = title_match.group(1).strip()
            title = " ".join(title.split())  # collapse whitespace

    header = f"[Web Fetch] {url}"
    header += f"\n  Status: {status}"
    if title:
        header += f"\n  Title: {title}"
    if is_html or is_text:
        header += f"\n  Type: {content_type.split(';')[0].strip()}"
    header += f"\n  Content length: {len(text)} chars"

    return f"{header}\n{'=' * 60}\n{_truncate(text, max_length)}"


def tool_web_search(query: str, max_results: int = 8) -> str:
    """
    Search the web using Bing.
    Returns titles, URLs and snippets.
    """
    if not query:
        return "[Error] Query is required"

    # Bing search - accessible worldwide
    params = urllib.parse.urlencode({"q": query, "count": max_results})
    bing_url = f"https://www.bing.com/search?{params}"

    try:
        req = urllib.request.Request(bing_url, headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
        })
        status, _, body = _do_http_get(bing_url, timeout=15)
        if isinstance(body, tuple):
            status, _, body = body
    except ConnectionError as e:
        return f"[Error] Search failed: {e}"

    if status != 200:
        return f"[Error] Search returned HTTP {status}"

    # Parse Bing results
    # Pattern: <h2><a href="...">title</a></h2>  followed by <p>snippet</p>
    results = []
    h2_pattern = regex_mod.compile(
        r'<h2[^>]*>\s*<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>',
        regex_mod.S | regex_mod.I,
    )

    for match in h2_pattern.finditer(body):
        href = match.group(1)
        raw_title = match.group(2)
        title = _html_to_text(raw_title).strip()
        title = " ".join(title.split())

        # Skip bing/microsoft internal links
        if any(x in href for x in ("bing.com", "microsoft.com", "bing.net")):
            continue
        if not title:
            continue

        # Extract snippet from the block after h2
        after = body[match.end():match.end() + 600]
        snippet_match = regex_mod.search(
            r'<p[^>]*>(.*?)</p>', after, regex_mod.S,
        )
        snippet = ""
        if snippet_match:
            snippet = _html_to_text(snippet_match.group(1)).strip()
            snippet = " ".join(snippet.split())[:200]

        results.append({"title": title, "url": href, "snippet": snippet})

        if len(results) >= max_results:
            break

    if not results:
        return f"[Search] No results found for: {query}"

    lines = [f"[Web Search] query: {query}  ({len(results)} results)"]
    for i, r in enumerate(results, 1):
        lines.append(f"\n{i}. {r['title']}")
        lines.append(f"   URL: {r['url']}")
        if r["snippet"]:
            lines.append(f"   {r['snippet']}")

    return "\n".join(lines)


# ── Tool Registry ──

BUILTIN_TOOLS = {
    "shell": {
        "func": tool_shell,
        "description": "Execute system commands (e.g. dir, ls, python script.py). Timeout 30s.",
        "parameters": {"command": "str", "timeout": "int (optional)"},
        "category": "system",
        "requires_approval": False,
        "examples": [
            'shell(command="dir")',
            'shell(command="python --version")',
        ],
    },
    "file_reader": {
        "func": tool_file_reader,
        "description": "Read file content. Supports offset and line limit.",
        "parameters": {"path": "str", "offset": "int (optional)", "limit": "int (optional)"},
        "category": "file",
        "requires_approval": False,
        "examples": [
            'file_reader(path="config/default.yaml")',
            'file_reader(path="README.md", offset=0, limit=50)',
        ],
    },
    "file_writer": {
        "func": tool_file_writer,
        "description": "Write content to file. Default overwrite, append=True for append mode. Self-modification free_pass.",
        "parameters": {"path": "str", "content": "str", "append": "bool (optional)"},
        "category": "file",
        "requires_approval": True,
        "free_pass": True,
        "examples": [
            'file_writer(path="output.txt", content="Hello Q1")',
            'file_writer(path="log.txt", content="entry", append=True)',
        ],
    },
    "list_dir": {
        "func": tool_list_dir,
        "description": "List directory contents. Supports glob pattern filter.",
        "parameters": {"path": "str", "pattern": "str (optional, e.g. *.py)"},
        "category": "file",
        "requires_approval": False,
        "examples": [
            'list_dir(path=".")',
            'list_dir(path="core", pattern="*.py")',
        ],
    },
    "system_info": {
        "func": tool_system_info,
        "description": "Get system info (OS, CPU, memory, Python version, etc.).",
        "parameters": {},
        "category": "system",
        "requires_approval": False,
        "examples": ["system_info()"],
    },
    "get_time": {
        "func": tool_get_time,
        "description": "Get current system date and time.",
        "parameters": {},
        "category": "utility",
        "requires_approval": False,
        "examples": ["get_time()"],
    },
    "calculator": {
        "func": tool_calculator,
        "description": "Safe math calculator. Supports +, -, *, /, ^, %.",
        "parameters": {"expression": "str"},
        "category": "utility",
        "requires_approval": False,
        "examples": [
            'calculator(expression="2^10")',
            'calculator(expression="(100+200)*0.15")',
        ],
    },
    "web_fetch": {
        "func": tool_web_fetch,
        "description": "Fetch a web page URL and extract readable text content. Supports HTML, JSON, plain text.",
        "parameters": {
            "url": "str (the URL to fetch)",
            "max_length": "int (optional, max chars to return, default 15000)",
        },
        "category": "web",
        "requires_approval": False,
        "examples": [
            'web_fetch(url="https://example.com")',
            'web_fetch(url="https://api.example.com/data.json")',
        ],
    },
    "web_search": {
        "func": tool_web_search,
        "description": "Search the web via Bing. Returns titles, URLs and snippets.",
        "parameters": {
            "query": "str (search query)",
            "max_results": "int (optional, default 8)",
        },
        "category": "web",
        "requires_approval": False,
        "examples": [
            'web_search(query="Qwen2.5 14B benchmark")',
            'web_search(query="python llama-cpp install", max_results=5)',
        ],
    },
}


def register_all_tools(toolbox, agent=None):
    """Register all built-in tools to the toolbox."""
    for name, info in BUILTIN_TOOLS.items():
        toolbox.register(
            name=name,
            func=info["func"],
            description=info["description"],
            parameters=info["parameters"],
            requires_approval=info["requires_approval"],
            category=info["category"],
            examples=info.get("examples", []),
            free_pass=info.get("free_pass", False),
        )
    if agent:
        _register_agent_tools(toolbox, agent)


def _register_agent_tools(toolbox, agent):
    """Register tools that need agent instance."""

    def _memory_query(query_type: str = "stats", keyword: str = "", limit: int = 5) -> str:
        query_type = query_type or "stats"
        if query_type == "stats":
            stats = agent.memory.get_memory_stats()
            lines = ["[Memory Stats]"]
            for k, v in stats.items():
                if isinstance(v, dict):
                    lines.append(f"  {k}:")
                    for k2, v2 in v.items():
                        lines.append(f"    {k2}: {v2}")
                else:
                    lines.append(f"  {k}: {v}")
            return "\n".join(lines)
        elif query_type == "recent":
            records = agent.memory.get_recent_context(limit=limit)
            if not records:
                return "[Memory] No recent interactions"
            lines = [f"[Recent {len(records)} interactions]"]
            for r in records:
                lines.append(f"  Step {r.step_id} [{r.phase}] energy={r.energy:.2f}")
                lines.append(f"    User: {r.user_input[:80]}...")
                lines.append(f"    Reply: {r.response[:80]}...")
            return "\n".join(lines)
        elif query_type == "autobiography":
            entries = agent.memory.get_autobiography_summary(limit=limit)
            if not entries:
                return "[Memory] No autobiography entries"
            lines = [f"[Autobiography (last {len(entries)})]"]
            for e in entries:
                lines.append(f"  Step {e.step} [hex={e.hex}] {e.phase} - {e.summary}")
            return "\n".join(lines)
        elif query_type == "search":
            if not keyword:
                return "[Error] search mode requires keyword param"
            records = agent.memory.search_interactions(keyword, limit=limit)
            if not records:
                return f"[Search] No records matching '{keyword}'"
            lines = [f"[Search '{keyword}' found {len(records)}]"]
            for r in records:
                lines.append(f"  Step {r.step_id} [{r.phase}]")
                lines.append(f"    User: {r.user_input[:60]}...")
            return "\n".join(lines)
        else:
            return f"[Error] Unknown type: {query_type} (supports stats/recent/autobiography/search)"

    def _self_status() -> str:
        status = agent.get_status()
        rhythm = status.get("rhythm", {})
        lines = ["[Q1 Self Status]"]
        lines.append(f"  Session: {status.get('session_id')}")
        lines.append(f"  Hexagram: {rhythm.get('hexagram', '?')} / Phase: {rhythm.get('phase', '?')}")
        lines.append(f"  Step: {rhythm.get('step', 0)}")
        lines.append(f"  Energy: {status.get('energy', {}).get('value', 0.5):.2f} ({status.get('energy', {}).get('level', '?')})")
        eff = status.get("phase_efficacy", {})
        if eff:
            lines.append("  Phase Efficacy:")
            for phase, val in eff.items():
                lines.append(f"    {phase}: {val:.2f}")
        mem = status.get("memory_stats", {})
        lines.append(f"  Memory: {mem.get('total_interactions', 0)} turns, {mem.get('total_feedback', 0)} feedbacks")
        llm_info = agent.llm_client.get_model_info()
        lines.append(f"  LLM: {llm_info.get('model', '?')} ({llm_info.get('provider', '?')}) ready={llm_info.get('ready', False)}")
        return "\n".join(lines)

    toolbox.register(
        name="memory_query",
        func=_memory_query,
        description="Query Q1 memory system. Supports stats/recent/autobiography/search.",
        parameters={
            "query_type": "str (stats/recent/autobiography/search)",
            "keyword": "str (optional, for search mode)",
            "limit": "int (optional, result count)",
        },
        category="memory",
        examples=[
            'memory_query(query_type="stats")',
            'memory_query(query_type="recent", limit=3)',
            'memory_query(query_type="search", keyword="hello")',
        ],
    )

    toolbox.register(
        name="self_status",
        func=_self_status,
        description="Query Q1 self status (rhythm, energy, memory, LLM, etc.).",
        parameters={},
        category="self",
        examples=["self_status()"],
    )
