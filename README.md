# 🇮🇳 AI Regulation in India — MCP Knowledge Base Dashboard

An **agentic AI system** built on **FastMCP + Prefab UI + Streamlit** that autonomously fetches, analyzes, and persists news about AI regulation in India — then renders a rich interactive dashboard.

> 📖 **New to this project?** Start with [code_walkthrough.md](./code_walkthrough.md) for a detailed, line-by-line explanation of every file.

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────┐
│  Streamlit Web App (web_app.py)  — MCP CLIENT + LLM Agent    │
│  • Gemini / OpenAI via OpenAI-compatible API                 │
│  • FastMCP Client (stdio subprocess)                         │
│  • Multi-turn agentic loop (up to 10 turns)                  │
│  • Prefab UI Renderer + Dark-themed Dashboard                │
└──────────────────────┬───────────────────────────────────────┘
                        │ stdio transport
┌──────────────────────▼───────────────────────────────────────┐
│  MCP Server (mcp_server.py) — 4 MCP Tools                    │
│  Tool 1: fetch_ai_regulation_news   ← Internet Tool         │
│  Tool 2: manage_kb_file             ← File CRUD Tool         │
│  Tool 3: analyze_news_to_insights   ← Analysis Tool         │
│  Tool 4: render_kb_dashboard        ← Prefab UI Tool         │
└──────────────────────────────────────────────────────────────┘
                        │ reads/writes
                ┌───────▼────────┐
                │ ai_regulation  │
                │    _kb.json    │
                └────────────────┘
```

---

## ⚡ 6-Step Mandatory Agent Workflow

The LLM agent is instructed to execute **all 6 steps in order**:

| Step | MCP Tool | Purpose |
|------|----------|---------|
| 1 | `fetch_ai_regulation_news` | Get latest articles (India Today, LiveMint, ET, etc.) |
| 2 | `manage_kb_file(read)` | Check existing knowledge base |
| 3 | `analyze_news_to_insights` | Structure data: events, risks, opportunities |
| 4 | `manage_kb_file(append)` | Persist insights — no duplicate headlines |
| 5 | `manage_kb_file(read)` | **Read-after-write validation** |
| 6 | `render_kb_dashboard` | Prefab UI dashboard with timeline + indicators |

---

## 🛠️ Setup

### 1. Prerequisites

```bash
# Ensure you're in the Session4.1 conda environment or have fastmcp installed
pip install -r requirements.txt
```

### 2. Configure API Key

Edit the `.env` file in `Session4.1/`:
```env
GEMINI_API_KEY=AIzaSyYourGeminiKeyHere
# OR
OPENAI_API_KEY=sk-YourOpenAIKeyHere
```

### 3. Launch the Web App

```bash
cd c:\manish\SchoolOfAI\Session4.1

# Using the mcp conda environment (recommended):
C:\Users\Manish.Kapoor\AppData\Local\anaconda3\envs\mcp\python.exe -m streamlit run web_app.py

# Or if streamlit is in PATH:
streamlit run web_app.py
```

This will open at **http://localhost:8502** (or 8501 if no other Streamlit app is running)

---

## 🎯 Example Prompts

### Full 6-Step Workflow (Recommended)
```
Fetch the latest AI regulation news from India, 
update the knowledge base, and show me the full dashboard.
```

### Alternative Phrasing
```
Run the complete workflow: fetch news, analyze insights, 
update the knowledge base file, validate, and render the dashboard.
```

### Just View the Dashboard
```
Show me the AI regulation knowledge base dashboard.
```

---

## 📁 File Structure

```
Session4.1/
├── mcp_server.py           ← FastMCP server with 4 tools
├── web_app.py              ← Streamlit MCP client + agent
├── code_walkthrough.md     ← Line-by-line code explanation
├── ai_regulation_kb.json   ← Auto-generated knowledge base (git-ignored)
├── .env                    ← API keys — git-ignored, never committed
├── .gitignore              ← Excludes .env, KB JSON, pycache
├── requirements.txt        ← Python dependencies
└── README.md               ← This file
```

---

## 📊 Dashboard Features

The Prefab UI dashboard includes:
- **📈 KB Overview** — Total entries, last updated, entry counts
- **⚠️ Risk Distribution** — 🔴 High / 🟡 Medium / 🟢 Low risk counts
- **🕐 Timeline** — Chronological events with risk badges, source attribution
- **💡 Opportunities** — Consolidated strategic opportunities
- **📰 Source Attribution** — Articles per news source
- **🔧 Action Buttons** — Refresh and re-run tools from the dashboard

---

## 🔍 Troubleshooting

| Error | Fix |
|-------|-----|
| `Connection closed` | The MCP server crashed on startup. Run `py -3 mcp_server.py` to see the error. |
| `No API Key found` | Add `GEMINI_API_KEY=...` to the `.env` file and restart Streamlit. |
| `Module not found: fastmcp` | Run `pip install "fastmcp[apps]"` |
| Dashboard not visible | The dashboard renders *inside the chat* — scroll down after the tool result. |

---

## 🧠 Knowledge Base Schema

```json
{
  "knowledge_base": "AI Regulation in India",
  "last_updated": "2026-05-01T07:00:00",
  "total_entries": 6,
  "entries": [
    {
      "headline": "...",
      "summary": "...",
      "date": "2026-04-28",
      "source": "India Today",
      "kb_timestamp": "2026-05-01T07:00:00",
      "insights": {
        "primary_category": "Governance & Policy",
        "risk_level": "MEDIUM",
        "key_events": ["Regulatory/Government Action"],
        "risks": ["Compliance burden on businesses"],
        "opportunities": ["Government funding available for AI development"],
        "analysis_summary": "..."
      }
    }
  ]
}
```
