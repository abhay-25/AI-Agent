import os
import requests
import streamlit as st

API_BASE = os.getenv("ORCHESTRATOR_API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="Multi-Agent AI Orchestrator",
    page_icon="🤖",
    layout="wide",
)

# ── Custom styles ────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Hide default streamlit header/footer chrome */
#MainMenu, footer, header { visibility: hidden; }

/* Sidebar */
section[data-testid="stSidebar"] > div:first-child { padding-top: 1rem; }

/* Agent cards in sidebar */
.agent-card {
    background: #1e2130;
    border: 1px solid #2e3347;
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 10px;
}
.agent-card h4 { margin: 0 0 4px; font-size: 14px; }
.agent-card p  { margin: 0 0 8px; font-size: 12px; color: #9099b8; }
.kw-row        { display: flex; flex-wrap: wrap; gap: 4px; }
.kw {
    font-size: 11px; padding: 2px 7px; border-radius: 6px;
    background: #252840; border: 1px solid #3a3f60; color: #8899cc;
}

/* Chat bubbles */
.bubble-user {
    background: #2563eb;
    color: #ffffff;
    border-radius: 16px 16px 4px 16px;
    padding: 12px 16px;
    margin: 6px 0 6px auto;
    max-width: 75%;
    font-size: 14px;
    line-height: 1.6;
    width: fit-content;
    box-shadow: 0 2px 8px rgba(37,99,235,0.3);
}
.bubble-ai {
    background: #1e293b;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 16px 16px 16px 4px;
    padding: 12px 16px;
    margin: 6px auto 6px 0;
    max-width: 80%;
    font-size: 14px;
    line-height: 1.6;
    width: fit-content;
    box-shadow: 0 2px 8px rgba(0,0,0,0.3);
}
.meta-row {
    font-size: 11px; color: #94a3b8; margin-top: 6px;
    display: flex; gap: 8px; align-items: center;
}
.tag {
    padding: 2px 8px; border-radius: 8px; font-size: 11px; font-weight: 600;
}
.tag-orch { background: #2e1065; color: #d8b4fe; }
.tag-calc { background: #431407; color: #fde68a; }
.tag-data { background: #0c2a4a; color: #93c5fd; }
.tag-none { background: #450a0a; color: #fca5a5; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ──────────────────────────────────────────────────────────────────
def call_api(endpoint: str, query: str) -> dict:
    url = f"{API_BASE}{endpoint}"
    r = requests.post(url, json={"query": query}, timeout=120)
    r.raise_for_status()
    return r.json()


def agent_tag(agent: str) -> str:
    cls = {
        "Data Agent":       "tag-data",
        "Calculator Agent": "tag-calc",
        "None":             "tag-none",
    }.get(agent, "tag-orch")
    return f'<span class="tag {cls}">{agent}</span>'


def render_chat(messages: list):
    for m in messages:
        if m["role"] == "user":
            st.markdown(
                f'<div class="bubble-user">🧑 {m["content"]}</div>',
                unsafe_allow_html=True,
            )
        else:
            meta_html = ""
            if "agent" in m:
                meta_html = (
                    f'<div class="meta-row">'
                    f'{agent_tag(m["agent"])}'
                    f'<span>{m["duration_ms"]} ms</span>'
                    f'</div>'
                )
            st.markdown(
                f'<div class="bubble-ai">🤖 {m["content"]}{meta_html}</div>',
                unsafe_allow_html=True,
            )
            # Show reasoning steps always expanded
            steps = m.get("steps", [])
            if steps:
                with st.expander(f"Agent reasoning chain  ({len(steps)} steps)", expanded=True):
                    for step in steps:
                        if "Tool call ->" in step:
                            st.markdown(f"**[TOOL CALL]** `{step}`")
                        elif "Tool result <-" in step:
                            st.markdown(f"**[RESULT]** `{step}`")
                        else:
                            st.markdown(f"• {step}")


def chat_input_and_send(key, endpoint, agent_label=None):
    with st.form(key=f"form_{key}", clear_on_submit=True):
        col1, col2 = st.columns([8, 1])
        with col1:
            query = st.text_input(
                "Your message",
                placeholder="Type your query and press Send…",
                label_visibility="collapsed",
                key=f"input_{key}",
            )
        with col2:
            submitted = st.form_submit_button("Send", use_container_width=True)

    if submitted and query.strip():
        st.session_state[f"history_{key}"].append(
            {"role": "user", "content": query.strip()}
        )
        with st.spinner("Thinking…"):
            try:
                data = call_api(endpoint, query.strip())
                st.session_state[f"history_{key}"].append({
                    "role":        "ai",
                    "content":     data["response"],
                    "agent":       agent_label or data.get("agent", "Unknown"),
                    "duration_ms": data.get("duration_ms", 0),
                    "steps":       data.get("steps", []),
                })
            except requests.RequestException as exc:
                st.session_state[f"history_{key}"].append({
                    "role":    "ai",
                    "content": f"⚠️ API error: {exc}",
                })
        st.rerun()


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤖 Agents")
    st.divider()

    agents_info = []
    try:
        resp = requests.get(f"{API_BASE}/api/agents", timeout=5)
        agents_info = resp.json().get("agents", [])
    except Exception:
        pass

    if agents_info:
        for a in agents_info:
            st.markdown(f"""
            <div class="agent-card">
                <h4>{a['name']}</h4>
                <p>{a['description']}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="agent-card">
            <h4>🔀 Orchestrator</h4>
            <p>Auto-routes to the right agent.</p>
            <div class="kw-row">
                <span class="kw">table</span><span class="kw">schema</span>
                <span class="kw">sum</span><span class="kw">avg</span>
            </div>
        </div>
        <div class="agent-card">
            <h4>🧮 Calculator Agent</h4>
            <p>Statistical calculations on numbers.</p>
            <div class="kw-row">
                <span class="kw">sum</span><span class="kw">avg</span>
                <span class="kw">mean</span><span class="kw">median</span><span class="kw">mode</span>
            </div>
        </div>
        <div class="agent-card">
            <h4>🗄️ Data Agent</h4>
            <p>Tables, schemas, and database queries.</p>
            <div class="kw-row">
                <span class="kw">table</span><span class="kw">schema</span>
                <span class="kw">data</span><span class="kw">database</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.divider()
    st.caption(f"API: `{API_BASE}`")
    if st.button("🔄 Check health"):
        try:
            h = requests.get(f"{API_BASE}/api/health", timeout=3)
            st.success(f"API online — {h.json()['status']}")
        except Exception:
            st.error("API unreachable")


# ── Initialise session state ──────────────────────────────────────────────────
for key in ("orchestrator", "calculator", "data"):
    if f"history_{key}" not in st.session_state:
        st.session_state[f"history_{key}"] = []


# ── Page title ────────────────────────────────────────────────────────────────
st.markdown("## 🤖 Multi-Agent AI Orchestrator")
st.caption("Use the tabs to talk to agents directly, or let the Orchestrator decide.")
st.divider()


# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_orch, tab_calc, tab_data = st.tabs(["🔀 Orchestrator", "🧮 Calculator", "🗄️ Data"])

# ── Orchestrator tab ──────────────────────────────────────────────────────────
with tab_orch:
    st.caption("Auto-routes your query — chains agents when both data + calculation are needed.")
    with st.container(height=460, border=False):
        history = st.session_state["history_orchestrator"]
        if history:
            render_chat(history)
        else:
            st.info("Ask anything — e.g. *Get all sales data and calculate the average amount*")
    chat_input_and_send("orchestrator", "/api/query")

# ── Calculator tab ────────────────────────────────────────────────────────────
with tab_calc:
    st.caption("Directly invokes the Calculator Agent for statistical computations.")
    with st.container(height=460, border=False):
        history = st.session_state["history_calculator"]
        if history:
            render_chat(history)
        else:
            st.info("Try: *Calculate the median of 4, 8, 15, 16, 23, 42*")
    chat_input_and_send("calculator", "/api/agents/calculator", "Calculator Agent")

# ── Data tab ──────────────────────────────────────────────────────────────────
with tab_data:
    st.caption("Directly invokes the Data Agent for table and schema queries.")
    with st.container(height=460, border=False):
        history = st.session_state["history_data"]
        if history:
            render_chat(history)
        else:
            st.info("Try: *What tables are available?* or *Show me the schema of employees*")
    chat_input_and_send("data", "/api/agents/data", "Data Agent")
