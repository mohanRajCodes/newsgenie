import os
import streamlit as st
from workflow import run_newsgenie_query
import news_service
import config

# Page configurations
st.set_page_config(
    page_title="NewsGenie - AI Information & News Assistant",
    page_icon="🌌",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Function to inject custom CSS
def local_css(file_path):
    if os.path.exists(file_path):
        with open(file_path) as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# Load CSS styles
local_css("styles.css")

# Initialize session state for chat history
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Header UI
st.markdown('<div class="main-title">NewsGenie 🌌</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Your AI-Powered Information Hub & Misinformation Guard</div>', unsafe_allow_html=True)

# ─── FAIL-FAST: Run key validation immediately on app load ───────────────────
key_report = config.validate_api_keys()
gemini_key = config.get_gemini_api_key()
news_key   = config.get_news_api_key()

if not key_report["valid"]:
    missing_str = ", ".join(f"`{k}`" for k in key_report["missing"])
    st.error(
        f"⛔ **Configuration Error — Required API keys are not set:** {missing_str}\n\n"
        "NewsGenie needs these keys to function. **Add them to your `.env` file** "
        "(in the `newsgenie/` folder) and restart the app:\n"
        "```\n"
        "GEMINI_API_KEY=your_google_ai_studio_key_here\n"
        "NEWS_API_KEY=your_newsapi_org_key_here\n"
        "```\n"
        "Get a free Gemini key → https://aistudio.google.com/app/apikey  "
        "| Get a free NewsAPI key → https://newsapi.org/",
        icon="🚫",
    )
elif key_report["warnings"]:
    for warn in key_report["warnings"]:
        st.warning(f"⚠️ {warn}", icon="⚠️")
# ─────────────────────────────────────────────────────────────────────────────

# Sidebar configurations
with st.sidebar:
    st.markdown("### ⚙️ Settings & Configuration")

    # Connection Status indicators — driven by key validation report
    st.markdown("#### 🔌 Connection Status")
    if key_report["gemini_present"]:
        st.markdown('<span style="color: #10b981; font-weight: 500;">🟢 Gemini AI Engine: Active</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span style="color: #ef4444; font-weight: 500;">🔴 Gemini AI Engine: Key Missing</span>', unsafe_allow_html=True)

    if key_report["news_present"]:
        st.markdown('<span style="color: #10b981; font-weight: 500;">🟢 NewsAPI Live Feed: Connected</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span style="color: #f59e0b; font-weight: 500;">🟡 NewsAPI Feed: Fallback (DuckDuckGo News)</span>', unsafe_allow_html=True)

    
    st.markdown("---")
    
    # Sidebar features summary
    st.markdown("### 🛡️ NewsGenie Safeguards")
    st.markdown(
        "• **NLP Router**: Auto-detects general conversational queries vs news-specific searches.\n"
        "• **API Fallbacks**: Ensures uninterrupted service during network outages or missing keys.\n"
        "• **Source Analyzer**: Evaluates news outlets and flags high-bias or unverified sources to combat misinformation.\n"
        "• **LangGraph Engine**: Orchestrates execution state machines for logical information routing."
    )
    
    st.markdown("---")
    # Quick clear button for chat
    if st.button("🧹 Clear Chat History"):
        st.session_state.chat_history = []
        st.rerun()

# Define main application tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "💬 Chat Assistant", 
    "📰 Curated News Feed", 
    "📊 Workflow Dashboard", 
    "📝 Project Report"
])

# TAB 1: Chat Assistant
with tab1:
    st.markdown("### 💬 Converse with NewsGenie")
    st.caption("Ask questions about general topics (e.g. baking, history, math) or request live news (e.g. 'latest in AI technology').")
    
    # Container to display chat messages
    chat_container = st.container()
    
    # Draw existing messages
    with chat_container:
        for msg in st.session_state.chat_history:
            role_class = "chat-bubble-user" if msg["role"] == "user" else "chat-bubble-assistant"
            align_div = "flex-end" if msg["role"] == "user" else "flex-start"
            
            # Show trace logs for assistant messages if present
            if msg["role"] == "assistant" and msg.get("trace"):
                # Render trace
                trace_html = '<div class="trace-container">'
                for i, node in enumerate(msg["trace"]):
                    trace_html += f'<span class="trace-node">{node}</span>'
                    if i < len(msg["trace"]) - 1:
                        trace_html += '<span class="trace-arrow"> ➔ </span>'
                trace_html += '</div>'
                st.markdown(trace_html, unsafe_allow_html=True)
                
            st.markdown(
                f'<div style="display: flex; justify-content: {align_div}; width: 100%; margin-bottom: 12px;">'
                f'<div class="chat-bubble {role_class}">{msg["content"]}</div>'
                f'</div>',
                unsafe_allow_html=True
            )
            
    # Input box at the bottom
    user_input = st.chat_input("Ask NewsGenie anything...")
    
    if user_input:
        # Display user input immediately
        st.markdown(
            '<div style="display: flex; justify-content: flex-end; width: 100%; margin-bottom: 12px;">'
            f'<div class="chat-bubble chat-bubble-user">{user_input}</div>'
            '</div>',
            unsafe_allow_html=True
        )
        
        # Display thinking status
        with st.spinner("NewsGenie is processing through LangGraph..."):
            # Execute workflow
            result_state = run_newsgenie_query(
                user_query=user_input,
                history=[{"role": m["role"], "content": m["content"]} for m in st.session_state.chat_history],
                gemini_key=gemini_key,
                news_key=news_key
            )
            
            # Extract output
            final_response = result_state.get("final_response", "Sorry, an error occurred during execution.")
            trace = result_state.get("trace", [])
            
            # Store in session state
            st.session_state.chat_history.append({"role": "user", "content": user_input})
            st.session_state.chat_history.append({
                "role": "assistant", 
                "content": final_response,
                "trace": trace
            })
            
        # Rerun to update chat bubble display
        st.rerun()

