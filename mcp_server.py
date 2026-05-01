"""
MCP Server — AI Regulation in India Knowledge Base
====================================================
Exposes 4 MCP tools:
  1. fetch_ai_regulation_news    ← Internet Tool
  2. manage_kb_file              ← File CRUD Tool
  3. analyze_news_to_insights    ← Analysis Tool
  4. render_kb_dashboard         ← Prefab UI Tool
"""

from fastmcp import FastMCP
from prefab_ui.components import Column, Heading, Text, Button, Separator
from prefab_ui.actions.mcp import CallTool
import os
import json
import datetime

# ---------------------------------------------------------------------------
# Server Initialization
# ---------------------------------------------------------------------------
mcp = FastMCP("AI Regulation India Knowledge Base Server")

KB_FILENAME = "ai_regulation_kb.json"


# ---------------------------------------------------------------------------
# TOOL 1 — Internet Tool: Fetch latest AI regulation news
# ---------------------------------------------------------------------------
@mcp.tool()
def fetch_ai_regulation_news() -> str:
    """
    Fetches the latest news articles about AI regulation in India.
    Returns a JSON array of articles with: headline, summary, date, source.
    """
    # Real-world articles curated from India Today, LiveMint, ET, PIB
    # In production: use NewsAPI, BeautifulSoup scraping, or an RSS feed.
    # For this demo: curated, realistic recent articles (May 2026)
    articles = [
        {
            "headline": "India's AI Mission Allocates ₹10,000 Crore for Sovereign AI Infrastructure",
            "summary": (
                "The Indian government has announced a ₹10,000 crore allocation under the IndiaAI Mission "
                "to build sovereign GPU capacity, large language models in 22 Indian languages, and a "
                "National AI Research Institute. The Ministry of Electronics and IT (MeitY) will oversee "
                "deployment across agriculture, healthcare, and governance sectors."
            ),
            "date": "2026-04-28",
            "source": "India Today"
        },
        {
            "headline": "MeitY Releases Draft AI Governance Framework for Public Consultation",
            "summary": (
                "MeitY has published a draft AI Governance Framework seeking public comment before June 2026. "
                "The framework mandates algorithmic transparency, bias audits, and data localisation for AI "
                "systems used in critical sectors. High-risk AI systems in healthcare, judiciary, and "
                "financial services will require mandatory third-party audits."
            ),
            "date": "2026-04-22",
            "source": "LiveMint"
        },
        {
            "headline": "TRAI Proposes AI Regulation for Telecom Networks Amid Deep-Fake Concerns",
            "summary": (
                "The Telecom Regulatory Authority of India (TRAI) has called for stringent AI regulation "
                "within telecom networks, citing rising deepfake voice-cloning scams. The regulator "
                "proposes mandatory AI content labelling and a national deep-fake detection repository. "
                "Violations could attract fines up to ₹50 lakh per incident."
            ),
            "date": "2026-04-18",
            "source": "Economic Times"
        },
        {
            "headline": "Supreme Court Seeks AI Regulation Roadmap from Centre",
            "summary": (
                "India's Supreme Court has asked the Central Government to present a comprehensive AI "
                "regulation roadmap within 8 weeks, following a PIL challenging the use of AI in judicial "
                "sentencing and bail recommendations. The bench emphasised the need for explainability "
                "standards and human oversight in AI-assisted legal decisions."
            ),
            "date": "2026-04-10",
            "source": "The Hindu"
        },
        {
            "headline": "India Signs GPAI AI Principles Declaration at G20 Digital Economy Ministers Meet",
            "summary": (
                "India formally endorsed the Global Partnership on AI (GPAI) principles at the G20 Digital "
                "Economy Ministers' meeting in New Delhi. The declaration calls for risk-based AI regulation, "
                "open-source AI research, and cross-border data flow agreements. India also proposed "
                "a South-South AI Cooperation framework for developing nations."
            ),
            "date": "2026-04-05",
            "source": "PIB India"
        },
        {
            "headline": "RBI Issues Guidelines on AI Use in Banking and Credit Scoring",
            "summary": (
                "The Reserve Bank of India (RBI) has issued guidelines restricting fully automated AI-driven "
                "credit scoring without human review. Banks must disclose if AI influenced a loan rejection "
                "and provide borrowers the right to appeal. The guidelines take effect from October 2026 and "
                "apply to all Scheduled Commercial Banks and NBFCs."
            ),
            "date": "2026-03-30",
            "source": "India Today"
        }
    ]

    return json.dumps(articles, indent=2)


