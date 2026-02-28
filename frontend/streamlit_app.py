"""
CultureLens Frontend - Streamlit Application
Interactive UI for Chinese classical literature analysis
"""

import streamlit as st
import requests
import json
import base64
from typing import Dict, Optional
import streamlit.components.v1 as components
from annotation_page import render_annotation_page

# API configuration
API_BASE_URL = "http://localhost:8001"

# Page config
st.set_page_config(
    page_title="CultureLens 文心透镜",
    page_icon="🏮",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #c41e3a;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .cultural-section {
        background-color: #fff8e1;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }
    .subtext-section {
        background-color: #e8f5e9;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }
    .character-badge {
        display: inline-block;
        background-color: #c41e3a;
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 15px;
        margin: 0.2rem;
        font-size: 0.9rem;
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
    
    # Convert to JSON strings
    nodes_json = json.dumps(nodes)
    links_json = json.dumps(links)
    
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
                .attr("stroke-width", d => d.value / 2);
            
            // Create nodes
            const node = svg.append("g")
                .selectAll("circle")
                .data(nodes)
                .join("circle")
                .attr("class", "node")
                .attr("r", d => (d.size || 5) * 1.5)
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
    """Render cultural explanation"""
    st.markdown("### 📚 Cultural Explanation")
    
    with st.container():
        st.markdown('<div class="cultural-section">', unsafe_allow_html=True)
        
        st.markdown("**Literal Meaning:**")
        st.write(explanation.get("literal", "N/A"))
        
        st.markdown("**Cultural Meaning:**")
        st.write(explanation.get("cultural_meaning", "N/A"))
        
        if explanation.get("historical_background"):
            st.markdown("**Historical Background:**")
            st.write(explanation["historical_background"])
        
        st.markdown("**Western Analogy:**")
        st.info(explanation.get("western_analogy", "N/A"))
        
        if explanation.get("modern_usage"):
            st.markdown("**Modern Usage:**")
            st.write(explanation["modern_usage"])
        
        st.markdown('</div>', unsafe_allow_html=True)


def render_subtext_analysis(analysis: Dict):
    """Render subtext analysis"""
    st.markdown("### 💭 Subtext Analysis")
    
    with st.container():
        st.markdown('<div class="subtext-section">', unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Surface Meaning:**")
            st.write(analysis.get("surface_meaning", "N/A"))
        
        with col2:
            st.markdown("**Implied Meaning:**")
            st.write(analysis.get("implied_meaning", "N/A"))
        
        st.markdown("**Emotional Tone:**")
        st.warning(f"🎭 {analysis.get('emotional_tone', 'N/A')}")
        
        if analysis.get("hidden_intention"):
            st.markdown("**Hidden Intention:**")
            st.write(analysis["hidden_intention"])
        
        st.markdown("**Why Indirect?**")
        st.write(analysis.get("why_indirect", "N/A"))
        
        st.markdown('</div>', unsafe_allow_html=True)


def render_relationship_graph(graph: Dict):
    """Render relationship graph"""
    st.markdown("### 🕸️ Relationship Graph")
    
    characters = graph.get("characters", [])
    relationships = graph.get("relationships", [])
    graph_json = graph.get("graph_json", {})
    
    # Display characters
    if characters:
        st.markdown("**Characters:**")
        for char in characters:
            st.markdown(f'<span class="character-badge">{char}</span>', unsafe_allow_html=True)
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


def main():
    """Main application"""
    
    # Header
    st.markdown('<h1 class="main-header">🏮 CultureLens 文心透镜</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">AI Companion for Chinese Classical Literature</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        # Logo banner using HTML/CSS (always works without external dependencies)
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, #c41e3a 0%, #8b1428 100%);
            padding: 2rem 1rem;
            border-radius: 10px;
            text-align: center;
            margin-bottom: 1rem;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        ">
            <div style="font-size: 3rem; margin-bottom: 0.5rem;">🏮</div>
            <div style="color: white; font-size: 1.5rem; font-weight: bold; margin-bottom: 0.3rem;">CultureLens</div>
            <div style="color: #ffd700; font-size: 1.2rem;">文心透镜</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Navigation
        st.markdown("### Navigation")
        app_mode = st.radio(
            "Choose a mode:",
            ["🔍 Text Analysis", "📝 Collaborative Annotation"],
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
    
    # ── Route based on navigation ──
    if app_mode == "📝 Collaborative Annotation":
        render_annotation_page()
        # Footer
        st.markdown("---")
        st.markdown(
            '<div style="text-align: center; color: #666;">'
            'CultureLens 文心透镜 | AI-Powered Chinese Literature Analysis'
            '</div>',
            unsafe_allow_html=True
        )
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
    
    context = st.text_area(
        "Context (optional - ±500 characters around the text):",
        value=st.session_state.get("example_context", ""),
        height=80,
        placeholder="Surrounding text or scene description..."
    )
    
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
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        analyze_all = st.button("🔍 Analyze All", type="primary", use_container_width=True)
    
    with col2:
        analyze_cultural = st.button("📚 Cultural Only", use_container_width=True)
    
    with col3:
        analyze_subtext = st.button("💭 Subtext Only", use_container_width=True)
    
    with col4:
        analyze_relationships = st.button("🕸️ Relationships Only", use_container_width=True)
    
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
                    st.success(f"✅ Analysis complete! (Processing time: {response.get('processing_time_ms', 0):.0f}ms)")
                    
                    # Create tabs
                    tab1, tab2, tab3 = st.tabs(["📚 Cultural", "💭 Subtext", "🕸️ Relationships"])
                    
                    with tab1:
                        if response.get("cultural_explanation"):
                            render_cultural_explanation(response["cultural_explanation"])
                    
                    with tab2:
                        if response.get("subtext_analysis"):
                            render_subtext_analysis(response["subtext_analysis"])
                    
                    with tab3:
                        if response.get("relationship_graph"):
                            render_relationship_graph(response["relationship_graph"])
        
        elif analyze_cultural:
            with st.spinner("📚 Analyzing cultural meaning..."):
                response = call_api("/analyze/cultural", request_data)
                
                if response:
                    st.success("✅ Cultural analysis complete!")
                    render_cultural_explanation(response)
        
        elif analyze_subtext:
            with st.spinner("💭 Analyzing subtext..."):
                response = call_api("/analyze/subtext", {
                    "text": text.strip(),
                    "context": context.strip() if context and context.strip() else None,
                    "hsk_level": hsk_level
                })
                
                if response:
                    st.success("✅ Subtext analysis complete!")
                    render_subtext_analysis(response)
        
        elif analyze_relationships:
            with st.spinner("🕸️ Generating relationship graph..."):
                response = call_api("/analyze/relationships", {
                    "text": text.strip(),
                    "context": context.strip() if context and context.strip() else None
                })
                
                if response:
                    st.success("✅ Relationship graph generated!")
                    render_relationship_graph(response)
    
    elif not text or not text.strip():
        st.info("👆 Enter some Chinese text above to start analyzing, or try the quick examples in the sidebar!")
    
    # Footer
    st.markdown("---")
    st.markdown(
        '<div style="text-align: center; color: #666;">'
        'CultureLens 文心透镜 | AI-Powered Chinese Literature Analysis'
        '</div>',
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