# TAB 2: Curated News Feed
with tab2:
    st.markdown("### 📰 Real-Time News Dashboard")
    st.caption("Select a category below to explore live top headlines. NewsGenie performs automatic credibility analysis on each article.")
    
    # Sub-tabs for news categories
    news_cat_tab1, news_cat_tab2, news_cat_tab3 = st.tabs([
        "💻 Technology", 
        "📈 Finance", 
        "⚽ Sports"
    ])
    
    def render_news_tab(category):
        with st.spinner(f"Retrieving {category} news..."):
            news_data = news_service.get_news_by_category(category, news_key)
            
            # Display stats header
            articles = news_data.get("articles", [])
            method = news_data.get("method", "Fallback")
            
            # Group stats
            verified = sum(1 for a in articles if a["credibility"]["status"] == "Verified")
            caution = sum(1 for a in articles if a["credibility"]["status"] == "Caution")
            unverified = sum(1 for a in articles if a["credibility"]["status"] == "Unverified")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.markdown(f'<div class="metric-box"><div class="metric-value">{len(articles)}</div><div class="metric-label">Total Articles</div></div>', unsafe_allow_html=True)
            with col2:
                st.markdown(f'<div class="metric-box"><div class="metric-value" style="color: #34d399;">{verified}</div><div class="metric-label">Verified Sources</div></div>', unsafe_allow_html=True)
            with col3:
                st.markdown(f'<div class="metric-box"><div class="metric-value" style="color: #fbbf24;">{caution}</div><div class="metric-label">Caution Items</div></div>', unsafe_allow_html=True)
            with col4:
                st.markdown(f'<div class="metric-box"><div class="metric-value" style="color: #f87171;">{unverified}</div><div class="metric-label">Unverified Sources</div></div>', unsafe_allow_html=True)
                
            st.markdown(f"<p style='text-align: right; color: #94a3b8; font-size: 0.85rem; margin-top: 10px;'>Fetch Source: <strong>{method}</strong></p>", unsafe_allow_html=True)
            st.markdown("---")
            
            # Display cards
            if not articles:
                st.info("No news articles available for this category.")
                return
                
            # Use two column layout for news cards
            col_left, col_right = st.columns(2)
            
            for idx, art in enumerate(articles):
                cred = art["credibility"]
                badge_class = "badge-verified" if cred["status"] == "Verified" else "badge-caution" if cred["status"] == "Caution" else "badge-unverified"
                
                card_html = f"""
                <div class="news-card">
                    <div class="news-card-title">{art['title']}</div>
                    <div class="news-card-meta">
                        <span><strong>Source:</strong> {art['source']}</span>
                        <span class="badge {badge_class}">{cred['status']}</span>
                        <span><strong>Score:</strong> {cred['score']}%</span>
                    </div>
                    <div class="news-card-body">{art['description']}</div>
                    <div style="margin-bottom: 12px; font-size: 0.85rem; color: #94a3b8;">
                        🛡️ <strong>Misinformation Guard:</strong> {cred['details']}
                    </div>
                    <a class="news-card-action" href="{art['url']}" target="_blank">Read Original Article ➔</a>
                </div>
                """
                
                # Alternate columns
                if idx % 2 == 0:
                    with col_left:
                        st.markdown(card_html, unsafe_allow_html=True)
                else:
                    with col_right:
                        st.markdown(card_html, unsafe_allow_html=True)

    with news_cat_tab1:
        render_news_tab("technology")
        
    with news_cat_tab2:
        render_news_tab("finance")
        
    with news_cat_tab3:
        render_news_tab("sports")

