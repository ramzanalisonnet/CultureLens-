"""
CultureLens Frontend - Streamlit Application
Interactive UI for Chinese classical literature analysis
"""

import streamlit as st
import os
import requests
import json
import html as html_mod
import re
import base64
from datetime import datetime
from typing import Dict, Optional
import streamlit.components.v1 as components
from annotation_page import render_annotation_page

# API configuration
API_BASE_URL = os.getenv("CULTURELENS_API_URL", "http://localhost:8001")

# Page config
st.set_page_config(
    page_title="CultureLens 文心透镜",
    page_icon="🏮",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Google Fonts via <link> (more reliable than @import inside <style>)
st.markdown(
    '<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">',
    unsafe_allow_html=True,
)

# Custom CSS
st.markdown("""
<style>

    /* ─── Root Variables ──────────────────────────────────────── */
    :root {
        --cl-red: #c41e3a;
        --cl-red-dark: #8b1428;
        --cl-red-light: #e8344e;
        --cl-gold: #d4a847;
        --cl-gold-light: #f5deb3;
        --cl-ink: #2c2c2c;
        --cl-paper: #fffef8;
        --cl-bg: #f8f6f1;
        --cl-card: #ffffff;
        --cl-border: #e8e0d4;
        --cl-shadow: 0 2px 12px rgba(0,0,0,0.06);
        --cl-shadow-hover: 0 8px 30px rgba(196,30,58,0.12);
        --cl-radius: 12px;
        --cl-transition: all 0.3s cubic-bezier(0.4,0,0.2,1);
    }

    /* ─── Global ──────────────────────────────────────────────── */
    .stApp {
        font-family: 'Inter', 'Segoe UI', sans-serif;
    }

    /* ─── Main Header ────────────────────────────────────────── */
    .main-header {
        font-family: 'Noto Serif SC', serif;
        font-size: 2.8rem;
        font-weight: 700;
        color: #c41e3a;
        text-align: center;
        margin-bottom: 0.3rem;
        letter-spacing: 2px;
    }
    .main-header .header-icon {
        font-size: 3rem;
        -webkit-text-fill-color: initial;
        background: none;
        display: inline-block;
        vertical-align: middle;
        margin-right: 0.3rem;
        filter: drop-shadow(0 0 6px rgba(196, 30, 58, 0.5));
    }
    .main-header .header-text {
        background: linear-gradient(135deg, var(--cl-red) 0%, var(--cl-red-dark) 60%, var(--cl-gold) 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #888;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: 300;
        letter-spacing: 1px;
    }

    /* ─── Analysis Cards ─────────────────────────────────────── */
    .cl-card {
        background: var(--cl-card);
        border: 1px solid var(--cl-border);
        border-radius: var(--cl-radius);
        padding: 1.5rem;
        margin: 0.75rem 0;
        box-shadow: var(--cl-shadow);
        transition: var(--cl-transition);
    }
    .cl-card:hover {
        box-shadow: var(--cl-shadow-hover);
        transform: translateY(-1px);
    }
    .cl-card-header {
        font-family: 'Noto Serif SC', serif;
        font-size: 1.15rem;
        font-weight: 600;
        color: var(--cl-red);
        margin-bottom: 0.75rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid var(--cl-gold-light);
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    /* ─── Cultural Section ───────────────────────────────────── */
    .cultural-section {
        background: linear-gradient(135deg, #fffcf0 0%, #fff8e1 100%);
        padding: 1.25rem;
        border-radius: var(--cl-radius);
        margin: 0.5rem 0;
        border-left: 4px solid var(--cl-gold);
    }

    /* ─── Subtext Section ────────────────────────────────────── */
    .subtext-section {
        background: linear-gradient(135deg, #f0faf0 0%, #e8f5e9 100%);
        padding: 1.25rem;
        border-radius: var(--cl-radius);
        margin: 0.5rem 0;
        border-left: 4px solid #4caf50;
    }

    /* ─── Character Badges ───────────────────────────────────── */
    .character-badge {
        display: inline-block;
        background: linear-gradient(135deg, var(--cl-red) 0%, var(--cl-red-dark) 100%);
        color: white;
        padding: 0.35rem 0.9rem;
        border-radius: 20px;
        margin: 0.2rem;
        font-size: 0.9rem;
        font-weight: 500;
        box-shadow: 0 2px 8px rgba(196,30,58,0.25);
        transition: var(--cl-transition);
    }
    .character-badge:hover {
        transform: scale(1.05);
        box-shadow: 0 4px 12px rgba(196,30,58,0.35);
    }

    /* ─── Hero Section ───────────────────────────────────────── */
    .hero-container {
        background: linear-gradient(135deg, var(--cl-paper) 0%, #fdf5e6 100%);
        border: 1px solid var(--cl-border);
        border-radius: 16px;
        padding: 2.5rem 2rem;
        text-align: center;
        margin: 1rem 0 2rem 0;
        box-shadow: var(--cl-shadow);
    }
    .hero-emoji {
        font-size: 4rem;
        margin-bottom: 1rem;
    }
    .hero-title {
        font-family: 'Noto Serif SC', serif;
        font-size: 1.6rem;
        color: var(--cl-red);
        margin-bottom: 0.5rem;
    }
    .hero-desc {
        color: #777;
        font-size: 1rem;
        max-width: 600px;
        margin: 0 auto 1.5rem auto;
        line-height: 1.6;
    }

    /* ─── Feature Cards (Hero) ───────────────────────────────── */
    .feature-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1rem;
        margin-top: 1.5rem;
    }
    .feature-card {
        background: white;
        border: 1px solid var(--cl-border);
        border-radius: 10px;
        padding: 1.2rem 1rem;
        text-align: center;
        transition: var(--cl-transition);
    }
    .feature-card:hover {
        transform: translateY(-3px);
        box-shadow: var(--cl-shadow-hover);
        border-color: var(--cl-red);
    }
    .feature-icon {
        font-size: 2rem;
        margin-bottom: 0.5rem;
    }
    .feature-title {
        font-weight: 600;
        color: var(--cl-ink);
        font-size: 0.95rem;
        margin-bottom: 0.3rem;
    }
    .feature-desc {
        color: #888;
        font-size: 0.8rem;
        line-height: 1.4;
    }

    /* ─── Metric Cards ───────────────────────────────────────── */
    .metric-row {
        display: flex;
        gap: 1rem;
        margin: 1rem 0;
        flex-wrap: wrap;
    }
    .metric-card {
        flex: 1;
        min-width: 140px;
        background: white;
        border: 1px solid var(--cl-border);
        border-radius: 10px;
        padding: 1rem;
        text-align: center;
        transition: var(--cl-transition);
    }
    .metric-card:hover {
        box-shadow: var(--cl-shadow-hover);
    }
    .metric-value {
        font-size: 1.4rem;
        font-weight: 700;
        color: var(--cl-red);
    }
    .metric-label {
        font-size: 0.8rem;
        color: #888;
        margin-top: 0.25rem;
    }

    /* ─── Sidebar: Force Light Theme ─────────────────────────── */
    /* Sidebar container background */
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] > div,
    [data-testid="stSidebar"] > div > div {
        background: linear-gradient(180deg, #faf8f3 0%, #f5f0e8 100%) !important;
    }
    /* All text in sidebar → dark */
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] h4,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] .stMarkdown,
    [data-testid="stSidebar"] .stRadio > label {
        color: #2c2c2c !important;
    }
    [data-testid="stSidebar"] .stMarkdown a {
        color: #c41e3a !important;
    }
    [data-testid="stSidebar"] hr {
        border-color: #d4c5b0 !important;
    }
    /* Sidebar buttons → themed red with white text */
    [data-testid="stSidebar"] button,
    [data-testid="stSidebar"] .stButton > button {
        background-color: #c41e3a !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
    }
    [data-testid="stSidebar"] button:hover,
    [data-testid="stSidebar"] .stButton > button:hover {
        background-color: #a01830 !important;
        color: white !important;
    }
    [data-testid="stSidebar"] button span,
    [data-testid="stSidebar"] button p,
    [data-testid="stSidebar"] .stButton > button span,
    [data-testid="stSidebar"] .stButton > button p {
        color: white !important;
    }
    /* Sidebar selectbox → light background, dark text */
    [data-testid="stSidebar"] [data-baseweb="select"],
    [data-testid="stSidebar"] [data-baseweb="select"] > div,
    [data-testid="stSidebar"] .stSelectbox > div > div {
        background-color: #ffffff !important;
        border: 1px solid #d4c5b0 !important;
        border-radius: 8px !important;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] span,
    [data-testid="stSidebar"] [data-baseweb="select"] div,
    [data-testid="stSidebar"] [data-baseweb="select"] input,
    [data-testid="stSidebar"] .stSelectbox span {
        color: #2c2c2c !important;
    }
    /* Sidebar selectbox dropdown arrow */
    [data-testid="stSidebar"] [data-baseweb="select"] svg {
        fill: #2c2c2c !important;
    }
    /* Sidebar radio options */
    [data-testid="stSidebar"] .stRadio div[role="radiogroup"] label {
        background-color: transparent !important;
        color: #2c2c2c !important;
    }
    [data-testid="stSidebar"] .stRadio div[role="radiogroup"] label span,
    [data-testid="stSidebar"] .stRadio div[role="radiogroup"] label p,
    [data-testid="stSidebar"] .stRadio div[role="radiogroup"] label div {
        color: #2c2c2c !important;
    }
    /* Banner text overrides (white/gold on red gradient) */
    [data-testid="stSidebar"] .sidebar-banner-text {
        color: white !important;
    }
    [data-testid="stSidebar"] .sidebar-banner-subtitle {
        color: #d4a847 !important;
    }

    /* ─── History Item ───────────────────────────────────────── */
    .history-item {
        background: white;
        border: 1px solid #e8e0d4;
        border-radius: 8px;
        padding: 0.6rem 0.8rem;
        margin-bottom: 0.4rem;
        cursor: pointer;
        transition: all 0.3s ease;
        font-size: 0.85rem;
    }
    .history-item:hover {
        border-color: #c41e3a;
        box-shadow: 0 2px 8px rgba(196,30,58,0.1);
    }
    .history-text {
        font-weight: 600;
        color: #2c2c2c !important;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .history-time {
        font-size: 0.72rem;
        color: #999 !important;
    }

    /* ─── Char Counter ───────────────────────────────────────── */
    .char-counter {
        text-align: right;
        font-size: 0.75rem;
        color: #aaa;
        margin-top: -0.5rem;
        margin-bottom: 0.5rem;
    }
    .char-counter .count { color: var(--cl-red); font-weight: 600; }

    /* ─── Polished Footer ────────────────────────────────────── */
    .cl-footer {
        text-align: center;
        padding: 1.5rem 1rem;
        margin-top: 2rem;
        border-top: 1px solid var(--cl-border);
        color: #999;
        font-size: 0.85rem;
    }
    .cl-footer a {
        color: var(--cl-red);
        text-decoration: none;
    }
    .cl-footer .footer-brand {
        font-family: 'Noto Serif SC', serif;
        font-size: 1rem;
        color: var(--cl-red);
        margin-bottom: 0.3rem;
    }

    /* ─── Button Polish ──────────────────────────────────────── */
    .stButton > button[kind="primary"],
    .stButton > button[data-testid="stBaseButton-primary"],
    button[kind="primary"] {
        background: linear-gradient(135deg, var(--cl-red) 0%, var(--cl-red-dark) 100%) !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        letter-spacing: 0.5px;
        transition: var(--cl-transition) !important;
    }
    .stButton > button[kind="primary"]:hover,
    .stButton > button[data-testid="stBaseButton-primary"]:hover,
    button[kind="primary"]:hover {
        box-shadow: 0 4px 16px rgba(196,30,58,0.3) !important;
        transform: translateY(-1px);
    }

    /* ─── Tab Styling ────────────────────────────────────────── */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background: #f5f0e8;
        border-radius: 10px;
        padding: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        font-weight: 500;
        padding: 0.5rem 1rem;
        color: #2c2c2c !important;
    }
    .stTabs [aria-selected="true"] {
        background: white !important;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        color: #c41e3a !important;
    }

    /* ─── Expander Polish ────────────────────────────────────── */
    .streamlit-expanderHeader {
        font-weight: 500;
        border-radius: 8px;
    }

    /* ─── Success Banner ─────────────────────────────────────── */
    .cl-success-banner {
        background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
        border: 1px solid #a5d6a7;
        border-radius: 10px;
        padding: 1rem 1.25rem;
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin: 0.75rem 0;
    }
    .cl-success-banner .icon { font-size: 1.5rem; }
    .cl-success-banner .text { color: #2e7d32; font-weight: 500; }
    .cl-success-banner .time { color: #66bb6a; font-size: 0.85rem; margin-left: auto; }

    /* ─── Divider ─────────────────────────────────────────────── */
    .cl-divider {
        height: 1px;
        background: linear-gradient(90deg, transparent, var(--cl-border), transparent);
        margin: 1.5rem 0;
    }
</style>
""", unsafe_allow_html=True)


def fetch_pronunciation(text: str, speed: str = "medium", voice: str = "xiaoxiao") -> Optional[bytes]:
    """Fetch audio pronunciation from the backend TTS endpoint."""
    try:
        r = requests.get(
            f"{API_BASE_URL}/audio/pronounce",
            params={"text": text, "speed": speed, "voice": voice},
            timeout=20,
        )
        if r.status_code == 200 and r.content:
            return r.content
        return None
    except Exception:
        return None


def render_audio_player(audio_bytes: bytes):
    """Render an HTML5 audio player with autoplay via Streamlit components."""
    b64 = base64.b64encode(audio_bytes).decode()
    html = (
        f'<audio controls autoplay style="width:100%;height:40px;">'
        f'<source src="data:audio/mpeg;base64,{b64}" type="audio/mpeg">'
        f'</audio>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_char_counter(text: str, label: str = "characters"):
    """Show a styled character counter under a text input."""
    count = len(text) if text else 0
    st.markdown(
        f'<div class="char-counter"><span class="count">{count}</span> {label}</div>',
        unsafe_allow_html=True,
    )


def _esc(text) -> str:
    """Escape text for safe HTML injection."""
    if not text:
        return ""
    return html_mod.escape(str(text))


def _safe_filename(text: str) -> str:
    """Sanitize text for use in a download filename."""
    # Keep only alphanumeric, CJK, hyphens, underscores
    clean = re.sub(r'[^\w\u4e00-\u9fff\-]', '_', text.strip()[:20])
    return clean or "result"


def save_to_history(text: str, context: str = "", mode: str = "text"):
    """Save an analysis entry to the session history."""
    if "analysis_history" not in st.session_state:
        st.session_state["analysis_history"] = []
    entry = {
        "text": text,
        "context": context,
        "mode": mode,
        "time": datetime.now().strftime("%H:%M"),
    }
    # Deduplicate consecutive identical entries
    hist = st.session_state["analysis_history"]
    if not hist or hist[-1]["text"] != text:
        hist.append(entry)
    # Keep last 20
    st.session_state["analysis_history"] = hist[-20:]


def export_results_json(data: Dict, filename: str = "culturelens_results.json") -> None:
    """Render a download button for exporting analysis results as JSON."""
    export = json.dumps(data, ensure_ascii=False, indent=2)
    st.download_button(
        label="📥 Export Results (JSON)",
        data=export,
        file_name=filename,
        mime="application/json",
        use_container_width=True,
    )


def render_success_banner(processing_time_ms: float = 0):
    """Render a styled success banner."""
    time_str = f"{processing_time_ms:.0f}ms" if processing_time_ms else ""
    st.markdown(
        f'<div class="cl-success-banner">'
        f'<span class="icon">✅</span>'
        f'<span class="text">Analysis complete!</span>'
        f'<span class="time">{time_str}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def call_api(endpoint: str, data: Dict) -> Optional[Dict]:
    """
    Call CultureLens API
    
    Args:
        endpoint: API endpoint path
        data: Request data
    
    Returns:
        Response JSON or None on error
    """
    try:
        url = f"{API_BASE_URL}{endpoint}"
        response = requests.post(url, json=data, timeout=120)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot connect to backend API. Please ensure the backend server is running.")
        st.info("Start the backend with: `cd backend && python run_backend.py`")
        return None
    except requests.exceptions.Timeout:
        st.error("⏱️ Request timed out. The LLM API is responding slowly. Please try again or use a single analysis mode (Cultural / Subtext / Relationships).")
        return None
    except Exception as e:
        st.error(f"❌ API Error: {str(e)}")
        return None


def create_d3_graph(graph_data: Dict) -> str:
    """
    Create D3.js force-directed graph HTML
    
    Args:
        graph_data: Graph structure with nodes and links
    
    Returns:
        HTML string with embedded D3.js visualization
    """
    nodes = graph_data.get("nodes", [])
    links = graph_data.get("links", [])
    
    # Convert to JSON strings (escape </script> to prevent injection)
    nodes_json = json.dumps(nodes).replace("</", "<\\/")
    links_json = json.dumps(links).replace("</", "<\\/")
    
    html_template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <script src="https://d3js.org/d3.v7.min.js"></script>
        <style>
            body {{
                margin: 0;
                padding: 0;
                font-family: Arial, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
            }}
            #graph {{
                width: 100%;
                height: 500px;
                border: 1px solid #ddd;
                border-radius: 8px;
                display: block;
                margin: 0 auto;
                background: #fafafa;
            }}
            .node {{
                cursor: pointer;
                stroke: #fff;
                stroke-width: 2px;
            }}
            .link {{
                stroke-opacity: 0.6;
            }}
            .node-label {{
                font-size: 14px;
                font-weight: bold;
                pointer-events: none;
                fill: #ffffff;
                stroke: #333333;
                stroke-width: 0.5px;
                paint-order: stroke;
            }}
        </style>
    </head>
    <body>
        <svg id="graph"></svg>
        <script>
            const nodes = {nodes_json};
            const links = {links_json};
            
            const container = document.getElementById('graph');
            const width = container.parentElement.clientWidth || 700;
            const height = 500;
            
            // Color scale for sentiment
            const colorScale = {{
                "positive": "#4caf50",
                "negative": "#f44336",
                "neutral": "#9e9e9e",
                "complex": "#ff9800"
            }};
            
            // Create SVG
            const svg = d3.select("#graph")
                .attr("width", "100%")
                .attr("height", height)
                .attr("viewBox", `0 0 ${{width}} ${{height}}`);
            
            // Create simulation
            const simulation = d3.forceSimulation(nodes)
                .force("link", d3.forceLink(links).id(d => d.id).distance(150))
                .force("charge", d3.forceManyBody().strength(-300))
                .force("center", d3.forceCenter(width / 2, height / 2))
                .force("collision", d3.forceCollide().radius(50));
            
            // Create links
            const link = svg.append("g")
                .selectAll("line")
                .data(links)
                .join("line")
                .attr("class", "link")
                .attr("stroke", d => colorScale[d.type] || "#999")
                .attr("stroke-width", d => (d.value || 4) / 2);
            
            // Create nodes
            const node = svg.append("g")
                .selectAll("circle")
                .data(nodes)
                .join("circle")
                .attr("class", "node")
                .attr("r", d => (d.size != null ? d.size : 5) * 1.5)
                .attr("fill", d => {{
                    if (d.group === "main") return "#c41e3a";
                    if (d.group === "elder") return "#8b4513";
                    return "#5f9ea0";
                }})
                .call(d3.drag()
                    .on("start", dragstarted)
                    .on("drag", dragged)
                    .on("end", dragended));
            
            // Add labels
            const label = svg.append("g")
                .selectAll("text")
                .data(nodes)
                .join("text")
                .attr("class", "node-label")
                .attr("text-anchor", "middle")
                .attr("dy", -15)
                .text(d => d.id);
            
            // Update simulation
            simulation.on("tick", () => {{
                link
                    .attr("x1", d => d.source.x)
                    .attr("y1", d => d.source.y)
                    .attr("x2", d => d.target.x)
                    .attr("y2", d => d.target.y);
                
                node
                    .attr("cx", d => d.x)
                    .attr("cy", d => d.y);
                
                label
                    .attr("x", d => d.x)
                    .attr("y", d => d.y);
            }});
            
            // Drag functions
            function dragstarted(event, d) {{
                if (!event.active) simulation.alphaTarget(0.3).restart();
                d.fx = d.x;
                d.fy = d.y;
            }}
            
            function dragged(event, d) {{
                d.fx = event.x;
                d.fy = event.y;
            }}
            
            function dragended(event, d) {{
                if (!event.active) simulation.alphaTarget(0);
                d.fx = null;
                d.fy = null;
            }}
        </script>
    </body>
    </html>
    """
    
    return html_template


def render_cultural_explanation(explanation: Dict):
    """Render cultural explanation with card layout"""
    # Escape all LLM content before HTML injection
    literal = _esc(explanation.get("literal", "N/A"))
    cultural = _esc(explanation.get("cultural_meaning", "N/A"))

    st.markdown(
        '<div class="cl-card">'
        '<div class="cl-card-header">📚 Cultural Explanation</div>'
        f'<div class="metric-row">'
        f'<div class="metric-card"><div class="metric-label">Literal Meaning</div>'
        f'<div style="font-size:0.95rem;color:#333;margin-top:6px;">{literal}</div></div>'
        f'<div class="metric-card"><div class="metric-label">Cultural Meaning</div>'
        f'<div style="font-size:0.95rem;color:#333;margin-top:6px;">{cultural}</div></div>'
        f'</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    
    with st.container():
        if explanation.get("historical_background"):
            st.markdown("**📜 Historical Background:**")
            st.write(explanation["historical_background"])
        
        st.markdown("**🌉 Western Analogy:**")
        st.info(explanation.get("western_analogy", "N/A"))
        
        if explanation.get("modern_usage"):
            st.markdown("**💬 Modern Usage:**")
            st.write(explanation["modern_usage"])


def render_subtext_analysis(analysis: Dict):
    """Render subtext analysis with card layout"""
    # Escape all LLM content before HTML injection
    surface = _esc(analysis.get("surface_meaning", "N/A"))
    implied = _esc(analysis.get("implied_meaning", "N/A"))

    st.markdown(
        '<div class="cl-card">'
        '<div class="cl-card-header">💭 Subtext Analysis</div>'
        f'<div class="metric-row">'
        f'<div class="metric-card" style="border-top:3px solid #4caf50;">'
        f'<div class="metric-label">Surface Meaning</div>'
        f'<div style="font-size:0.95rem;color:#333;margin-top:6px;">{surface}</div></div>'
        f'<div class="metric-card" style="border-top:3px solid #f44336;">'
        f'<div class="metric-label">Implied Meaning</div>'
        f'<div style="font-size:0.95rem;color:#333;margin-top:6px;">{implied}</div></div>'
        f'</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    
    with st.container():
        st.markdown("**🎭 Emotional Tone:**")
        st.warning(analysis.get('emotional_tone', 'N/A'))
        
        if analysis.get("hidden_intention"):
            st.markdown("**🎯 Hidden Intention:**")
            st.write(analysis["hidden_intention"])
        
        st.markdown("**❓ Why Indirect?**")
        st.write(analysis.get("why_indirect", "N/A"))


def render_relationship_graph(graph: Dict):
    """Render relationship graph with card layout"""
    characters = graph.get("characters", [])
    char_count = len(characters)
    rel_count = len(graph.get("relationships", []))
    
    # Check NER engine type from stats (cache in session state to avoid blocking per-render)
    ner_badge = ""
    if "ner_mode" not in st.session_state:
        try:
            stats_resp = requests.get(f"{API_BASE_URL}/stats", timeout=3)
            if stats_resp.ok:
                st.session_state["ner_mode"] = stats_resp.json().get("ner_mode", "regex")
        except Exception:
            st.session_state["ner_mode"] = "regex"
    ner_mode = st.session_state.get("ner_mode", "regex")
    badge_color = "#4caf50" if ner_mode == "bert" else "#ff9800"
    badge_label = "BERT NER" if ner_mode == "bert" else "Regex NER"
    ner_badge = (
        f' <span style="background:{badge_color};color:#fff;'
        f'font-size:0.65rem;padding:2px 8px;border-radius:10px;'
        f'margin-left:8px;vertical-align:middle;">{badge_label}</span>'
    )
    
    st.markdown(
        '<div class="cl-card">'
        f'<div class="cl-card-header">🕸️ Relationship Graph{ner_badge}</div>'
        f'<div class="metric-row">'
        f'<div class="metric-card"><div class="metric-value">{char_count}</div>'
        f'<div class="metric-label">Characters</div></div>'
        f'<div class="metric-card"><div class="metric-value">{rel_count}</div>'
        f'<div class="metric-label">Relationships</div></div>'
        f'</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    
    characters = graph.get("characters", [])
    relationships = graph.get("relationships", [])
    graph_json = graph.get("graph_json", {})
    
    # Display characters
    if characters:
        st.markdown("**Characters:**")
        for char in characters:
            st.markdown(f'<span class="character-badge">{_esc(char)}</span>', unsafe_allow_html=True)
        st.markdown("")
    
    # Display relationships
    if relationships:
        st.markdown("**Relationships:**")
        for rel in relationships:
            source = rel.get("source", "")
            target = rel.get("target", "")
            rel_type = rel.get("relationship_type", "")
            sentiment = rel.get("sentiment", "")
            description = rel.get("description", "")
            
            emoji = "💚" if sentiment == "positive" else "💔" if sentiment == "negative" else "💛"
            
            st.write(f"{emoji} **{source}** → **{target}**: {rel_type} ({sentiment})")
            if description:
                st.caption(description)
    
    # Render D3 graph - centered
    if graph_json.get("nodes") and graph_json.get("links"):
        col_left, col_center, col_right = st.columns([1, 6, 1])
        with col_center:
            st.markdown("**Interactive Graph:**")
            graph_html = create_d3_graph(graph_json)
            components.html(graph_html, height=520)
    else:
        st.info("No relationships detected in the text.")


def create_timeline_html(timeline_data: Dict) -> str:
    """Create an interactive HTML/CSS/JS timeline visualization."""
    events = timeline_data.get("events", [])
    title = _esc(timeline_data.get("title", "Historical Timeline"))
    dynasty = _esc(timeline_data.get("dynasty", ""))
    time_span = _esc(timeline_data.get("time_span", ""))

    events_json = json.dumps(events, ensure_ascii=False).replace("</", "<\\/")

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #fafafa; padding: 20px 10px; }}
        .tl-header {{ text-align: center; margin-bottom: 24px; }}
        .tl-header h2 {{ color: #c41e3a; font-size: 1.35rem; margin-bottom: 4px; }}
        .tl-header .dynasty {{ color: #8b4513; font-size: 0.95rem; }}
        .tl-header .span {{ color: #666; font-size: 0.85rem; }}

        .timeline {{ position: relative; padding: 10px 0; }}
        .timeline::before {{
            content: '';
            position: absolute;
            left: 28px;
            top: 0; bottom: 0;
            width: 3px;
            background: linear-gradient(180deg, #c41e3a 0%, #f4a460 50%, #8b4513 100%);
            border-radius: 2px;
        }}

        .tl-event {{
            position: relative;
            margin-left: 58px;
            margin-bottom: 18px;
            padding: 14px 16px;
            border-radius: 10px;
            border-left: 4px solid #ccc;
            background: #fff;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
            cursor: pointer;
            transition: all 0.25s ease;
        }}
        .tl-event:hover {{
            transform: translateX(4px);
            box-shadow: 0 4px 16px rgba(0,0,0,0.12);
        }}
        .tl-event.origin  {{ border-left-color: #c41e3a; }}
        .tl-event.context {{ border-left-color: #2196f3; }}
        .tl-event.consequence {{ border-left-color: #ff9800; }}
        .tl-event.related {{ border-left-color: #9c27b0; }}

        .tl-dot {{
            position: absolute;
            left: -40px;
            top: 16px;
            width: 16px; height: 16px;
            border-radius: 50%;
            border: 3px solid #fff;
            box-shadow: 0 0 0 2px #c41e3a;
            z-index: 2;
        }}
        .tl-dot.origin {{ background: #c41e3a; box-shadow: 0 0 0 2px #c41e3a; }}
        .tl-dot.context {{ background: #2196f3; box-shadow: 0 0 0 2px #2196f3; }}
        .tl-dot.consequence {{ background: #ff9800; box-shadow: 0 0 0 2px #ff9800; }}
        .tl-dot.related {{ background: #9c27b0; box-shadow: 0 0 0 2px #9c27b0; }}

        .tl-year {{
            display: inline-block;
            background: #f5f5f5;
            color: #555;
            font-size: 0.78rem;
            font-weight: 600;
            padding: 2px 8px;
            border-radius: 10px;
            margin-bottom: 4px;
        }}
        .tl-title {{
            font-size: 1.02rem;
            font-weight: 700;
            color: #333;
            margin: 4px 0;
        }}
        .tl-desc {{
            font-size: 0.88rem;
            color: #555;
            line-height: 1.55;
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.35s ease;
        }}
        .tl-event.open .tl-desc {{
            max-height: 200px;
        }}
        .tl-source {{
            font-size: 0.75rem;
            color: #999;
            font-style: italic;
            margin-top: 6px;
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.35s ease;
        }}
        .tl-event.open .tl-source {{ max-height: 40px; }}

        .tl-sig {{
            display: inline-block;
            font-size: 0.7rem;
            font-weight: 600;
            padding: 1px 6px;
            border-radius: 8px;
            margin-left: 6px;
            vertical-align: middle;
        }}
        .tl-sig.high {{ background: #fce4ec; color: #c41e3a; }}
        .tl-sig.medium {{ background: #fff3e0; color: #e65100; }}
        .tl-sig.low {{ background: #e8f5e9; color: #2e7d32; }}

        .tl-legend {{
            display: flex;
            justify-content: center;
            gap: 16px;
            margin-top: 18px;
            flex-wrap: wrap;
        }}
        .tl-legend-item {{
            display: flex;
            align-items: center;
            gap: 5px;
            font-size: 0.78rem;
            color: #666;
        }}
        .tl-legend-dot {{
            width: 10px; height: 10px;
            border-radius: 50%;
        }}

        .tl-expand-hint {{
            text-align: center;
            font-size: 0.75rem;
            color: #aaa;
            margin-top: 6px;
        }}
    </style>
    </head>
    <body>
        <div class="tl-header">
            <h2>{title}</h2>
            {"<div class='dynasty'>" + dynasty + "</div>" if dynasty else ""}
            {"<div class='span'>" + time_span + "</div>" if time_span else ""}
        </div>
        <div class="tl-expand-hint">Click any event to expand details</div>
        <div class="timeline" id="timeline"></div>
        <div class="tl-legend">
            <div class="tl-legend-item"><div class="tl-legend-dot" style="background:#c41e3a"></div> Origin</div>
            <div class="tl-legend-item"><div class="tl-legend-dot" style="background:#2196f3"></div> Context</div>
            <div class="tl-legend-item"><div class="tl-legend-dot" style="background:#ff9800"></div> Consequence</div>
            <div class="tl-legend-item"><div class="tl-legend-dot" style="background:#9c27b0"></div> Related</div>
        </div>
    <script>
        const events = {events_json};
        const container = document.getElementById('timeline');

        function esc(s) {{ const d = document.createElement('div'); d.textContent = String(s || ''); return d.innerHTML; }}

        events.forEach((ev, i) => {{
            const cat = ev.category || 'related';
            const sig = ev.significance || 'medium';
            const div = document.createElement('div');
            div.className = 'tl-event ' + cat;
            div.innerHTML = `
                <div class="tl-dot ${{cat}}"></div>
                <span class="tl-year">${{esc(ev.year)}}</span>
                <div class="tl-title">${{esc(ev.title)}} <span class="tl-sig ${{sig}}">${{esc(sig)}}</span></div>
                <div class="tl-desc">${{esc(ev.description)}}</div>
                ${{ev.source ? '<div class="tl-source">Source: ' + esc(ev.source) + '</div>' : ''}}
            `;
            div.addEventListener('click', () => div.classList.toggle('open'));
            container.appendChild(div);

            // Auto-open origin events
            if (cat === 'origin') setTimeout(() => div.classList.add('open'), 150 * i);
        }});
    </script>
    </body>
    </html>
    """


def render_timeline(timeline_data: Dict):
    """Render historical timeline visualization."""
    st.markdown("### 📅 Historical Timeline")

    events = timeline_data.get("events", [])
    if not events:
        st.info("No historical events found for this text.")
        return

    dynasty = timeline_data.get("dynasty", "")
    time_span = timeline_data.get("time_span", "")
    if dynasty or time_span:
        meta_parts = [p for p in [dynasty, time_span] if p]
        st.caption(" | ".join(meta_parts))

    # Interactive HTML timeline
    html = create_timeline_html(timeline_data)
    height = max(300, min(800, 90 * len(events) + 140))
    components.html(html, height=height, scrolling=True)

    # Text summary below the visualization
    with st.expander("📋 Event Details (text view)", expanded=False):
        for ev in events:
            cat_emoji = {"origin": "🔴", "context": "🔵", "consequence": "🟠", "related": "🟣"}.get(ev.get("category", ""), "⚪")
            sig_stars = {"high": "⭐⭐⭐", "medium": "⭐⭐", "low": "⭐"}.get(ev.get("significance", ""), "⭐")
            st.markdown(f"**{cat_emoji} {ev.get('year', '')} — {ev.get('title', '')}** {sig_stars}")
            st.write(ev.get("description", ""))
            if ev.get("source"):
                st.caption(f"Source: {ev['source']}")
            st.markdown("---")


def render_poetry_analysis(data: Dict):
    """Render classical poetry analysis with line-by-line breakdown."""
    # Card header
    st.markdown(
        '<div class="cl-card">'
        '<div class="cl-card-header">📜 Poetry Analysis</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # Title / Author / Dynasty / Form header
    title = data.get("title", "Unknown")
    author = data.get("author", "Unknown")
    dynasty = data.get("dynasty", "")
    form = data.get("form", "")
    header_parts = [f"**{title}**"]
    if author:
        header_parts.append(f"— {author}")
    if dynasty:
        header_parts.append(f"({dynasty})")
    st.markdown(" ".join(header_parts))
    if form:
        st.caption(f"Form: {form}")

    # Line-by-line table
    lines = data.get("lines", [])
    if lines:
        st.markdown("#### 📖 Line-by-Line Breakdown")
        for i, line in enumerate(lines, 1):
            original = _esc(line.get("original", ""))
            pinyin = _esc(line.get("pinyin", ""))
            translation = _esc(line.get("translation", ""))
            tonal = _esc(line.get("tonal_pattern", ""))
            notes = _esc(line.get("notes", ""))

            st.markdown(
                f'<div style="background:#fff8e1;padding:12px 16px;border-radius:8px;'
                f'margin-bottom:8px;border-left:4px solid #c41e3a;">'
                f'<div style="font-size:1.3rem;font-weight:700;color:#333;">{original}</div>'
                f'<div style="color:#c41e3a;font-size:0.95rem;margin:2px 0;">{pinyin}</div>'
                f'<div style="color:#555;font-size:0.95rem;font-style:italic;">{translation}</div>'
                + (f'<div style="color:#8b4513;font-size:0.8rem;margin-top:3px;">Tonal: {tonal}</div>' if tonal else '')
                + (f'<div style="color:#666;font-size:0.82rem;margin-top:3px;">📝 {notes}</div>' if notes else '')
                + '</div>',
                unsafe_allow_html=True,
            )

    # Rhyme scheme
    rhyme = data.get("rhyme_scheme", "")
    if rhyme:
        st.markdown("#### 🎵 Rhyme Scheme")
        st.info(rhyme)

    # Literary devices
    devices = data.get("literary_devices", [])
    if devices:
        st.markdown("#### ✨ Literary Devices")
        for d in devices:
            st.markdown(f"- {d}")

    # Theme
    theme = data.get("theme", "")
    if theme:
        st.markdown("#### 🎯 Theme")
        st.write(theme)

    # Cultural context
    ctx = data.get("cultural_context", "")
    if ctx:
        st.markdown("#### 🏮 Cultural Context")
        st.write(ctx)

    # Appreciation
    appreciation = data.get("appreciation", "")
    if appreciation:
        st.markdown("#### 💎 Appreciation")
        st.write(appreciation)

    # Related poems
    related = data.get("related_poems", [])
    if related:
        st.markdown("#### 📚 Related Poems")
        for rp in related:
            st.markdown(f"- {rp}")


def render_footer():
    """Render a polished branded footer."""
    st.markdown(
        '<div class="cl-footer">'
        '<div class="footer-brand">🏮 CultureLens 文心透镜</div>'
        'Bridging Cultures, One Character at a Time<br>'
        '<span style="font-size:0.75rem;">AI-Powered Chinese Classical Literature Analysis</span>'
        '</div>',
        unsafe_allow_html=True,
    )


def main():
    """Main application"""
    
    # Header
    st.markdown('<h1 class="main-header"><span class="header-icon">🏮</span><span class="header-text">CultureLens 文心透镜</span></h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">AI Companion for Chinese Classical Literature</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        # Logo banner (hardcoded colors — CSS vars don't cascade reliably into sidebar)
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, #c41e3a 0%, #8b1428 100%);
            padding: 2rem 1rem;
            border-radius: 12px;
            text-align: center;
            margin-bottom: 1rem;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        ">
            <div style="font-size: 3.5rem; margin-bottom: 0.5rem; line-height: 1;">🏮</div>
            <div class="sidebar-banner-text" style="color: white !important; font-size: 1.5rem; font-weight: bold; font-family: 'Noto Serif SC', serif; margin-bottom: 0.3rem;">CultureLens</div>
            <div class="sidebar-banner-subtitle" style="color: #d4a847 !important; font-size: 1.2rem; font-family: 'Noto Serif SC', serif;">文心透镜</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Navigation
        st.markdown("### Navigation")
        app_mode = st.radio(
            "Choose a mode:",
            ["🔍 Text Analysis", "📜 Poetry Analysis", "📝 Collaborative Annotation"],
            label_visibility="collapsed",
        )
        
        st.markdown("---")
        
        st.markdown("### Settings")
        
        hsk_level = st.selectbox(
            "Your HSK Level:",
            ["HSK1", "HSK2", "HSK3", "HSK4", "HSK5", "HSK6"],
            index=2
        )
        
        st.markdown("### About")
        st.info(
            "CultureLens helps you understand Chinese classical literature by decoding "
            "cultural meanings, analyzing subtext, and visualizing character relationships."
        )
        
        st.markdown("### Quick Examples")
        if st.button("🦌 指鹿为马"):
            st.session_state.example_text = "指鹿为马"
            st.session_state.example_context = "赵高欲为乱，恐群臣不听，乃先设验，持鹿献于二世，曰：'马也。'"
            st.rerun()
        
        if st.button("🌸 红楼梦片段"):
            st.session_state.example_text = "黛玉冷笑道：'我说呢，亏在那里绊住了。原来有新人了，比不得我这老人了。'"
            st.session_state.example_context = "宝玉未来看黛玉，黛玉心中不悦"
            st.rerun()
        
        if st.button("⚔️ 金盆洗手"):
            st.session_state.example_text = "金盆洗手"
            st.session_state.example_context = "武林人士说他要金盆洗手，从此退出江湖。"
            st.rerun()
        
        if st.button("🍑 桃园结义"):
            st.session_state.example_text = "不求同年同月同日生，但求同年同月同日死"
            st.session_state.example_context = "刘备、关羽、张飞在桃园义结金兰，焚香再拜而说誓"
            st.rerun()

        if st.button("📜 静夜思 (Li Bai)"):
            st.session_state.poetry_text = "床前明月光，疑是地上霜。举头望明月，低头思故乡。"
            st.session_state.poetry_title = "静夜思"
            st.session_state.poetry_author = "李白"
            st.rerun()

        # ── Analysis History ──
        if st.session_state.get("analysis_history"):
            st.markdown("---")
            st.markdown("### 📜 Recent Analyses")
            for i, entry in enumerate(reversed(st.session_state["analysis_history"][-8:])):
                trunc = _esc(entry["text"][:20] + ("…" if len(entry["text"]) > 20 else ""))
                time_str = _esc(entry["time"])
                st.markdown(
                    f'<div class="history-item">'
                    f'<div class="history-text">{trunc}</div>'
                    f'<div class="history-time">{time_str}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                if st.button(f"📋 Load", key=f"hist_{i}", use_container_width=True):
                    st.session_state.example_text = entry["text"]
                    st.session_state.example_context = entry.get("context", "")
                    st.rerun()
    
    # ── Route based on navigation ──
    if app_mode == "📝 Collaborative Annotation":
        render_annotation_page()
        render_footer()
        return

    if app_mode == "📜 Poetry Analysis":
        st.markdown("### 📜 Classical Poetry Analysis (诗词)")

        # ── Poem Database Browser ──
        with st.expander("📚 Browse Poem Database", expanded=False):
            bcol1, bcol2 = st.columns([3, 2])
            with bcol1:
                db_search = st.text_input(
                    "🔍 Search title / author / content:",
                    key="poem_db_search",
                    placeholder="e.g. 静夜思, 李白, 月",
                )
            with bcol2:
                db_author = st.text_input(
                    "👤 Filter by author:",
                    key="poem_db_author",
                    placeholder="e.g. 王维",
                )

            params: dict = {"limit": 100}
            if db_search:
                params["search"] = db_search
            if db_author:
                params["author"] = db_author

            try:
                db_resp = requests.get(
                    f"{API_BASE_URL}/poems", params=params, timeout=8
                )
                if db_resp.status_code == 200:
                    db_result = db_resp.json()
                    db_poems = db_result.get("poems", [])
                    db_total = db_result.get("total", 0)

                    if db_poems:
                        st.caption(
                            f"Showing {len(db_poems)} of {db_total} poems"
                            + (" — refine your search to see more" if db_total > 100 else "")
                        )
                        options = [
                            f"{p['title']} — {p['author']}" for p in db_poems
                        ]
                        db_sel_idx = st.selectbox(
                            "Select a poem:",
                            range(len(options)),
                            format_func=lambda i: options[i],
                            key="poem_db_select",
                        )
                        sel_poem = db_poems[db_sel_idx]

                        # Preview the poem text
                        st.text(sel_poem["poem_text"])
                        if sel_poem.get("themes"):
                            st.caption(f"Themes: {_esc(sel_poem['themes'])}")

                        if st.button(
                            "📥 Load this poem for analysis",
                            use_container_width=True,
                            key="load_db_poem_btn",
                        ):
                            st.session_state.poetry_text = sel_poem["poem_text"]
                            st.session_state.poetry_title = sel_poem["title"]
                            st.session_state.poetry_author = sel_poem["author"]
                            st.rerun()
                    else:
                        st.info("No poems found. Try different search terms.")
                else:
                    st.warning("Could not load poem database.")
            except requests.exceptions.ConnectionError:
                st.warning("Backend not reachable. Start the backend to browse poems.")
            except Exception:
                st.warning("Could not load poem database.")

        poem_text = st.text_area(
            "Enter a classical Chinese poem:",
            value=st.session_state.get("poetry_text", ""),
            height=120,
            placeholder="Example: 床前明月光，疑是地上霜。举头望明月，低头思故乡。",
        )
        render_char_counter(poem_text)
        pcol1, pcol2 = st.columns(2)
        with pcol1:
            poem_title = st.text_input(
                "Title (optional):",
                value=st.session_state.get("poetry_title", ""),
                placeholder="e.g. 静夜思",
            )
        with pcol2:
            poem_author = st.text_input(
                "Author (optional):",
                value=st.session_state.get("poetry_author", ""),
                placeholder="e.g. 李白",
            )

        # Audio pronunciation for the poem
        if poem_text and poem_text.strip():
            with st.expander("🔊 Pronunciation Guide", expanded=False):
                hsk_speed_map = {
                    "HSK1": 0, "HSK2": 0, "HSK3": 1,
                    "HSK4": 1, "HSK5": 2, "HSK6": 2,
                }
                col_voice, col_speed, col_play = st.columns([2, 2, 2])
                with col_voice:
                    voice_choice = st.selectbox(
                        "Voice:",
                        ["xiaoxiao", "xiaoyi", "yunjian", "yunxi", "yunyang"],
                        format_func=lambda v: {
                            "xiaoxiao": "👩 Xiaoxiao (warm)",
                            "xiaoyi": "👩 Xiaoyi (lively)",
                            "yunjian": "👨 Yunjian (confident)",
                            "yunxi": "👨 Yunxi (cheerful)",
                            "yunyang": "👨 Yunyang (professional)",
                        }.get(v, v),
                        key="poetry_audio_voice",
                    )
                with col_speed:
                    speed_choice = st.selectbox(
                        "Speed:",
                        ["slow", "medium", "fast"],
                        index=hsk_speed_map.get(hsk_level, 1),
                        format_func=lambda s: {
                            "slow": "🐢 Slow (HSK 1-2)",
                            "medium": "🚶 Medium (HSK 3-4)",
                            "fast": "🏃 Fast (HSK 5-6)",
                        }.get(s, s),
                        key="poetry_audio_speed",
                    )
                with col_play:
                    st.markdown("<br>", unsafe_allow_html=True)
                    play_clicked = st.button("🔊 Listen", use_container_width=True, key="play_poetry")

                if play_clicked:
                    with st.spinner("Generating audio..."):
                        audio = fetch_pronunciation(poem_text.strip()[:500], speed_choice, voice_choice)
                        if audio:
                            st.session_state["poetry_audio"] = audio
                            st.session_state["poetry_audio_text"] = poem_text.strip()[:500]
                        else:
                            st.warning("Could not generate audio. Check backend connection.")

                if st.session_state.get("poetry_audio") and st.session_state.get("poetry_audio_text") == poem_text.strip()[:500]:
                    render_audio_player(st.session_state["poetry_audio"])

        analyze_poem = st.button("📜 Analyze Poem", type="primary", use_container_width=True)

        if poem_text and poem_text.strip() and analyze_poem:
            request_data = {
                "text": poem_text.strip(),
                "hsk_level": hsk_level,
            }
            if poem_title and poem_title.strip():
                request_data["title"] = poem_title.strip()
            if poem_author and poem_author.strip():
                request_data["author"] = poem_author.strip()

            with st.spinner("📜 Analyzing poem... This may take a moment..."):
                response = call_api("/analyze/poetry", request_data)

                if response:
                    save_to_history(poem_text.strip(), "", "poetry")
                    render_success_banner()
                    render_poetry_analysis(response)
                    export_results_json(response, f"poetry_{_safe_filename(poem_title or poem_text)}.json")

        elif analyze_poem:
            st.warning("Please enter a poem to analyze.")

        render_footer()
        return
    
    # ── Main analysis content (original) ──
    st.markdown("### 📝 Enter Chinese Text")
    
    # Text input
    text = st.text_area(
        "Select or enter Chinese text to analyze:",
        value=st.session_state.get("example_text", ""),
        height=100,
        placeholder="Example: 指鹿为马"
    )
    render_char_counter(text)
    
    context = st.text_area(
        "Context (optional - ±500 characters around the text):",
        value=st.session_state.get("example_context", ""),
        height=80,
        placeholder="Surrounding text or scene description..."
    )
    render_char_counter(context)
    
    # ── Audio Pronunciation Section ──
    if text and text.strip():
        with st.expander("🔊 Pronunciation Guide", expanded=False):
            hsk_speed_map = {
                "HSK1": 0, "HSK2": 0, "HSK3": 1,
                "HSK4": 1, "HSK5": 2, "HSK6": 2,
            }
            col_voice, col_speed, col_play = st.columns([2, 2, 2])
            with col_voice:
                voice_choice = st.selectbox(
                    "Voice:",
                    ["xiaoxiao", "xiaoyi", "yunjian", "yunxi", "yunyang"],
                    format_func=lambda v: {
                        "xiaoxiao": "👩 Xiaoxiao (warm)",
                        "xiaoyi": "👩 Xiaoyi (lively)",
                        "yunjian": "👨 Yunjian (confident)",
                        "yunxi": "👨 Yunxi (cheerful)",
                        "yunyang": "👨 Yunyang (professional)",
                    }.get(v, v),
                    key="audio_voice",
                )
            with col_speed:
                speed_choice = st.selectbox(
                    "Speed:",
                    ["slow", "medium", "fast"],
                    index=hsk_speed_map.get(hsk_level, 1),
                    format_func=lambda s: {
                        "slow": "🐢 Slow (HSK 1-2)",
                        "medium": "🚶 Medium (HSK 3-4)",
                        "fast": "🏃 Fast (HSK 5-6)",
                    }.get(s, s),
                    key="audio_speed",
                )
            with col_play:
                st.markdown("<br>", unsafe_allow_html=True)
                play_clicked = st.button("🔊 Listen", use_container_width=True, key="play_main")
            
            if play_clicked:
                with st.spinner("Generating audio..."):
                    audio = fetch_pronunciation(text.strip()[:500], speed_choice, voice_choice)
                    if audio:
                        st.session_state["last_audio"] = audio
                        st.session_state["last_audio_text"] = text.strip()[:500]
                    else:
                        st.warning("Could not generate audio. Check backend connection.")
            
            if st.session_state.get("last_audio") and st.session_state.get("last_audio_text") == text.strip()[:500]:
                render_audio_player(st.session_state["last_audio"])
    
    # Analysis buttons
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        analyze_all = st.button("🔍 Analyze All", type="primary", use_container_width=True)
    
    with col2:
        analyze_cultural = st.button("📚 Cultural Only", use_container_width=True)
    
    with col3:
        analyze_subtext = st.button("💭 Subtext Only", use_container_width=True)
    
    with col4:
        analyze_relationships = st.button("🕸️ Relationships Only", use_container_width=True)
    
    with col5:
        analyze_timeline = st.button("📅 Timeline Only", use_container_width=True)
    
    # Process analysis
    if text and text.strip():
        request_data = {
            "text": text.strip(),
            "context": context.strip() if context and context.strip() else None,
            "hsk_level": hsk_level
        }
        
        if analyze_all:
            with st.spinner("🔮 Analyzing... This may take a moment..."):
                response = call_api("/analyze/text", request_data)
                
                if response:
                    save_to_history(text.strip(), context.strip() if context else "")
                    render_success_banner(response.get("processing_time_ms", 0))
                    
                    # Create tabs
                    tab1, tab2, tab3, tab4 = st.tabs(["📚 Cultural", "💭 Subtext", "🕸️ Relationships", "📅 Timeline"])
                    
                    with tab1:
                        if response.get("cultural_explanation"):
                            render_cultural_explanation(response["cultural_explanation"])
                    
                    with tab2:
                        if response.get("subtext_analysis"):
                            render_subtext_analysis(response["subtext_analysis"])
                    
                    with tab3:
                        if response.get("relationship_graph"):
                            render_relationship_graph(response["relationship_graph"])
                    
                    with tab4:
                        if response.get("timeline"):
                            render_timeline(response["timeline"])
                        else:
                            st.info("No timeline data available for this text.")
                    
                    # Export button
                    st.markdown('<div class="cl-divider"></div>', unsafe_allow_html=True)
                    export_results_json(response, f"culturelens_{_safe_filename(text)}.json")
        
        elif analyze_cultural:
            with st.spinner("📚 Analyzing cultural meaning..."):
                response = call_api("/analyze/cultural", request_data)
                
                if response:
                    save_to_history(text.strip(), context.strip() if context else "", "cultural")
                    render_success_banner()
                    render_cultural_explanation(response)
                    export_results_json(response, f"cultural_{_safe_filename(text)}.json")
        
        elif analyze_subtext:
            with st.spinner("💭 Analyzing subtext..."):
                response = call_api("/analyze/subtext", {
                    "text": text.strip(),
                    "context": context.strip() if context and context.strip() else None,
                    "hsk_level": hsk_level
                })
                
                if response:
                    save_to_history(text.strip(), context.strip() if context else "", "subtext")
                    render_success_banner()
                    render_subtext_analysis(response)
                    export_results_json(response, f"subtext_{_safe_filename(text)}.json")
        
        elif analyze_relationships:
            with st.spinner("🕸️ Generating relationship graph..."):
                response = call_api("/analyze/relationships", {
                    "text": text.strip(),
                    "context": context.strip() if context and context.strip() else None
                })
                
                if response:
                    save_to_history(text.strip(), context.strip() if context else "", "relationships")
                    render_success_banner()
                    render_relationship_graph(response)
                    export_results_json(response, f"relationships_{_safe_filename(text)}.json")
        
        elif analyze_timeline:
            with st.spinner("📅 Generating historical timeline..."):
                response = call_api("/analyze/timeline", request_data)
                
                if response:
                    save_to_history(text.strip(), context.strip() if context else "", "timeline")
                    render_success_banner()
                    render_timeline(response)
                    export_results_json(response, f"timeline_{_safe_filename(text)}.json")
    
    elif not text or not text.strip():
        # ── Hero Welcome Section ──
        st.markdown("""
        <div class="hero-container">
            <div class="hero-emoji">🏮</div>
            <div class="hero-title">Welcome to CultureLens</div>
            <div class="hero-desc">
                Enter Chinese classical text above to unlock its cultural meaning,
                hidden subtext, character relationships, and historical context.
                Try one of the quick examples in the sidebar to get started!
            </div>
            <div class="feature-grid">
                <div class="feature-card">
                    <div class="feature-icon">📚</div>
                    <div class="feature-title">Cultural Decoding</div>
                    <div class="feature-desc">Symbolism, history & cross-cultural analogies</div>
                </div>
                <div class="feature-card">
                    <div class="feature-icon">💭</div>
                    <div class="feature-title">Subtext Analysis</div>
                    <div class="feature-desc">Hidden meanings & emotional undertones</div>
                </div>
                <div class="feature-card">
                    <div class="feature-icon">🕸️</div>
                    <div class="feature-title">Relationship Map</div>
                    <div class="feature-desc">Character dynamics & social networks</div>
                </div>
                <div class="feature-card">
                    <div class="feature-icon">📅</div>
                    <div class="feature-title">Timeline</div>
                    <div class="feature-desc">Historical events in context</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    render_footer()


if __name__ == "__main__":
    main()
