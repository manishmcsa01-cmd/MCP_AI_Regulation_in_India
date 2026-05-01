# 📖 Code Walkthrough — AI Regulation in India MCP Dashboard

## Project Structure

```
Session4.1/
├── mcp_server.py        ← FastMCP server (4 MCP tools)
├── web_app.py           ← Streamlit MCP client + LLM agent
├── ai_regulation_kb.json← Auto-generated knowledge base
├── .env                 ← API key (GEMINI_API_KEY)
├── requirements.txt     ← Dependencies
└── README.md            ← Setup guide
```

---

## 1. `mcp_server.py` — The MCP Server

### Initialization (Lines 11–23)

```python
from fastmcp import FastMCP
from prefab_ui.components import Column, Heading, Text, Button, Separator
from prefab_ui.actions.mcp import CallTool

mcp = FastMCP("AI Regulation India Knowledge Base Server")
KB_FILENAME = "ai_regulation_kb.json"
```

- **`FastMCP`** — creates the MCP server instance. All tools registered on this object are automatically exposed over stdio transport.
- **`prefab_ui.components`** — provides declarative UI component classes (`Column`, `Heading`, `Text`, etc.) used in the dashboard tool.
- **`CallTool`** — a Prefab action that wires button clicks back to MCP tool calls.
- **`KB_FILENAME`** — a module-level constant so all tools share the same file path.

---

### Tool 1 — `fetch_ai_regulation_news` (Lines 29–107)

```python
@mcp.tool()
def fetch_ai_regulation_news() -> str:
    articles = [ { "headline": "...", "summary": "...",
                   "date": "2026-04-28", "source": "India Today" }, ... ]
    return json.dumps(articles, indent=2)
```

**What it does:**
- Decorated with `@mcp.tool()` — registers it as a callable MCP tool.
- Returns a **JSON string** of 6 curated articles from India Today, LiveMint, Economic Times, The Hindu, and PIB India.
- Each article has exactly 4 fields: `headline`, `summary`, `date`, `source`.
- In production, replace the hardcoded list with a live NewsAPI / RSS / BeautifulSoup scrape.

**Why JSON string?** MCP tools exchange data as strings. The caller (LLM agent) passes this string directly to Tool 3.

---

### Tool 2 — `manage_kb_file` (Lines 113–211)

```python
@mcp.tool()
def manage_kb_file(operation: str, new_entries_json: str = "") -> str:
```

**What it does:** A single tool implementing 3 operations via the `operation` parameter:

| `operation` | Behaviour |
|-------------|-----------|
| `"read"` | Opens `ai_regulation_kb.json`; if missing, returns an **empty KB skeleton** (no error) |
| `"append"` | Merges new entries into existing KB; skips any headline already present (deduplication) |
| `"delete"` | Removes the KB file from disk |

**Key design decisions:**

```python
# Deduplication — case-insensitive headline comparison
existing_headlines = {e.get("headline", "").lower() for e in kb["entries"]}
for entry in new_entries:
    if entry["headline"].lower() not in existing_headlines:
        entry["kb_timestamp"] = timestamp   # ← add ingest timestamp
        kb["entries"].append(entry)
```

- Uses a Python **set** for O(1) duplicate lookup.
- Stamps each new entry with `kb_timestamp` (ISO 8601) for auditability.
- The `append` result includes `added` and `skipped_duplicates` counts so the LLM can confirm success in Step 4 → 5 validation.

---

### Tool 3 — `analyze_news_to_insights` (Lines 217–350)

```python
@mcp.tool()
def analyze_news_to_insights(news_json: str) -> str:
```

**What it does:** Converts raw article JSON → structured insight objects using keyword heuristics.

**Three keyword lists drive the analysis:**

```python
RISK_KEYWORDS        = ["fine", "penalty", "deepfake", "mandatory", ...]
OPPORTUNITY_KEYWORDS = ["allocat", "crore", "mission", "G20", "GPAI", ...]
GOVERNANCE_KEYWORDS  = ["MeitY", "TRAI", "RBI", "framework", "audit", ...]
```

**Classification logic:**

```python
risk_score = len([kw for kw in RISK_KEYWORDS if kw in text])
opp_score  = len([kw for kw in OPPORTUNITY_KEYWORDS if kw in text])
gov_score  = len([kw for kw in GOVERNANCE_KEYWORDS if kw in text])

# Primary category = whichever score dominates
primary_category = "Governance & Policy" | "Opportunity" | "Risk & Compliance"

# Risk level = absolute risk keyword count
risk_level = "HIGH" (≥4) | "MEDIUM" (≥2) | "LOW" (<2)
```

**Output per article** (added to `insights` dict):
```json
{
  "primary_category": "Governance & Policy",
  "risk_level": "MEDIUM",
  "key_events": ["Regulatory/Government Action"],
  "risks": ["Compliance burden on businesses"],
  "opportunities": ["Clear regulatory framework reduces uncertainty"],
  "analysis_summary": "[Governance & Policy] ... medium risk profile ..."
}
```

