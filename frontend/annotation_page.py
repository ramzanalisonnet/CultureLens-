"""
Collaborative Annotation Page for CultureLens
Real-time collaborative text annotation with WebSocket sync
"""

import streamlit as st
import streamlit.components.v1 as components
import requests
import json
import os
from typing import List

API_BASE_URL = os.getenv("CULTURELENS_API_URL", "http://localhost:8001")
WS_BASE_URL = API_BASE_URL.replace("http://", "ws://").replace("https://", "wss://")


# ─── API helpers ──────────────────────────────────────────────────────────────

def api_get(path: str):
    try:
        r = requests.get(f"{API_BASE_URL}{path}", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def api_post(path: str, data: dict):
    try:
        r = requests.post(f"{API_BASE_URL}{path}", json=data, timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def api_delete(path: str):
    try:
        r = requests.delete(f"{API_BASE_URL}{path}", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


# ─── Rendered annotated text (HTML with highlights) ──────────────────────────

def build_realtime_widget(session_id: str, source_text: str, annotations: List[dict], user_name: str) -> str:
    """
    Build a self-contained HTML/JS widget that:
    - Renders the source text with existing highlights
    - Allows text selection + annotation via a popup
    - Connects to the WebSocket for real-time updates
    """
    annotations_json = json.dumps(annotations, ensure_ascii=False)
    source_escaped = json.dumps(source_text, ensure_ascii=False)

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        * {{ margin:0; padding:0; box-sizing:border-box; }}
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background:#fff; }}
        #text-container {{
            font-size: 1.35rem;
            line-height: 2.4;
            letter-spacing: 0.5px;
            padding: 1.2rem;
            border: 2px solid #e0d4c8;
            border-radius: 10px;
            background: #fffef8;
            user-select: text;
            cursor: text;
            min-height: 120px;
            position: relative;
        }}
        .ann-span {{
            padding: 2px 1px;
            border-radius: 3px;
            cursor: help;
            position: relative;
        }}
        .ann-span:hover::after {{
            content: attr(data-tooltip);
            position: absolute;
            bottom: 110%;
            left: 50%;
            transform: translateX(-50%);
            background: #333;
            color: #fff;
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 0.8rem;
            white-space: pre-line;
            max-width: 320px;
            z-index: 1000;
            pointer-events: none;
            line-height: 1.4;
        }}
        #popup {{
            display: none;
            position: fixed;
            background: #fff;
            border: 2px solid #c41e3a;
            border-radius: 12px;
            padding: 16px;
            box-shadow: 0 8px 30px rgba(0,0,0,0.18);
            z-index: 1000;
            min-width: 320px;
        }}
        #popup h4 {{ color:#c41e3a; margin-bottom:8px; font-size:0.95rem; }}
        #popup .selected {{ background:#fff3cd; padding:6px 10px; border-radius:6px; margin-bottom:10px; font-size:1.1rem; }}
        #popup textarea {{ width:100%; height:60px; border:1px solid #ddd; border-radius:6px; padding:8px; font-size:0.9rem; resize:vertical; }}
        #popup .color-row {{ display:flex; gap:6px; margin:8px 0; }}
        #popup .color-btn {{ width:28px; height:28px; border-radius:50%; border:2px solid #ccc; cursor:pointer; }}
        #popup .color-btn.active {{ border-color:#333; transform:scale(1.15); }}
        #popup .btn-row {{ display:flex; gap:8px; margin-top:10px; }}
        #popup button {{ padding:6px 18px; border-radius:6px; border:none; cursor:pointer; font-size:0.9rem; }}
        #popup .btn-save {{ background:#c41e3a; color:#fff; }}
        #popup .btn-save:hover {{ background:#a01830; }}
        #popup .btn-cancel {{ background:#eee; color:#333; }}

        #annotation-list {{
            margin-top: 14px;
            max-height: 260px;
            overflow-y: auto;
        }}
        .ann-item {{
            display: flex;
            align-items: flex-start;
            gap: 10px;
            padding: 10px 12px;
            border-left: 4px solid;
            background: #fafafa;
            border-radius: 0 8px 8px 0;
            margin-bottom: 8px;
            font-size: 0.88rem;
        }}
        .ann-item .ann-text {{ font-weight:600; }}
        .ann-item .ann-note {{ color:#555; }}
        .ann-item .ann-user {{ color:#999; font-size:0.78rem; }}
        .ann-item .ann-ai {{ color:#2e7d32; font-style:italic; font-size:0.82rem; margin-top:4px; }}
        .ann-item .delete-btn {{
            margin-left:auto; cursor:pointer; color:#c41e3a; border:none;
            background:none; font-size:1rem; padding:0 4px;
        }}
        .ann-item .delete-btn:hover {{ color:#a01830; }}

        #ws-status {{
            position: absolute;
            top: 8px;
            right: 12px;
            font-size: 0.75rem;
            padding: 3px 10px;
            border-radius: 10px;
        }}
        .ws-connected {{ background:#e8f5e9; color:#2e7d32; }}
        .ws-disconnected {{ background:#ffebee; color:#c62828; }}
        #live-users {{
            font-size: 0.8rem;
            color: #666;
            margin-top: 6px;
        }}
    </style>
    </head>
    <body>
    <div style="position:relative;">
        <span id="ws-status" class="ws-disconnected">Connecting...</span>
        <div id="text-container"></div>
        <div id="live-users"></div>
    </div>

    <div id="popup">
        <h4>Add Annotation</h4>
        <div class="selected" id="popup-selected"></div>
        <textarea id="popup-note" placeholder="Your annotation note..."></textarea>
        <div class="color-row">
            <div class="color-btn active" style="background:#ffeb3b" data-color="#ffeb3b"></div>
            <div class="color-btn" style="background:#81d4fa" data-color="#81d4fa"></div>
            <div class="color-btn" style="background:#a5d6a7" data-color="#a5d6a7"></div>
            <div class="color-btn" style="background:#ef9a9a" data-color="#ef9a9a"></div>
            <div class="color-btn" style="background:#ce93d8" data-color="#ce93d8"></div>
            <div class="color-btn" style="background:#ffcc80" data-color="#ffcc80"></div>
        </div>
        <div class="btn-row">
            <button class="btn-save" onclick="saveAnnotation()">Save</button>
            <button class="btn-cancel" onclick="closePopup()">Cancel</button>
        </div>
    </div>

    <div id="annotation-list"></div>

    <script>
        const SESSION_ID = "{session_id}";
        const USER_NAME = {json.dumps(user_name)};
        const SOURCE_TEXT = {source_escaped};
        const API_BASE = "{API_BASE_URL}";
        const WS_URL = "{WS_BASE_URL}/ws/annotations/{session_id}";
        let annotations = {annotations_json};
        let selectedColor = "#ffeb3b";
        let selStart = -1, selEnd = -1, selText = "";

        // ── Render text with highlights ──
        function renderText() {{
            const container = document.getElementById('text-container');

            // build per-char annotation map
            const charAnns = {{}};
            annotations.forEach(a => {{
                for (let i = a.start_offset; i < Math.min(a.end_offset, SOURCE_TEXT.length); i++) {{
                    if (!charAnns[i]) charAnns[i] = [];
                    charAnns[i].push(a);
                }}
            }});

            let html = '';
            for (let i = 0; i < SOURCE_TEXT.length; i++) {{
                const ch = SOURCE_TEXT[i].replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
                if (charAnns[i]) {{
                    const color = charAnns[i][0].color || '#ffeb3b';
                    const tips = charAnns[i].map(a => a.user_name + ': ' + a.note).join('\\n');
                    html += '<span class="ann-span" style="background-color:' + color + ';" data-tooltip="' + tips.replace(/"/g, '&quot;') + '">' + ch + '</span>';
                }} else {{
                    html += ch;
                }}
            }}
            container.innerHTML = html;
        }}

        // ── Render annotation list ──
        function renderAnnotationList() {{
            const list = document.getElementById('annotation-list');
            if (!annotations.length) {{
                list.innerHTML = '<div style="text-align:center;color:#999;padding:1rem;">No annotations yet. Select text above to add one!</div>';
                return;
            }}
            let html = '';
            annotations.forEach(a => {{
                html += '<div class="ann-item" style="border-color:' + (a.color || '#ffeb3b') + ';">';
                html += '<div>';
                html += '<div class="ann-text">"' + a.selected_text.replace(/</g,'&lt;') + '"</div>';
                html += '<div class="ann-note">' + a.note.replace(/</g,'&lt;') + '</div>';
                if (a.ai_insight) html += '<div class="ann-ai">🤖 ' + a.ai_insight.replace(/</g,'&lt;') + '</div>';
                html += '<div class="ann-user">— ' + a.user_name + '</div>';
                html += '</div>';
                html += '<button class="delete-btn" onclick="deleteAnn(\'' + a.id + '\')" title="Delete">✕</button>';
                html += '</div>';
            }});
            list.innerHTML = html;
        }}

        // ── Text selection handling ──
        document.getElementById('text-container').addEventListener('mouseup', function(e) {{
            const sel = window.getSelection();
            const selStr = sel.toString().trim();
            if (!selStr) return;

            // compute offset in SOURCE_TEXT
            const container = document.getElementById('text-container');
            const range = sel.getRangeAt(0);

            // walk text nodes to find character offset
            let offset = 0;
            let startOff = -1, endOff = -1;
            const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, null, false);
            let node;
            while (node = walker.nextNode()) {{
                const nodeLen = node.textContent.length;
                if (node === range.startContainer) startOff = offset + range.startOffset;
                if (node === range.endContainer) endOff = offset + range.endOffset;
                offset += nodeLen;
            }}
            // fallback: indexOf
            if (startOff < 0) startOff = SOURCE_TEXT.indexOf(selStr);
            if (endOff < 0 && startOff >= 0) endOff = startOff + selStr.length;
            if (startOff < 0 || endOff < 0) return;

            selStart = startOff;
            selEnd = endOff;
            selText = selStr;

            // show popup near cursor
            const popup = document.getElementById('popup');
            popup.style.display = 'block';
            popup.style.left = Math.min(e.clientX, window.innerWidth - 360) + 'px';
            popup.style.top = Math.min(e.clientY + 10, window.innerHeight - 260) + 'px';
            document.getElementById('popup-selected').textContent = selStr;
            document.getElementById('popup-note').value = '';
            document.getElementById('popup-note').focus();
        }});

        function closePopup() {{
            document.getElementById('popup').style.display = 'none';
            window.getSelection().removeAllRanges();
        }}

        // ── Color picker ──
        document.querySelectorAll('.color-btn').forEach(btn => {{
            btn.addEventListener('click', () => {{
                document.querySelectorAll('.color-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                selectedColor = btn.getAttribute('data-color');
            }});
        }});

        // ── Save annotation via REST (broadcasts via WS) ──
        async function saveAnnotation() {{
            const note = document.getElementById('popup-note').value.trim();
            if (!note) {{ alert('Please enter a note.'); return; }}
            closePopup();

            const body = {{
                session_id: SESSION_ID,
                user_name: USER_NAME,
                text: SOURCE_TEXT,
                start_offset: selStart,
                end_offset: selEnd,
                selected_text: selText,
                note: note,
                color: selectedColor
            }};

            try {{
                const resp = await fetch(API_BASE + '/annotations/sessions/' + SESSION_ID + '/annotate', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify(body)
                }});
                if (!resp.ok) throw new Error('HTTP ' + resp.status);
                // WS broadcast will update the UI
            }} catch(err) {{
                console.error('Save failed:', err);
                alert('Failed to save annotation: ' + err.message);
            }}
        }}

        // ── Delete annotation ──
        async function deleteAnn(id) {{
            try {{
                const resp = await fetch(API_BASE + '/annotations/sessions/' + SESSION_ID + '/' + id, {{
                    method: 'DELETE'
                }});
                if (!resp.ok) throw new Error('HTTP ' + resp.status);
            }} catch(err) {{
                console.error('Delete failed:', err);
            }}
        }}

        // ── WebSocket for real-time sync ──
        let ws;
        let pingInterval = null;
        function connectWS() {{
            ws = new WebSocket(WS_URL);
            const status = document.getElementById('ws-status');

            ws.onopen = () => {{
                status.textContent = '● Live';
                status.className = 'ws-connected';
            }};

            ws.onclose = () => {{
                status.textContent = '○ Reconnecting...';
                status.className = 'ws-disconnected';
                if (pingInterval) {{ clearInterval(pingInterval); pingInterval = null; }}
                setTimeout(connectWS, 2000);
            }};

            ws.onerror = () => {{
                status.textContent = '○ Disconnected';
                status.className = 'ws-disconnected';
            }};

            ws.onmessage = (event) => {{
                const msg = JSON.parse(event.data);
                if (msg.type === 'sync') {{
                    annotations = msg.annotations || [];
                    renderText();
                    renderAnnotationList();
                }} else if (msg.type === 'annotation_added') {{
                    // avoid duplicates
                    if (!annotations.find(a => a.id === msg.annotation.id)) {{
                        annotations.push(msg.annotation);
                    }}
                    renderText();
                    renderAnnotationList();
                }} else if (msg.type === 'annotation_updated') {{
                    annotations = annotations.map(a => a.id === msg.annotation.id ? msg.annotation : a);
                    renderText();
                    renderAnnotationList();
                }} else if (msg.type === 'annotation_deleted') {{
                    annotations = annotations.filter(a => a.id !== msg.annotation_id);
                    renderText();
                    renderAnnotationList();
                }}
            }};

            // keep alive
            if (pingInterval) clearInterval(pingInterval);
            pingInterval = setInterval(() => {{
                if (ws.readyState === WebSocket.OPEN) {{
                    ws.send(JSON.stringify({{ type: 'ping' }}));
                }}
            }}, 25000);
        }}

        // ── Init ──
        renderText();
        renderAnnotationList();
        connectWS();
    </script>
    </body>
    </html>
    """


def render_annotation_page():
    """Main annotation page rendered inside the Streamlit app."""
    st.markdown("### 📝 Collaborative Text Annotation")
    st.caption("Select text to annotate, share the session ID so others can join in real-time.")

    # ── Tabs: create / join ──
    tab_create, tab_join = st.tabs(["➕ New Session", "🔗 Join Session"])

    with tab_create:
        with st.form("create_session_form"):
            title = st.text_input("Session Title", placeholder="e.g., Chapter 1 - Dream of the Red Chamber")
            source_text = st.text_area(
                "Paste Chinese text to annotate collaboratively",
                height=160,
                placeholder="Paste a passage from a Chinese classical text here..."
            )
            user_name = st.text_input("Your Display Name", value=st.session_state.get("ann_user", ""))
            submitted = st.form_submit_button("Create Session", type="primary")

        if submitted and title and source_text and user_name:
            st.session_state["ann_user"] = user_name
            result = api_post("/annotations/sessions", {
                "title": title,
                "source_text": source_text,
                "user_name": user_name,
            })
            if result:
                st.session_state["ann_session_id"] = result["session_id"]
                st.success(f"Session created! ID: **{result['session_id']}**")
                st.rerun()

    with tab_join:
        col1, col2 = st.columns([3, 1])
        with col1:
            join_id = st.text_input("Session ID", placeholder="Paste session ID here...")
        with col2:
            join_name = st.text_input("Your Name", value=st.session_state.get("ann_user", ""))
        if st.button("Join Session") and join_id and join_name:
            st.session_state["ann_user"] = join_name
            st.session_state["ann_session_id"] = join_id.strip()
            st.rerun()

    # ── List existing sessions ──
    sessions_resp = api_get("/annotations/sessions")
    if sessions_resp and sessions_resp.get("sessions"):
        st.markdown("#### Available Sessions")
        for sess in sessions_resp["sessions"]:
            col_a, col_b, col_c = st.columns([4, 2, 1])
            with col_a:
                st.write(f"📄 **{sess['title']}**")
            with col_b:
                st.caption(f"{sess['annotation_count']} annotations · {len(sess['participants'])} users")
            with col_c:
                if st.button("Open", key=f"open_{sess['session_id']}"):
                    st.session_state["ann_session_id"] = sess["session_id"]
                    if not st.session_state.get("ann_user"):
                        st.session_state["ann_user"] = "Anonymous"
                    st.rerun()

    st.markdown("---")

    # ── Active session ──
    session_id = st.session_state.get("ann_session_id")
    user_name = st.session_state.get("ann_user", "Anonymous")
    if not session_id:
        st.info("Create or join a session above to start annotating.")
        return

    # fetch session data
    session_data = api_get(f"/annotations/sessions/{session_id}")
    if not session_data:
        st.error("Session not found. It may have expired.")
        if st.button("Clear & Start Over"):
            del st.session_state["ann_session_id"]
            st.rerun()
        return

    source_text = session_data["source_text"]
    annotations = session_data.get("annotations", [])
    participants = session_data.get("participants", [])

    # session header
    st.markdown(f"#### 📖 {session_data['title']}")
    col_info1, col_info2, col_info3 = st.columns(3)
    with col_info1:
        st.metric("Session ID", session_id)
    with col_info2:
        st.metric("Annotations", len(annotations))
    with col_info3:
        st.metric("Participants", len(participants))

    st.caption(f"Participants: {', '.join(participants)}")

    # Render the real-time interactive widget
    widget_html = build_realtime_widget(session_id, source_text, annotations, user_name)
    components.html(widget_html, height=700, scrolling=True)

    # leave session button
    if st.button("← Leave Session"):
        del st.session_state["ann_session_id"]
        st.rerun()