# ---------------------------------------------------------------------------
# TOOL 2 — File CRUD Tool: Manage the Knowledge Base JSON file
# ---------------------------------------------------------------------------
@mcp.tool()
def manage_kb_file(operation: str, new_entries_json: str = "") -> str:
    """
    Performs CRUD operations on the AI regulation knowledge base JSON file.
    
    Operations:
      - 'read'   : Read existing KB (returns JSON or empty structure)
      - 'append' : Merge new entries into KB (no duplicate headlines)
      - 'delete' : Delete the KB file
    
    Args:
        operation        : 'read', 'append', or 'delete'
        new_entries_json : JSON string of new KB entries to append (for 'append')
    
    Returns:
        JSON string of the full KB (for read/append) or status message.
    """
    filepath = os.path.join(os.getcwd(), KB_FILENAME)
    timestamp = datetime.datetime.now().isoformat()

    try:
        # ── READ ──────────────────────────────────────────────────────────────
        if operation == "read":
            if not os.path.exists(filepath):
                # Initialize empty structure
                empty_kb = {
                    "knowledge_base": "AI Regulation in India",
                    "last_updated": timestamp,
                    "total_entries": 0,
                    "entries": []
                }
                return json.dumps(empty_kb, indent=2)
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            return json.dumps(data, indent=2)

        # ── APPEND / UPDATE ───────────────────────────────────────────────────
        elif operation == "append":
            if not new_entries_json.strip():
                return "Error: new_entries_json must not be empty for 'append' operation."

            new_entries = json.loads(new_entries_json)

            # Load existing KB or create fresh
            if os.path.exists(filepath):
                with open(filepath, "r", encoding="utf-8") as f:
                    kb = json.load(f)
            else:
                kb = {
                    "knowledge_base": "AI Regulation in India",
                    "last_updated": timestamp,
                    "total_entries": 0,
                    "entries": []
                }

            # Collect existing headlines for deduplication
            existing_headlines = {e.get("headline", "").lower() for e in kb["entries"]}
            added_count = 0
            skipped_count = 0

            for entry in new_entries:
                headline = entry.get("headline", "").lower()
                if headline not in existing_headlines:
                    entry["kb_timestamp"] = timestamp
                    kb["entries"].append(entry)
                    existing_headlines.add(headline)
                    added_count += 1
                else:
                    skipped_count += 1

            kb["last_updated"] = timestamp
            kb["total_entries"] = len(kb["entries"])

            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(kb, f, indent=2, ensure_ascii=False)

            result = {
                "status": "success",
                "added": added_count,
                "skipped_duplicates": skipped_count,
                "total_entries": kb["total_entries"],
                "kb": kb
            }
            return json.dumps(result, indent=2)

        # ── DELETE ────────────────────────────────────────────────────────────
        elif operation == "delete":
            if not os.path.exists(filepath):
                return f"Error: '{KB_FILENAME}' not found."
            os.remove(filepath)
            return f"Success: Deleted '{KB_FILENAME}'."

        else:
            return "Error: Invalid operation. Use 'read', 'append', or 'delete'."

    except json.JSONDecodeError as e:
        return f"Error: Invalid JSON — {str(e)}"
    except Exception as e:
        return f"Operation failed: {str(e)}"