# TAB 3: Workflow Dashboard
with tab3:
    st.markdown("### 📊 LangGraph System Architecture")
    st.caption("How NewsGenie processes user queries using a state-machine based routing flow.")
    
    # Visual execution path representation using Streamlit columns and clean blocks
    st.markdown("#### 🔄 Flowchart of Query Execution")
    
    col_pad_1, col_flow, col_pad_2 = st.columns([1, 2, 1])
    with col_flow:
        st.markdown(
            '<div style="background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%); color: white; padding: 12px; border-radius: 10px; font-weight: bold; text-align: center; box-shadow: 0 4px 15px rgba(99,102,241,0.3);">'
            '📥 START: User Query'
            '</div>',
            unsafe_allow_html=True
        )
        st.markdown("<p style='text-align: center; font-size: 1.2rem; margin: 4px 0;'>⬇️</p>", unsafe_allow_html=True)
        
        st.markdown(
            '<div style="background: #1e1b4b; border: 2px solid #6366f1; color: #e0e7ff; padding: 12px; border-radius: 10px; text-align: center;">'
            '<strong style="color: #818cf8;">Node 1: Router Node (NLP Classifier)</strong><br/>'
            '<span style="font-size: 0.85rem; color: #94a3b8;">Classifies query intent as News vs. General using Gemini or Local Regex rules.</span>'
            '</div>',
            unsafe_allow_html=True
        )
    
    col_left, col_spacer, col_right = st.columns([2, 0.2, 2])
    with col_left:
        st.markdown("<p style='text-align: right; font-size: 1.2rem; margin: 4px 0;'>↙️ <em>News Query</em></p>", unsafe_allow_html=True)
        st.markdown(
            '<div style="background: #0f172a; border: 1px solid rgba(255,255,255,0.08); padding: 12px; border-radius: 10px; text-align: center; min-height: 100px;">'
            '<strong style="color: #60a5fa;">Node 2a: News Fetcher</strong><br/>'
            '<span style="font-size: 0.85rem; color: #94a3b8;">Fetches live top articles. Falls back to search / mock feeds if API key is missing.</span>'
            '</div>',
            unsafe_allow_html=True
        )
        st.markdown("<p style='text-align: center; font-size: 1.2rem; margin: 4px 0;'>⬇️</p>", unsafe_allow_html=True)
        st.markdown(
            '<div style="background: #1e1b4b; border: 2px solid #a78bfa; color: #f5f3ff; padding: 12px; border-radius: 10px; text-align: center; min-height: 100px;">'
            '<strong style="color: #c084fc;">Node 3: Misinformation Synthesizer</strong><br/>'
            '<span style="font-size: 0.85rem; color: #94a3b8;">Filters fake claims, verifies domain trust scores, and writes syntheses.</span>'
            '</div>',
            unsafe_allow_html=True
        )
        
    with col_right:
        st.markdown("<p style='text-align: left; font-size: 1.2rem; margin: 4px 0;'><em>General Query</em> ↘️</p>", unsafe_allow_html=True)
        st.markdown(
            '<div style="background: #0f172a; border: 1px solid rgba(255,255,255,0.08); padding: 12px; border-radius: 10px; text-align: center; min-height: 236px; display: flex; flex-direction: column; justify-content: center;">'
            '<div>'
            '<strong style="color: #a78bfa;">Node 2b: General Assistant</strong><br/>'
            '<span style="font-size: 0.85rem; color: #94a3b8;">Answers conversational queries using Gemini or Dynamic Web Search Fallbacks.</span>'
            '</div>'
            '</div>',
            unsafe_allow_html=True
        )
        
    st.markdown("<br/>", unsafe_allow_html=True)
    col_pad_3, col_end, col_pad_4 = st.columns([1, 2, 1])
    with col_end:
        st.markdown(
            '<div style="background: linear-gradient(135deg, #34d399 0%, #10b981 100%); color: white; padding: 12px; border-radius: 10px; font-weight: bold; text-align: center; box-shadow: 0 4px 15px rgba(16,185,129,0.3);">'
            '📤 END: Final Response Rendered'
            '</div>',
            unsafe_allow_html=True
        )
    
    st.markdown("### 🛡️ Fallback Mechanisms & Resiliency design")
    st.markdown(
        "To ensure continuous operations, the workflow incorporates the following strategies:\n\n"
        "1. **Missing API Keys**: The router detects if the Gemini key is blank and switches to heuristic-based rule parsing. News feeds fall back to DuckDuckGo search or curated feeds.\n"
        "2. **API Call Failures**: If NewsAPI rejects calls due to key validation limits, the app catches the exception, switches to DuckDuckGo scrapers, and falls back to curated offline data. No crash occurs.\n"
        "3. **State Integrity**: Every node processes data through a structured `AgentState` type dictionary in LangGraph, ensuring transaction safety and easy auditing of executed steps."
    )

# TAB 4: Project Report
with tab4:
    st.markdown("### 📝 Course End Project Report")
    st.caption("Review or download the project report required for submission in the course LMS.")
    
    # Read REPORT.md if it exists
    report_file_path = "REPORT.md"
    if os.path.exists(report_file_path):
        with open(report_file_path, "r") as f:
            report_text = f.read()
            
        # Download button
        st.download_button(
            label="📥 Download REPORT.md",
            data=report_text,
            file_name="NewsGenie_Project_Report.md",
            mime="text/markdown",
            help="Download the Markdown report containing all project answers, design blueprints, and sample outputs."
        )
        
        st.markdown("---")
        # Render the markdown inside Streamlit
        st.markdown(report_text)
    else:
        st.warning("Project Report (REPORT.md) has not been compiled yet. It will appear here once generated.")
