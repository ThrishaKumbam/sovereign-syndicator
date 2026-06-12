"""
The Sovereign Syndicator — Streamlit Dashboard
Polished UI with login, real-time pipeline status, HITL approval gate, and metrics.
"""

import time
import yaml
import streamlit as st
import streamlit_authenticator as stauth
from src.config import validate_required_keys

# ── Page config (must be FIRST streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="The Sovereign Syndicator",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS — dark premium theme ──────────────────────────────────────────
st.markdown("""
<style>
  /* Import Google Font */
  @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');

  html, body, [class*="css"] { font-family: 'Outfit', sans-serif; }

  /* Removed aggressive background overrides so config.toml is respected */

  /* Sidebar styling */
  section[data-testid="stSidebar"] { border-right: 1px solid rgba(255,255,255,0.05) !important; }

  /* Header banner with glassmorphism */
  .main-header {
    background: rgba(30, 41, 59, 0.3);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 20px;
    padding: 2.5rem;
    margin-bottom: 2rem;
    text-align: center;
    box-shadow: 0 10px 30px 0 rgba(0, 0, 0, 0.2);
  }
  .main-header h1 {
    font-size: 2.8rem;
    font-weight: 700;
    background: linear-gradient(135deg, #a855f7 0%, #ec4899 50%, #f43f5e 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
    letter-spacing: -0.5px;
  }
  .main-header p { color: #cbd5e1; font-size: 1.1rem; margin: 0.8rem 0 0; font-weight: 300; }

  /* Platform cards */
  .platform-card {
    background: rgba(30, 41, 59, 0.4);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px;
    padding: 1.4rem;
    height: 100%;
    transition: all 0.2s ease-in-out;
  }
  .platform-card:hover { 
    border-color: #a855f7; 
    box-shadow: 0 4px 20px rgba(168, 85, 247, 0.15);
    transform: translateY(-2px);
  }
  .platform-card h4 { margin: 0 0 0.6rem; font-size: 0.9rem; font-weight: 600; }
  .platform-card .char-badge {
    font-size: 0.75rem; color: #94a3b8;
    background: rgba(15, 23, 42, 0.6); padding: 4px 10px;
    border-radius: 20px; display: inline-block; margin-bottom: 0.5rem;
  }

  /* Pipeline status steps */
  .pipeline-step {
    display: inline-flex; align-items: center; gap: 6px;
    background: rgba(30, 41, 59, 0.5); border: 1px solid rgba(255,255,255,0.1);
    border-radius: 20px; padding: 6px 16px;
    font-size: 0.85rem; margin: 0 4px;
    font-weight: 500;
  }
  .pipeline-step.done   { border-color: #10b981; color: #10b981; }
  .pipeline-step.active { border-color: #f59e0b; color: #f59e0b; }
  .pipeline-step.wait   { color: #64748b; }

  /* Platform badges */
  .badge-linkedin { background: #0077b5; color: white; padding: 4px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 500; }
  .badge-twitter  { background: #1da1f2; color: white; padding: 4px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 500; }
  .badge-discord   { background: #5865F2; color: white; padding: 4px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 500; }

  /* Metric cards */
  .metric-card {
    background: rgba(24, 33, 54, 0.6); 
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px; padding: 1.5rem 1rem; text-align: center;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  }
  .metric-card:hover { 
    border-color: rgba(255,255,255,0.15); 
    background: rgba(30, 41, 59, 0.8);
    transform: translateY(-3px);
    box-shadow: 0 10px 25px rgba(0,0,0,0.15);
  }
  .metric-card .value { 
    font-size: 2.2rem; font-weight: 700; 
    background: linear-gradient(135deg, #a855f7, #3b82f6); 
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; 
  }
  .metric-card .label { 
    font-size: 0.8rem; color: #94a3b8; margin-top: 6px; 
    font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; 
  }

  /* Approve / Reject buttons */
  div[data-testid="stButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #8b5cf6 0%, #3b82f6 100%) !important;
    border: none !important; border-radius: 12px !important;
    font-weight: 600 !important; padding: 0.8rem 2rem !important;
    color: white !important;
    box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3) !important;
    transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
  }
  div[data-testid="stButton"] button[kind="primary"]:hover {
    box-shadow: 0 6px 20px rgba(59, 130, 246, 0.5) !important;
    transform: translateY(-1px) !important;
  }
  
  /* Primary Outline for Reject (override specific class if used) */
  div[data-testid="stButton"] button[kind="secondary"] {
    border-radius: 12px !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
    font-weight: 500 !important;
    transition: all 0.2s !important;
  }
  div[data-testid="stButton"] button[kind="secondary"]:hover {
    border-color: rgba(255,255,255,0.3) !important;
    background: rgba(255,255,255,0.05) !important;
  }

  /* Audit issue tags */
  .issue-tag {
    background: rgba(239, 68, 68, 0.15); color: #fca5a5;
    border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 8px;
    padding: 6px 12px; font-size: 0.8rem; margin: 3px 2px; display: inline-block;
  }
  .pass-tag {
    background: rgba(34, 197, 94, 0.15); color: #86efac;
    border: 1px solid rgba(34, 197, 94, 0.3); border-radius: 8px;
    padding: 6px 12px; font-size: 0.8rem; display: inline-block;
  }

  /* Divider */
  hr { border-color: rgba(255,255,255,0.08); margin: 2rem 0; }

  /* Hide streamlit default header/footer */
  #MainMenu, footer, header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

try:
    validate_required_keys()
except Exception as e:
    st.error(str(e))
    st.stop()


# ── Auth setup ────────────────────────────────────────────────────────────────
with open("auth_config.yaml") as f:
    auth_cfg = yaml.safe_load(f)

authenticator = stauth.Authenticate(
    auth_cfg["credentials"],
    auth_cfg["cookie"]["name"],
    auth_cfg["cookie"]["key"],
    auth_cfg["cookie"]["expiry_days"],
)


# ── Login ─────────────────────────────────────────────────────────────────────
try:
    authenticator.login()
except Exception as e:
    st.error(e)

if st.session_state.get("authentication_status") is False:
    st.error("Incorrect username or password.")
    st.stop()

if st.session_state.get("authentication_status") is None:
    st.markdown("""
    <div class="main-header">
      <h1>🏛️ The Sovereign Syndicator</h1>
      <p>Autonomous Multi-Agent Thought Leadership System</p>
    </div>
    """, unsafe_allow_html=True)
    st.info("Please log in to continue.")
    st.stop()

name = st.session_state.get("name")


# ── Main app (only reached after successful login) ─────────────────────────────

# Sidebar
with st.sidebar:
    st.markdown("### 🏛️ Sovereign Syndicator")
    st.markdown("---")
    st.markdown(f"**👤 Logged in as:** {name}")
    authenticator.logout("Logout", "sidebar")
    st.markdown("---")
    selected_persona = st.selectbox(
        "🎭 Persona", 
        ["CS Graduate Student", "Industry Expert", "Software Engineer", "Tech Researcher"],
        index=0
    )
    st.markdown("---")
    st.markdown("**⚙️ Settings**")
    selected_model = st.selectbox(
        "Model", 
        ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
        index=0
    )
    selected_retries = st.slider("Max Validation Retries", min_value=0, max_value=5, value=2)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
  <h1>🏛️ The Sovereign Syndicator</h1>
  <p>Autonomous AI-powered thought leadership content — Researched, Drafted, Reviewed, Published</p>
</div>
""", unsafe_allow_html=True)