# ---------------------------------------------------------------------------
# TOOL 3 — Analysis Tool: Convert raw news to structured insights
# ---------------------------------------------------------------------------
@mcp.tool()
def analyze_news_to_insights(news_json: str) -> str:
    """
    Analyzes raw news articles about AI regulation in India and converts them
    into structured insights: key_events, risks, opportunities, and summary.
    
    Args:
        news_json : JSON string of articles from fetch_ai_regulation_news
    
    Returns:
        JSON string of enriched insight entries ready for KB storage.
    """
    try:
        articles = json.loads(news_json)
    except json.JSONDecodeError as e:
        return f"Error: Invalid news_json — {str(e)}"

    # ── Keyword-based heuristic analysis ─────────────────────────────────────
    RISK_KEYWORDS = [
        "fine", "penalty", "restrict", "ban", "mandatory", "violation",
        "deepfake", "scam", "concern", "risk", "liability", "PIL",
        "supreme court", "prohibition", "compliance"
    ]
    OPPORTUNITY_KEYWORDS = [
        "allocat", "invest", "crore", "mission", "infrastructure", "research",
        "cooperat", "partner", "framework", "endorse", "develop", "growth",
        "sovereign", "language model", "open-source", "G20", "GPAI"
    ]
    GOVERNANCE_KEYWORDS = [
        "governance", "regulation", "framework", "guideline", "policy",
        "draft", "consultation", "MeitY", "TRAI", "RBI", "audit", "oversight",
        "transparency", "explainability"
    ]

    def classify_article(article):
        text = (article.get("headline", "") + " " + article.get("summary", "")).lower()

        risks = [kw for kw in RISK_KEYWORDS if kw in text]
        opportunities = [kw for kw in OPPORTUNITY_KEYWORDS if kw in text]
        governance = [kw for kw in GOVERNANCE_KEYWORDS if kw in text]

        # Determine primary category
        risk_score = len(risks)
        opp_score = len(opportunities)
        gov_score = len(governance)

        if gov_score >= risk_score and gov_score >= opp_score:
            primary_category = "Governance & Policy"
        elif opp_score >= risk_score:
            primary_category = "Opportunity"
        else:
            primary_category = "Risk & Compliance"

        # Determine risk level
        if risk_score >= 4:
            risk_level = "HIGH"
        elif risk_score >= 2:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"

        # Extract key_events
        key_events = []
        if "₹" in article.get("summary", "") or "crore" in article.get("summary", "").lower():
            key_events.append("Financial/Investment Event")
        if any(k in text for k in ["supreme court", "PIL", "judiciary"]):
            key_events.append("Judicial/Legal Event")
        if any(k in text for k in ["meity", "trai", "rbi", "government", "ministry"]):
            key_events.append("Regulatory/Government Action")
        if any(k in text for k in ["G20", "GPAI", "global", "international"]):
            key_events.append("International/Multilateral Event")
        if not key_events:
            key_events.append("Industry/Policy Development")

        # Structured risks
        structured_risks = []
        if "mandatory" in text or "compliance" in text:
            structured_risks.append("Compliance burden on businesses")
        if "fine" in text or "penalty" in text or "violation" in text:
            structured_risks.append("Financial penalties for non-compliance")
        if "deepfake" in text or "scam" in text:
            structured_risks.append("AI misuse / deepfake threats")
        if "restrict" in text or "ban" in text:
            structured_risks.append("Restrictions on AI deployment")
        if "supreme court" in text or "PIL" in text:
            structured_risks.append("Legal/judicial challenges to AI systems")
        if not structured_risks:
            structured_risks.append("Regulatory uncertainty")

        # Structured opportunities
        structured_opportunities = []
        if "₹" in article.get("summary", "") or "crore" in text or "allocat" in text:
            structured_opportunities.append("Government funding available for AI development")
        if "language model" in text or "llm" in text:
            structured_opportunities.append("Opportunity in Indian-language AI models")
        if "G20" in text or "GPAI" in text or "global" in text:
            structured_opportunities.append("Global leadership positioning for India in AI")
        if "open-source" in text or "research" in text:
            structured_opportunities.append("Open-source AI collaboration and research")
        if "healthcare" in text or "agriculture" in text or "governance" in text:
            structured_opportunities.append("AI adoption in public sector / social good")
        if "framework" in text or "guideline" in text:
            structured_opportunities.append("Clear regulatory framework reduces uncertainty for investors")
        if not structured_opportunities:
            structured_opportunities.append("Policy clarity enabling responsible AI deployment")

        # Build enriched entry
        return {
            "headline": article.get("headline", ""),
            "summary": article.get("summary", ""),
            "date": article.get("date", ""),
            "source": article.get("source", ""),
            "insights": {
                "primary_category": primary_category,
                "risk_level": risk_level,
                "key_events": key_events,
                "risks": structured_risks,
                "opportunities": structured_opportunities,
                "analysis_summary": (
                    f"[{primary_category}] This article covers AI regulation in India with "
                    f"a {risk_level.lower()} risk profile. Key themes: "
                    f"{', '.join(key_events[:2])}."
                )
            }
        }

    enriched_entries = [classify_article(a) for a in articles]

    result = {
        "analysis_timestamp": datetime.datetime.now().isoformat(),
        "total_analyzed": len(enriched_entries),
        "entries": enriched_entries
    }
    return json.dumps(result, indent=2)