---

### Tool 4 — `render_kb_dashboard` (Lines 356–498)

```python
@mcp.tool(app=True)          # ← "app=True" marks this as a Prefab UI tool
def render_kb_dashboard() -> any:
```

**What it does:** Reads `ai_regulation_kb.json` and builds a Prefab component tree inside a `with Column(...) as view:` context manager.

**`app=True` explained:**
- Regular `@mcp.tool()` returns a text string over MCP.
- `@mcp.tool(app=True)` returns a **serialized Prefab UI component tree** stored in `tool_result.data["view"]`.
- The client must extract this separately from `tool_result.content` (which just says `"[Rendered Prefab UI]"`).

**Dashboard sections built:**
```python
with Column(gap=4) as view:
    Heading("🇮🇳 AI Regulation in India...", level=1)
    Text(f"Total Entries: {total} | Last Updated: {last_updated}")
    Separator()
    Heading("📈 Knowledge Base Overview", level=2)
    # ... Risk counts, category breakdown
    Heading("🕐 Timeline of AI Regulation Events", level=2)
    # ... sorted(entries, key=date, reverse=True) loop
    Heading("⚠️ Risk Indicators", level=2)   # consolidated set
    Heading("💡 Opportunities", level=2)      # consolidated set
    Heading("📰 Source Attribution", level=2) # article counts per source
    Button("🔄 Refresh News & Update KB",
           on_click=CallTool("fetch_ai_regulation_news"))
```

**`CallTool` on buttons** — when a user clicks the button inside a Prefab-capable client, it fires another MCP tool call automatically.

---

## 2. `web_app.py` — The MCP Client + Agent

### Setup & Theming (Lines 13–98)

```python
load_dotenv()
st.set_page_config(page_title="AI Regulation India...", layout="wide")
st.markdown("""<style> .stApp { background: linear-gradient(...) } ... </style>""",
            unsafe_allow_html=True)
```

- `python-dotenv` loads `GEMINI_API_KEY` from `.env` before any Streamlit code runs.
- Custom CSS injects a **dark navy gradient** background, gradient-text title, and blue button hover effects.

### LLM Client Setup (Lines 104–127)

```python
if gemini_key and not api_key:
    openai_client = openai.OpenAI(
        api_key=gemini_key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
    )
    model_name = "gemini-2.5-flash"
```

**Key insight:** Gemini exposes an **OpenAI-compatible REST endpoint**. By pointing the `openai` SDK at Google's URL, the same code works for both Gemini and OpenAI — no extra SDK needed.

---

### Prefab UI Renderer (Lines 132–176)

```python
def render_prefab_ui(node, id_prefix=""):
    component_type = node.get("type")
    children = node.get("children", [])

    if component_type in ["Column", "Div"]:
        for child in children: render_prefab_ui(child, id_prefix)
    elif component_type == "Heading":
        level = node.get("level", 1)
        if level == 1: st.header(text)
        elif level == 2: st.subheader(text)
        elif level == 3: st.markdown(f"##### {text}")
    elif component_type == "Text":    st.write(node.get("content"))
    elif component_type == "Separator": st.divider()
    elif component_type == "Button":
        st.button(label, key=f"{id_prefix}_{label}")   # unique key prevents crashes
```

This is a **recursive tree walker** that translates Prefab's JSON component tree into native Streamlit calls. `id_prefix` is critical — Streamlit raises `DuplicateElementKey` if two buttons have the same key; the prefix namespaces each render context.

---

### System Prompt — Enforcing the 6-Step Workflow (Lines 182–202)

```python
SYSTEM_PROMPT = """
MANDATORY EXECUTION ORDER:
1. fetch_ai_regulation_news         → Get latest news articles
2. manage_kb_file (operation=read)  → Check existing knowledge base
3. analyze_news_to_insights         → Convert raw news → structured insights
4. manage_kb_file (operation=append, new_entries_json=...)  → Merge & persist
5. manage_kb_file (operation=read)  → Re-read to validate persistence
6. render_kb_dashboard              → Render the full Prefab UI dashboard
"""
```

The system prompt acts as **hard-coded agent instructions**. Every conversation begins with this message, ensuring the LLM always follows the correct 6-step CRUD + analysis + UI workflow regardless of how the user phrases their request.

---

### Sidebar (Lines 218–278)

The sidebar reads `ai_regulation_kb.json` **directly from disk** (bypassing MCP) to show live stats without an agent round-trip:

```python
kb_data = json.load(open(kb_path))
st.metric("📰 Total Articles", kb_data["total_entries"])
st.metric("🕒 Last Updated",   kb_data["last_updated"][:19])
```

Two utility buttons reset state:
- **Clear Chat History** → resets `st.session_state.messages` to system-prompt-only.
- **Delete KB File** → removes `ai_regulation_kb.json` from disk.

