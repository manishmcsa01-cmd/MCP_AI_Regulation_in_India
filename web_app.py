"""
AI Regulation in India — MCP Agentic Web Dashboard
====================================================
Streamlit-based MCP client that orchestrates a 6-step agentic workflow:
  Step 1: fetch_ai_regulation_news (Internet Tool)
  Step 2: manage_kb_file(read)    (File CRUD - Check KB)
  Step 3: analyze_news_to_insights (Analysis Tool)
  Step 4: manage_kb_file(append)  (File CRUD - Update KB)
  Step 5: manage_kb_file(read)    (File CRUD - Validate)
  Step 6: render_kb_dashboard     (Prefab UI Tool)
"""

import streamlit as st
import asyncio
import os
import json
from dotenv import load_dotenv
from fastmcp import Client
import openai

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------
load_dotenv()

st.set_page_config(
    page_title="AI Regulation India — MCP Knowledge Base",
    page_icon="🇮🇳",
    layout="wide"
)

# Custom CSS for premium dark look
st.markdown("""
<style>
    /* Main background */
    .stApp {
        background: linear-gradient(135deg, #0a0a1a 0%, #0d1b2a 50%, #0a1628 100%);
        color: #e0e6f0;
    }
    /* Title styling */
    h1 { 
        background: linear-gradient(90deg, #4fc3f7, #29b6f6, #0288d1);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2rem !important;
        font-weight: 800 !important;
    }
    /* Sidebar */
    .css-1d391kg { background: #0d1b2a; }
    /* Chat messages */
    .stChatMessage { border-radius: 12px; }
    /* Status boxes */
    .stStatus { border-radius: 10px; border: 1px solid #1e3a5f; }
    /* Containers */
    .stContainer { border: 1px solid #1e3a5f; border-radius: 12px; }
    /* Metrics */
    .stMetric { background: rgba(29, 78, 137, 0.2); border-radius: 8px; padding: 10px; }
    /* Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #0288d1, #0277bd);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        background: linear-gradient(90deg, #0277bd, #01579b);
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(2, 136, 209, 0.4);
    }
    /* Expander */
    .streamlit-expanderHeader { color: #4fc3f7 !important; }
    /* Divider */
    hr { border-color: #1e3a5f !important; }
    /* Info boxes */
    .stInfo { background: rgba(2, 136, 209, 0.1); border-color: #0288d1; }
    .stSuccess { background: rgba(0, 200, 83, 0.1); border-color: #00c853; }
    .stWarning { background: rgba(255, 171, 0, 0.1); border-color: #ffab00; }
    .stError { background: rgba(244, 67, 54, 0.1); border-color: #f44336; }
    /* Code blocks */
    code { background: #1a2744 !important; color: #4fc3f7 !important; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
col_logo, col_title = st.columns([1, 8])
with col_logo:
    st.markdown("# 🇮🇳")
with col_title:
    st.title("AI Regulation in India — MCP Knowledge Base Dashboard")

st.markdown(
    "**Agentic AI system** that fetches, analyzes, and persists AI regulation news "
    "using an MCP server with 4 specialized tools: Internet, File CRUD, Analysis & Prefab UI."
)
st.divider()

# ---------------------------------------------------------------------------
# API Key Configuration
# ---------------------------------------------------------------------------
api_key = os.getenv("OPENAI_API_KEY")
gemini_key = os.getenv("GEMINI_API_KEY")

if not api_key and not gemini_key:
    st.warning("⚠️ No API Key found in `.env` file. Please add `GEMINI_API_KEY` or `OPENAI_API_KEY`.")
    manual_key = st.text_input("Or enter your API Key here:", type="password")
    if manual_key:
        gemini_key = manual_key

openai_client = None
model_name = None

if api_key or gemini_key:
    if gemini_key and not api_key:
        openai_client = openai.OpenAI(
            api_key=gemini_key,
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
        )
        model_name = "gemini-2.5-flash"
    else:
        openai_client = openai.OpenAI(api_key=api_key)
        model_name = "gpt-4o-mini"

    st.success(f"✅ Connected | Model: `{model_name}`")

# ---------------------------------------------------------------------------
# Prefab UI Renderer
# ---------------------------------------------------------------------------
def render_prefab_ui(node, id_prefix=""):
    """Recursively renders a Prefab component tree into Streamlit elements."""
    if not isinstance(node, dict) or "type" not in node:
        return

    component_type = node.get("type")
    children = node.get("children", [])

    if component_type in ["Column", "Div"]:
        for child in children:
            render_prefab_ui(child, id_prefix)

    elif component_type == "Row":
        cols = st.columns(len(children) if children else 1)
        for j, child in enumerate(children):
            with cols[j]:
                render_prefab_ui(child, id_prefix)

    elif component_type == "Heading":
        level = node.get("level", 1)
        text = node.get("content", "")
        if level == 1:
            st.header(text)
        elif level == 2:
            st.subheader(text)
        elif level == 3:
            st.markdown(f"##### {text}")
        else:
            st.markdown(f"**{text}**")

    elif component_type == "Text":
        st.write(node.get("content", ""))

    elif component_type == "Separator":
        st.divider()

    elif component_type == "Button":
        label = node.get("label", "Click")
        st.button(label, key=f"{id_prefix}_{label}")

    # Handle children of non-container types (edge case)
    if isinstance(children, list):
        for child in children:
            if isinstance(child, str):
                st.write(child)


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are an autonomous AI Regulation Knowledge Base Agent for India.

You have access to 4 MCP tools and MUST use ALL of them in strict sequence:

MANDATORY EXECUTION ORDER:
1. fetch_ai_regulation_news         → Get latest news articles
2. manage_kb_file (operation=read)  → Check existing knowledge base
3. analyze_news_to_insights         → Convert raw news → structured insights
4. manage_kb_file (operation=append, new_entries_json=<insights entries JSON string>) → Merge & persist
5. manage_kb_file (operation=read)  → Re-read to validate persistence (READ AFTER WRITE)
6. render_kb_dashboard              → Render the full Prefab UI dashboard

RULES:
- You MUST call ALL 6 steps in order — do NOT skip any step
- For step 4 (append): pass the 'entries' array from analyze_news_to_insights result as new_entries_json (JSON string)
- For step 5 (validation): confirm total_entries count matches
- Always complete step 6 (render_kb_dashboard) to show the Prefab UI dashboard
- After completing all 6 steps, provide a brief structured summary of findings

When the user asks to 'update knowledge base', 'fetch news', 'run workflow', or similar — execute all 6 steps.
"""

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

if "ui_trees" not in st.session_state:
    st.session_state.ui_trees = {}

if "kb_stats" not in st.session_state:
    st.session_state.kb_stats = {}

# ---------------------------------------------------------------------------
# Sidebar — KB Stats & Controls
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 📊 Knowledge Base Status")

    kb_path = os.path.join(os.getcwd(), "ai_regulation_kb.json")
    if os.path.exists(kb_path):
        try:
            with open(kb_path, "r") as f:
                kb_data = json.load(f)
            total = kb_data.get("total_entries", 0)
            last_upd = kb_data.get("last_updated", "N/A")[:19]
            st.metric("📰 Total Articles", total)
            st.metric("🕒 Last Updated", last_upd.replace("T", " "))

            entries = kb_data.get("entries", [])
            if entries:
                high = sum(1 for e in entries if e.get("insights", {}).get("risk_level") == "HIGH")
                med = sum(1 for e in entries if e.get("insights", {}).get("risk_level") == "MEDIUM")
                low = sum(1 for e in entries if e.get("insights", {}).get("risk_level") == "LOW")
                st.markdown("**Risk Distribution:**")
                st.markdown(f"🔴 High: {high} | 🟡 Medium: {med} | 🟢 Low: {low}")
        except Exception:
            st.info("KB file found but couldn't parse.")
    else:
        st.info("No KB file yet. Run the workflow to create it.")

    st.divider()
    st.markdown("## 🔧 Quick Actions")

    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        st.session_state.ui_trees = {}
        st.rerun()

    if st.button("🗂️ Delete KB File", use_container_width=True):
        if os.path.exists(kb_path):
            os.remove(kb_path)
            st.success("KB file deleted.")
            st.rerun()
        else:
            st.warning("No KB file to delete.")

    st.divider()
    st.markdown("## 🚀 Example Prompts")
    st.markdown("""
```
Fetch the latest AI regulation news 
from India, update the knowledge 
base, and show me the dashboard.
```
```
Run the full 6-step workflow: 
fetch news, analyze, update KB, 
validate, and render dashboard.
```
    """)
    st.divider()
    st.markdown("**MCP Tools Available:**")
    st.markdown("1. 🌐 `fetch_ai_regulation_news`")
    st.markdown("2. 📂 `manage_kb_file`")
    st.markdown("3. 🔬 `analyze_news_to_insights`")
    st.markdown("4. 🖥️ `render_kb_dashboard`")

# ---------------------------------------------------------------------------
# Chat History Display
# ---------------------------------------------------------------------------
for i, msg in enumerate(st.session_state.messages):
    if msg["role"] == "system":
        continue

    with st.chat_message(msg["role"]):
        content = msg.get("content", "")

        if msg["role"] == "tool":
            tool_name = msg.get("name", "Tool")
            # Color-coded tool result expanders
            tool_emoji = {
                "fetch_ai_regulation_news": "🌐",
                "manage_kb_file": "📂",
                "analyze_news_to_insights": "🔬",
                "render_kb_dashboard": "🖥️"
            }.get(tool_name, "🔧")

            with st.expander(f"{tool_emoji} Tool Result: `{tool_name}`", expanded=False):
                # Try to pretty-print JSON
                try:
                    parsed = json.loads(content)
                    st.json(parsed)
                except Exception:
                    st.write(content)

            # Render Prefab dashboard if stored
            if i in st.session_state.ui_trees:
                st.markdown("---")
                st.markdown("### 🖥️ AI Regulation India — Live Dashboard")
                with st.container(border=True):
                    render_prefab_ui(st.session_state.ui_trees[i], id_prefix=f"history_{i}")

        elif isinstance(content, str) and content:
            st.write(content)

# ---------------------------------------------------------------------------
# Chat Input & Agent Loop
# ---------------------------------------------------------------------------
if prompt := st.chat_input("💬 Enter your request (e.g., 'Fetch news and update the knowledge base')"):
    if not openai_client:
        st.error("❌ No API key configured. Please add GEMINI_API_KEY or OPENAI_API_KEY to your .env file.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    async def process_agent_request():
        """Multi-turn agentic loop that orchestrates all 4 MCP tools."""
        with st.status("🤖 Agent Working...", expanded=True) as status:
            try:
                # Step 0: Connect to MCP Server
                status.write("🔌 Connecting to MCP Server (`mcp_server.py`)...")
                async with Client("mcp_server.py") as mcp_client:
                    status.write("✅ Connected to MCP Server.")

                    mcp_tools = await mcp_client.list_tools()
                    status.write(f"🔍 Discovered {len(mcp_tools)} tools: {', '.join([f'`{t.name}`' for t in mcp_tools])}")

                    # Build OpenAI-compatible tool schemas
                    openai_tools = [{
                        "type": "function",
                        "function": {
                            "name": t.name,
                            "description": t.description,
                            "parameters": t.inputSchema
                        }
                    } for t in mcp_tools]

                    # Agentic loop — up to 10 turns for 6 mandatory steps
                    max_turns = 10
                    for turn in range(max_turns):
                        status.write(f"🧠 Thinking... (Step {turn + 1}/{max_turns})")

                        response = openai_client.chat.completions.create(
                            model=model_name,
                            messages=st.session_state.messages,
                            tools=openai_tools
                        )

                        response_message = response.choices[0].message

                        # Serialize assistant message
                        msg_dict = {
                            "role": "assistant",
                            "content": response_message.content
                        }
                        if response_message.tool_calls:
                            msg_dict["tool_calls"] = [{
                                "id": tc.id,
                                "type": "function",
                                "function": {
                                    "name": tc.function.name,
                                    "arguments": tc.function.arguments
                                }
                            } for tc in response_message.tool_calls]
                        st.session_state.messages.append(msg_dict)

                        # No more tool calls → final answer
                        if not response_message.tool_calls:
                            final_text = response_message.content or "✅ Agent completed all tasks."
                            status.update(
                                label="✅ Agent completed all 6 steps!",
                                state="complete",
                                expanded=False
                            )
                            with st.chat_message("assistant"):
                                st.write(final_text)
                            st.session_state.messages.append({
                                "role": "assistant",
                                "content": final_text
                            })
                            return

                        # Execute each tool call
                        for tool_call in response_message.tool_calls:
                            function_name = tool_call.function.name
                            function_args = json.loads(tool_call.function.arguments)

                            tool_emoji = {
                                "fetch_ai_regulation_news": "🌐",
                                "manage_kb_file": "📂",
                                "analyze_news_to_insights": "🔬",
                                "render_kb_dashboard": "🖥️"
                            }.get(function_name, "🔧")

                            status.write(
                                f"{tool_emoji} Calling `{function_name}` "
                                f"with args: `{str(function_args)[:100]}`"
                            )

                            # Call the MCP tool
                            tool_result = await mcp_client.call_tool(function_name, function_args)

                            # Extract result content
                            if hasattr(tool_result, "content") and isinstance(tool_result.content, list):
                                result_str = "\n".join(
                                    c.text for c in tool_result.content if hasattr(c, "text")
                                )
                            elif isinstance(tool_result, str):
                                result_str = tool_result
                            else:
                                result_str = str(tool_result)

                            preview = result_str[:100].replace("\n", " ")
                            status.write(f"✅ `{function_name}` → `{preview}...`")

                            # Save tool message to history
                            tool_msg = {
                                "tool_call_id": tool_call.id,
                                "role": "tool",
                                "name": function_name,
                                "content": result_str
                            }
                            st.session_state.messages.append(tool_msg)
                            msg_idx = len(st.session_state.messages) - 1

                            # Handle Prefab dashboard rendering
                            if function_name == "render_kb_dashboard":
                                ui_tree = None
                                if hasattr(tool_result, "data") and tool_result.data is not None:
                                    ui_tree = tool_result.data.get("view", {})

                                if ui_tree:
                                    st.session_state.ui_trees[msg_idx] = ui_tree
                                    status.write("🖥️ Dashboard rendered — displaying below...")
                                    # Immediate in-place rendering inside the status box
                                    st.markdown("---")
                                    st.markdown("### 🖥️ AI Regulation India — Live Dashboard")
                                    with st.container(border=True):
                                        render_prefab_ui(ui_tree, id_prefix=f"live_{msg_idx}")
                                else:
                                    status.write("⚠️ Dashboard tool ran but no UI tree returned.")

                    # Exceeded max turns
                    status.update(
                        label=f"⚠️ Agent reached max turns ({max_turns})",
                        state="error",
                        expanded=False
                    )

            except Exception as e:
                status.update(label="❌ Error occurred", state="error", expanded=True)
                st.error(f"❌ An error occurred: {e}")
                import traceback
                st.code(traceback.format_exc())

    asyncio.run(process_agent_request())