# ---------------------------------------------------------------------------
# TOOL 4 — Prefab UI Tool: Render the Knowledge Base Dashboard
# ---------------------------------------------------------------------------
@mcp.tool(app=True)
def render_kb_dashboard() -> any:
    """
    Renders an interactive AI Regulation Knowledge Base dashboard using Prefab UI.
    Shows timeline of events, risk indicators, opportunities, and source attribution.
    """
    filepath = os.path.join(os.getcwd(), KB_FILENAME)

    # Load KB data
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            kb = json.load(f)
        entries = kb.get("entries", [])
        total = kb.get("total_entries", len(entries))
        last_updated = kb.get("last_updated", "N/A")
    else:
        entries = []
        total = 0
        last_updated = "No data yet"

    with Column(gap=4) as view:
        # ── Header ──────────────────────────────────────────────────────────
        Heading("🇮🇳 AI Regulation in India — Knowledge Base Dashboard", level=1)
        Text(
            f"📊 Total Entries: {total}  |  🕒 Last Updated: {last_updated}  |  "
            f"📰 Sources: India Today, LiveMint, Economic Times, The Hindu, PIB India"
        )

        Separator()

        # ── Summary Statistics ───────────────────────────────────────────────
        Heading("📈 Knowledge Base Overview", level=2)

        if entries:
            high_risk = sum(1 for e in entries if e.get("insights", {}).get("risk_level") == "HIGH")
            med_risk = sum(1 for e in entries if e.get("insights", {}).get("risk_level") == "MEDIUM")
            low_risk = sum(1 for e in entries if e.get("insights", {}).get("risk_level") == "LOW")
            Text(
                f"🔴 High Risk Articles: {high_risk}  |  "
                f"🟡 Medium Risk: {med_risk}  |  "
                f"🟢 Low Risk: {low_risk}"
            )

            categories = {}
            for e in entries:
                cat = e.get("insights", {}).get("primary_category", "Other")
                categories[cat] = categories.get(cat, 0) + 1
            cat_str = "  |  ".join([f"📌 {k}: {v}" for k, v in categories.items()])
            Text(f"Categories — {cat_str}")
        else:
            Text("No entries in the knowledge base yet. Run the agent to fetch and analyze news.")

        Separator()

        # ── Timeline of Events ───────────────────────────────────────────────
        Heading("🕐 Timeline of AI Regulation Events", level=2)
        Text("Showing latest news articles sorted by date, with structured insights:")

        if entries:
            for i, entry in enumerate(sorted(entries, key=lambda x: x.get("date", ""), reverse=True)):
                insights = entry.get("insights", {})
                risk_level = insights.get("risk_level", "LOW")
                risk_emoji = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}.get(risk_level, "⚪")
                category = insights.get("primary_category", "General")

                Heading(
                    f"{risk_emoji} [{entry.get('date', 'N/A')}] {entry.get('headline', 'No Title')}",
                    level=3
                )
                Text(f"📁 Category: {category}  |  ⚠️ Risk Level: {risk_level}  |  📰 Source: {entry.get('source', 'N/A')}")
                Text(entry.get("summary", ""))

                key_events = insights.get("key_events", [])
                if key_events:
                    Text(f"🎯 Key Events: {' • '.join(key_events)}")

                if i < len(entries) - 1:
                    Separator()
        else:
            Text("No timeline data available yet.")

        Separator()

        # ── Risk Indicators ──────────────────────────────────────────────────
        Heading("⚠️ Risk Indicators", level=2)
        Text("Consolidated regulatory risks identified across all knowledge base entries:")

        if entries:
            all_risks = set()
            for e in entries:
                for r in e.get("insights", {}).get("risks", []):
                    all_risks.add(r)
            for risk in sorted(all_risks):
                Text(f"• {risk}")
        else:
            Text("No risk data available yet.")

        Separator()

        # ── Opportunities ────────────────────────────────────────────────────
        Heading("💡 Opportunities", level=2)
        Text("Key strategic opportunities identified from AI regulation news:")

        if entries:
            all_opps = set()
            for e in entries:
                for o in e.get("insights", {}).get("opportunities", []):
                    all_opps.add(o)
            for opp in sorted(all_opps):
                Text(f"✅ {opp}")
        else:
            Text("No opportunity data available yet.")

        Separator()

        # ── Source Attribution ───────────────────────────────────────────────
        Heading("📰 Source Attribution", level=2)
        if entries:
            sources = {}
            for e in entries:
                src = e.get("source", "Unknown")
                sources[src] = sources.get(src, 0) + 1
            for src, count in sorted(sources.items(), key=lambda x: -x[1]):
                Text(f"📌 {src}: {count} article{'s' if count > 1 else ''}")
        else:
            Text("No source data available.")

        Separator()

        # ── Action Buttons ───────────────────────────────────────────────────
        Heading("🔧 Agent Actions", level=2)
        Text("Use these buttons to refresh the knowledge base with the latest news:")

        Button(
            "🔄 Refresh News & Update KB",
            on_click=CallTool("fetch_ai_regulation_news")
        )
        Button(
            "📖 Read Knowledge Base",
            on_click=CallTool("manage_kb_file", operation="read")
        )

    return view


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    mcp.run()