---

### Chat History Display (Lines 283–316)

```python
for i, msg in enumerate(st.session_state.messages):
    if msg["role"] == "tool":
        with st.expander(f"{tool_emoji} Tool Result: `{tool_name}`"):
            st.json(json.loads(content))    # pretty-printed JSON

        if i in st.session_state.ui_trees:  # ← render stored dashboard
            render_prefab_ui(st.session_state.ui_trees[i], id_prefix=f"history_{i}")
```

Tool results are shown in **collapsible expanders** with emoji-coded headers. If `st.session_state.ui_trees[i]` exists for that message index, the Prefab dashboard is rendered inline below the expander.

---

### Multi-Turn Agentic Loop (Lines 330–470)

```python
async def process_agent_request():
    async with Client("mcp_server.py") as mcp_client:    # starts server as subprocess
        mcp_tools = await mcp_client.list_tools()
        openai_tools = [{"type": "function", "function": {
            "name": t.name, "description": t.description,
            "parameters": t.inputSchema
        }} for t in mcp_tools]

        for turn in range(10):                           # max 10 turns
            response = openai_client.chat.completions.create(
                model=model_name, messages=st.session_state.messages,
                tools=openai_tools
            )
            if not response_message.tool_calls:
                break                                    # LLM finished

            for tool_call in response_message.tool_calls:
                tool_result = await mcp_client.call_tool(
                    function_name, function_args
                )
                # Extract text from CallToolResult.content list
                result_str = "\n".join(c.text for c in tool_result.content)

                # Special case: Prefab tool stores UI in .data["view"]
                if function_name == "render_kb_dashboard":
                    ui_tree = tool_result.data.get("view", {})
                    st.session_state.ui_trees[msg_idx] = ui_tree
                    render_prefab_ui(ui_tree, id_prefix=f"live_{msg_idx}")
```

**How the loop works:**

```
Turn 1: LLM → calls fetch_ai_regulation_news
Turn 2: LLM receives news → calls manage_kb_file(read)
Turn 3: LLM receives KB state → calls analyze_news_to_insights
Turn 4: LLM receives insights → calls manage_kb_file(append)
Turn 5: LLM receives append result → calls manage_kb_file(read) [validation]
Turn 6: LLM sees entry count → calls render_kb_dashboard
Turn 7: LLM has no more tools to call → returns final summary text
```

**Two types of tool results:**
- Standard tools (`content` list with `.text`) → extracted as a string.
- Prefab UI tool (`data["view"]`) → extracted as a dict and stored in `ui_trees` for rendering.

**`async with Client("mcp_server.py")`** — FastMCP Client spawns `mcp_server.py` as a child process and communicates via stdio. When the `async with` block exits, the server process is terminated automatically.

---

## 3. Data Flow — End to End

```
User types prompt
        │
        ▼
web_app.py appends to st.session_state.messages
        │
        ▼
LLM (Gemini 2.5 Flash) decides which tool to call
        │
        ▼
FastMCP Client calls tool on mcp_server.py (via stdio)
        │
  ┌─────┴────────────────────────────────────────┐
  │ Tool 1: returns articles JSON string          │
  │ Tool 2: reads/writes ai_regulation_kb.json    │
  │ Tool 3: returns enriched insights JSON string │
  │ Tool 4: returns Prefab component tree in .data│
  └─────┬────────────────────────────────────────┘
        │
        ▼
Result appended to messages as {"role": "tool", ...}
LLM reads result, decides next tool call → loop continues
        │
        ▼ (after 6 tool calls)
LLM returns final text (no tool_calls) → loop exits
        │
        ▼
web_app.py renders chat history:
  • Tool results in expanders (st.json)
  • Prefab dashboard via render_prefab_ui()
  • Final assistant message in chat bubble
```

---

## 4. Key Design Patterns

| Pattern | Where | Why |
|---------|-------|-----|
| **OpenAI SDK ↔ Gemini** | `web_app.py:118–121` | One SDK for both providers via compatible REST |
| **String-only MCP transport** | All tools return `str` | MCP protocol passes text; JSON is serialized/deserialized at boundaries |
| **Duplicate detection with set** | `mcp_server.py:169` | O(1) lookup vs O(n) list scan |
| **`app=True` for Prefab** | `mcp_server.py:356` | Signals to client that result is in `.data["view"]` not `.content` |
| **`id_prefix` on buttons** | `web_app.py:170` | Prevents Streamlit `DuplicateElementKey` crash on history re-render |
| **System prompt enforcement** | `web_app.py:182` | LLM follows 6-step workflow regardless of user phrasing |
| **Read-after-write validation** | Step 5 of workflow | Confirms persistence before rendering dashboard |
| **Session-state `ui_trees` dict** | `web_app.py:209` | Survives Streamlit re-runs; maps message index → Prefab tree |