# ── Input section ─────────────────────────────────────────────────────────────
with st.container():
    col_topic, col_gap = st.columns([3, 1])
    with col_topic:
        topic = st.text_input(
            "Research Topic",
            placeholder="e.g. Large Language Models in software engineering",
            help="Enter the topic you want to generate thought leadership content about.",
        )

    col_li, col_tw, col_rd, col_btn = st.columns([1, 1, 1, 1])
    with col_li:
        use_linkedin = st.checkbox("LinkedIn", value=True)
    with col_tw:
        use_twitter = st.checkbox("X (Twitter)", value=True)
    with col_rd:
        use_discord = st.checkbox("Discord", value=True)
    with col_btn:
        st.write("")
        generate_btn = st.button("🚀 Generate", type="primary", use_container_width=True)

# ── Session state init ────────────────────────────────────────────────────────
if "pipeline_state" not in st.session_state:
    st.session_state.pipeline_state = None
if "published" not in st.session_state:
    st.session_state.published = False
if "publish_results" not in st.session_state:
    st.session_state.publish_results = {}
if "edited_drafts" not in st.session_state:
    st.session_state.edited_drafts = {}
if "pipeline_stage" not in st.session_state:
    st.session_state.pipeline_stage = "idle"   # idle | running | review | done

# ── Run pipeline on button click ──────────────────────────────────────────────
if generate_btn:
    if not topic.strip():
        st.warning("Please enter a topic first.")
    elif not any([use_linkedin, use_twitter, use_discord]):
        st.warning("Please select at least one platform.")
    else:
        st.session_state.published = False
        st.session_state.publish_results = {}
        st.session_state.edited_drafts = {}
        st.session_state.pipeline_stage = "running"

        platforms = []
        if use_linkedin: platforms.append("linkedin")
        if use_twitter:  platforms.append("twitter")
        if use_discord:  platforms.append("discord")

        # Pipeline status display
        status_container = st.container()
        with status_container:
            st.markdown("### ⚡ Pipeline Running")
            prog = st.progress(0)
            stage_text = st.empty()

        # Import here to avoid circular imports at module level
        from src.pipeline import run_phase1

        stage_text.markdown("🔍 **Researcher** — searching the web...")
        prog.progress(20)
        start_time = time.time()

        with st.spinner("Running multi-agent pipeline..."):
            final_state = run_phase1(topic.strip(), platforms, selected_persona, selected_model, selected_retries)

        elapsed = time.time() - start_time
        prog.progress(100)
        stage_text.markdown("✅ **Pipeline complete** — ready for review")

        st.session_state.pipeline_state = final_state
        st.session_state.pipeline_stage = "review"
        st.session_state.elapsed = elapsed

        # Pre-populate editable drafts
        for platform, draft in final_state.get("drafts", {}).items():
            if platform == "twitter":
                txt = "\n".join(final_state["drafts"][platform].metadata.get("thread_tweets", []))
            elif platform == "discord":
                title = draft.metadata.get("title", "")
                txt = f"[Title]: {title}\n\n{draft.content}" if title else draft.content
            else:
                txt = draft.content
            st.session_state.edited_drafts[platform] = txt

        st.rerun()

# ── Pipeline status bar ───────────────────────────────────────────────────────
if st.session_state.pipeline_stage in ("review", "done"):
    state = st.session_state.pipeline_state
    rc    = state.get("retry_count", 0)
    audits = state.get("audit_results", {})
    elapsed = st.session_state.get("elapsed", 0)
    all_passed = all(a.passed for a in audits.values()) if audits else False

    st.markdown("### 📊 Pipeline Summary")
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(f"""
        <div class="metric-card">
          <div class="value">{len(state.get('raw_research', []))}</div>
          <div class="label">Articles Found</div>
        </div>""", unsafe_allow_html=True)
    with m2:
        st.markdown(f"""
        <div class="metric-card">
          <div class="value">{len(state.get('drafts', {}))}</div>
          <div class="label">Drafts Created</div>
        </div>""", unsafe_allow_html=True)
    with m3:
        st.markdown(f"""
        <div class="metric-card">
          <div class="value">{rc}</div>
          <div class="label">Revision Cycles</div>
        </div>""", unsafe_allow_html=True)
    with m4:
        st.markdown(f"""
        <div class="metric-card">
          <div class="value">{elapsed:.1f}s</div>
          <div class="label">Total Latency</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")

    # ── Research results ──────────────────────────────────────────────────────
    with st.expander("🔍 Research Sources", expanded=False):
        for r in state.get("raw_research", []):
            st.markdown(f"**{r.title}**  \n[{r.url}]({r.url})  \n{r.summary[:200]}...")
            st.markdown("---")

    # ── Draft review cards ────────────────────────────────────────────────────
    st.markdown("### ✍️ Review & Edit Drafts")
    st.caption("Edit any draft before approving. All changes are respected at publish time.")

    drafts = state.get("drafts", {})
    platform_order = [p for p in ["linkedin", "twitter", "discord"] if p in drafts]

    if platform_order:
        cols = st.columns(len(platform_order))
        for col, platform in zip(cols, platform_order):
            draft = drafts[platform]
            audit = audits.get(platform)
            audit_badge = (
                '<span class="pass-tag">✓ Passed</span>'
                if (audit and audit.passed)
                else '<span class="issue-tag">⚠ Review issues</span>'
            )
            badges = {
                "linkedin": "badge-linkedin",
                "twitter":  "badge-twitter",
                "discord":   "badge-discord",
            }
            platform_labels = {
                "linkedin": "💼 LinkedIn",
                "twitter":  "🐦 X (Twitter)",
                "discord":   "💬 Discord",
            }
            with col:
                st.markdown(f"""
                <div style="margin-bottom:0.5rem;">
                  <span class="{badges[platform]}">{platform_labels[platform]}</span>
                  &nbsp;{audit_badge}
                </div>
                """, unsafe_allow_html=True)

                # Show audit issues if any
                if audit and not audit.passed and audit.issues:
                    with st.expander("⚠️ Reviewer Issues", expanded=False):
                        for issue in audit.issues:
                            st.caption(f"• {issue}")

                # Editable text area
                current_text = st.session_state.edited_drafts.get(platform, "")
                char_hint = {
                    "linkedin": "Max 1300 chars",
                    "twitter":  "Each tweet max 280 chars",
                    "discord":   "Max 2000 chars per message",
                }.get(platform, "")

                new_text = st.text_area(
                    label=f"Edit {platform} draft",
                    value=current_text,
                    height=280,
                    key=f"draft_{platform}",
                    help=char_hint,
                    label_visibility="collapsed",
                )
                st.session_state.edited_drafts[platform] = new_text

                # Char count indicator
                if platform == "linkedin":
                    cnt = len(new_text)
                    color = "#22c55e" if cnt <= 1300 else "#ef4444"
                    st.markdown(f'<small style="color:{color}">{cnt} / 1300 chars</small>', unsafe_allow_html=True)
                elif platform == "twitter":
                    tweets = [t for t in new_text.split("\n") if t.strip()]
                    over = [t for t in tweets if len(t) > 280]
                    if over:
                        st.markdown(f'<small style="color:#ef4444">{len(over)} tweet(s) over 280 chars</small>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<small style="color:#22c55e">{len(tweets)} tweets — all within limit</small>', unsafe_allow_html=True)

    # ── HITL Approval gate ────────────────────────────────────────────────────
    st.markdown("---")
    if not st.session_state.published:
        st.markdown("### 🔒 Human Approval Gate")
        st.caption("Review the drafts above. Approve to publish, or reject to start over.")
        col_approve, col_reject, col_spacer = st.columns([2, 2, 6])

        with col_approve:
            if st.button("✅ Approve & Publish", type="primary", use_container_width=True):
                from src.pipeline import run_publishers
                from src.state import PlatformDraft

                # Apply any user edits back into the draft objects
                edited_state = dict(st.session_state.pipeline_state)
                for platform, edited_text in st.session_state.edited_drafts.items():
                    if platform in edited_state["drafts"]:
                        old_draft = edited_state["drafts"][platform]
                        if platform == "twitter":
                            tweets = [t for t in edited_text.split("\n") if t.strip()]
                            updated_meta = {**old_draft.metadata, "thread_tweets": tweets}
                            edited_state["drafts"][platform] = PlatformDraft(
                                platform=platform,
                                content=edited_text,
                                metadata=updated_meta,
                            )
                        elif platform == "discord":
                            # Extract updated title from [Title]: prefix if present
                            lines = edited_text.split("\n")
                            title = old_draft.metadata.get("title", "")
                            if lines and lines[0].startswith("[Title]:"):
                                title = lines[0][8:].strip()
                                body = "\n".join(lines[2:]).strip() if len(lines) > 2 else ""
                            else:
                                body = edited_text
                            updated_meta = {**old_draft.metadata, "title": title}
                            edited_state["drafts"][platform] = PlatformDraft(
                                platform=platform,
                                content=body,
                                metadata=updated_meta,
                            )
                        else:
                            edited_state["drafts"][platform] = PlatformDraft(
                                platform=platform,
                                content=edited_text,
                                metadata=old_draft.metadata,
                            )

                with st.spinner("Publishing to platforms..."):
                    pub_results = run_publishers(edited_state)

                st.session_state.publish_results = pub_results
                st.session_state.published = True
                st.session_state.pipeline_stage = "done"
                st.rerun()

        with col_reject:
            if st.button("❌ Reject & Reset", use_container_width=True):
                st.session_state.pipeline_state = None
                st.session_state.pipeline_stage = "idle"
                st.session_state.edited_drafts = {}
                st.rerun()

    # ── Publish results ───────────────────────────────────────────────────────
    if st.session_state.published and st.session_state.publish_results:
        st.markdown("### 🎉 Published!")
        pub_results = st.session_state.publish_results
        pcols = st.columns(len(pub_results))
        icons = {"linkedin": "💼", "twitter": "🐦", "discord": "💬"}
        for col, (platform, result) in zip(pcols, pub_results.items()):
            with col:
                tag = "MOCK" if result.mock else "LIVE"
                status_icon = "✅" if result.success else "❌"
                st.markdown(f"""
                <div class="metric-card">
                  <div class="value">{status_icon}</div>
                  <div class="label">{icons.get(platform, '')} {platform.title()} [{tag}]</div>
                </div>""", unsafe_allow_html=True)
                if result.post_url:
                    st.markdown(f"[View post]({result.post_url})")

        if st.button("🔄 Start New Run"):
            st.session_state.pipeline_state = None
            st.session_state.published = False
            st.session_state.publish_results = {}
            st.session_state.edited_drafts = {}
            st.session_state.pipeline_stage = "idle"
            st.rerun()

# ── Idle state ────────────────────────────────────────────────────────────────
elif st.session_state.pipeline_stage == "idle":
    st.markdown("---")
    st.markdown("""
    <div style="text-align:center; padding: 3rem; color: #4b5563;">
      <div style="font-size: 3rem; margin-bottom: 1rem;">⚡</div>
      <div style="font-size: 1.1rem; font-weight: 500; color: #6b7280;">
        Enter a topic above and click Generate to start the pipeline
      </div>
      <div style="font-size: 0.85rem; color: #4b5563; margin-top: 0.5rem;">
        Researcher → Draft Creator → Reviewer → Your Approval → Publish
      </div>
    </div>
    """, unsafe_allow_html=True)
