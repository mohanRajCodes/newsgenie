import json
import re
from typing import TypedDict, List, Dict, Any, Union
from langgraph.graph import StateGraph, END
import google.generativeai as genai
import news_service
import config

# Define the state schema for our LangGraph workflow
class AgentState(TypedDict):
    messages: List[Dict[str, str]]             # Conversation history: [{"role": "user"/"assistant", "content": "text"}]
    query_type: str                            # Classified query type: "news" or "general"
    news_category: str                         # Classified news category: "technology", "finance", "sports", or None
    query_topic: str                           # Core topic of search extracted (e.g. "cricket")
    retrieved_info: List[Dict[str, Any]]      # News articles or web search results
    credibility_analysis: Dict[str, Any]       # Reliability checks on retrieved info
    final_response: str                        # Final response to be returned to the user
    gemini_key: str                            # User's Gemini API key
    news_key: str                              # User's NewsAPI key (optional)
    trace: List[str]                           # Execution trace of LangGraph nodes (e.g. ["router", "news_fetcher", "synthesizer"])
    error: str                                 # Any error details

def call_gemini_api(prompt: str, api_key: str, system_instruction: str = None) -> str:
    """
    Helper to invoke the Gemini API using the official client.
    Handles fallbacks gracefully if the API fails or if key is invalid.
    """
    if not api_key:
        raise ValueError("Gemini API key is missing. Please configure it in the sidebar.")
    
    try:
        genai.configure(api_key=api_key)
        # We use gemini-1.5-flash as it is fast, cheap, and supports text/system instructions.
        config_params = {}
        if system_instruction:
            model = genai.GenerativeModel(
                model_name='gemini-1.5-flash',
                system_instruction=system_instruction
            )
        else:
            model = genai.GenerativeModel('gemini-1.5-flash')
            
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        # Re-raise to let nodes handle it or fall back
        raise RuntimeError(f"Gemini API Error: {str(e)}")

# Node 1: Router / Classifier
def router_node(state: AgentState) -> AgentState:
    """
    Classifies the user's latest query as either a 'news' request or a 'general' conversational query.
    Also extracts the category (technology, finance, sports) and specific topic if it's a news query.
    """
    # Initialize trace if not present
    if "trace" not in state or not state["trace"]:
        state["trace"] = []
    state["trace"].append("Router Node")
    
    # Get last user message
    messages = state.get("messages", [])
    if not messages:
        state["query_type"] = "general"
        state["news_category"] = None
        state["query_topic"] = None
        return state
        
    last_query = messages[-1]["content"]
    
    def clean_query_topic(query):
        q = query.lower()
        # Remove common query starters and fillers
        stop_patterns = [
            r"\bwhat is the\b", r"\bwhat's the\b", r"\bshow me the\b", r"\btell me about\b", 
            r"\bheadlines\b", r"\bnews\b", r"\blatest\b", r"\brecent\b", r"\bupdate\b", 
            r"\btoday\b", r"\baround the world\b", r"\bin the world\b", r"\bcurrent\b",
            r"\bwhats happening with\b", r"\bwhats the latest\b", r"\bgive me news about\b"
        ]
        for pattern in stop_patterns:
            q = re.sub(pattern, "", q)
        # Strip remaining punctuation and whitespace
        q = re.sub(r'[^\w\s]', '', q)
        return q.strip()

    # Heuristic Classifier (Fallback in case API is missing or fails)
    # This ensures the app is highly resilient.
    def run_heuristic_classifier(query):
        q = query.lower()
        # Look for news indicators
        news_keywords = ["news", "headline", "latest", "recent", "update", "today", "current events", "what happened", "headlines"]
        is_news_intent = any(k in q for k in news_keywords)
        
        # Categorize
        tech_words = ["tech", "technology", "ai", "quantum", "software", "silicon", "gpu", "nvidia", "apple", "google", "meta", "vision pro", "robot", "cyber", "programming", "coding"]
        finance_words = ["finance", "economy", "fed", "rate", "stock", "market", "inflation", "earnings", "crypto", "bitcoin", "recession", "nasdaq", "dow", "investing", "shares", "portfolio"]
        sports_words = ["sport", "game", "match", "cup", "olympic", "athletics", "football", "soccer", "f1", "formula 1", "nba", "fifa", "championship", "cricket", "ipl", "tennis", "wimbledon", "baseball", "basketball", "athlete", "player", "scores", "team"]
        
        category = None
        if any(w in q for w in tech_words):
            category = "technology"
        elif any(w in q for w in finance_words):
            category = "finance"
        elif any(w in q for w in sports_words):
            category = "sports"
            
        topic = clean_query_topic(query)
        
        # If there are news keywords or a specific news category was matched, classify as news
        if is_news_intent or category:
            return "news", category or "technology", topic or None
        return "general", None, None

    gemini_key = state.get("gemini_key")
    if not gemini_key:
        # Fall back to heuristic classification immediately if no key
        q_type, q_cat, q_topic = run_heuristic_classifier(last_query)
        state["query_type"] = q_type
        state["news_category"] = q_cat
        state["query_topic"] = q_topic
        return state
        
    # Use Gemini for smart classification
    system_prompt = (
        "You are an expert query router. Your job is to classify the user's input query into "
        "either a 'news' query (requesting current updates, headlines, or real-time events) "
        "or a 'general' query (questions, chat, recipes, explanations of static concepts, coding support). "
        "If it is a 'news' query, identify which category matches best: 'technology', 'finance', or 'sports'. "
        "Also extract the core specific subject of search (e.g. if query is 'latest cricket news', topic is 'cricket'). "
        "Output ONLY a raw JSON block in this exact format: {\"type\": \"news\"|\"general\", \"category\": \"technology\"|\"finance\"|\"sports\"|null, \"topic\": \"extracted topic string or null\"}. "
        "Do not include markdown tags like ```json, just output the raw JSON string."
    )
    
    try:
        response_text = call_gemini_api(
            prompt=f"Classify this query: '{last_query}'",
            api_key=gemini_key,
            system_instruction=system_prompt
        )
        
        # Parse JSON from response
        # Clean response in case LLM added markdown formatting
        clean_text = response_text.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(clean_text)
        state["query_type"] = parsed.get("type", "general")
        state["news_category"] = parsed.get("category")
        state["query_topic"] = parsed.get("topic")
    except Exception as e:
        print(f"Router LLM Error: {e}. Falling back to heuristics.")
        q_type, q_cat, q_topic = run_heuristic_classifier(last_query)
        state["query_type"] = q_type
        state["news_category"] = q_cat
        state["query_topic"] = q_topic
        
    return state
        
    return state

# Node 2: News Fetcher Node
def news_fetcher_node(state: AgentState) -> AgentState:
    """
    Fetches articles relevant to the classified news category.
    Runs if query_type is 'news'.
    """
    state["trace"].append("News Fetcher Node")
    
    category = state.get("news_category") or "technology"
    news_key = state.get("news_key")
    
    try:
        news_result = news_service.get_news_by_category(category, news_key, query=state.get("query_topic"))
        state["retrieved_info"] = news_result.get("articles", [])
        
        # Build credibility statistics
        verified_count = sum(1 for a in state["retrieved_info"] if a["credibility"]["status"] == "Verified")
        caution_count = sum(1 for a in state["retrieved_info"] if a["credibility"]["status"] == "Caution")
        unverified_count = sum(1 for a in state["retrieved_info"] if a["credibility"]["status"] == "Unverified")
        
        state["credibility_analysis"] = {
            "method": news_result.get("method", "Fallback"),
            "verified": verified_count,
            "caution": caution_count,
            "unverified": unverified_count,
            "total": len(state["retrieved_info"])
        }
    except Exception as e:
        state["error"] = f"News Fetcher Node Error: {str(e)}"
        state["retrieved_info"] = []
        state["credibility_analysis"] = {"verified": 0, "caution": 0, "unverified": 0, "total": 0, "method": "Error"}
        
    return state

# Node 3: General Assistant Node
def general_assistant_node(state: AgentState) -> AgentState:
    """
    Handles general informational and conversational queries.
    Uses Gemini API with conversation history context.
    """
    state["trace"].append("General Assistant Node")
    
    messages = state.get("messages", [])
    gemini_key = state.get("gemini_key")
    
    last_query = messages[-1]["content"] if messages else ""
    
    # Offline fallback response if Gemini key is missing
    if not gemini_key:
        # Perform a web search to provide a helpful response instead of just a static key warning
        search_res = news_service.search_web(last_query)
        if search_res.get("success") and search_res.get("results"):
            results_text = ""
            for i, res in enumerate(search_res["results"][:3], 1):
                results_text += f"{i}. **[{res['title']}]({res['url']})**\n   {res['snippet']}\n\n"
            state["final_response"] = (
                f"ℹ️ **Demo Mode (No API Key)**: I performed a quick web search to find answers for your query *\"{last_query}\"*:\n\n"
                f"{results_text}"
                f"> 💡 *Tip: Define `GEMINI_API_KEY` in your environment variables to enable advanced AI-driven conversational logic.*"
            )
        else:
            state["final_response"] = (
                f"⚠️ **Gemini API Key Missing**: Operating in Demo Mode.\n\n"
                f"You asked: *\"{last_query}\"*\n\n"
                "Define `GEMINI_API_KEY` in your system environment variables or a `.env` file to unlock conversational AI answers."
            )
        return state
        
    # Construct history prompt
    history_str = ""
    # Include up to last 6 messages of context
    for msg in messages[:-1]:
        role_label = "User" if msg["role"] == "user" else "Assistant"
        history_str += f"{role_label}: {msg['content']}\n"
        
    prompt = (
        f"You are NewsGenie, an intelligent, helpful AI assistant. Answer the user's query thoughtfully. "
        f"Here is the past conversation history:\n{history_str}\n"
        f"Current User Query: {last_query}\n\n"
        f"Answer:"
    )
    
    try:
        response = call_gemini_api(prompt, gemini_key)
        state["final_response"] = response
    except Exception as e:
        state["final_response"] = (
            f"❌ **Error communicating with Gemini API**:\n`{str(e)}`\n\n"
            "This could be due to an invalid API key, internet issues, or quota exhaustion. "
            "Please check your settings in the sidebar."
        )
        
    return state

# Node 4: Misinformation Synthesizer Node
def misinformation_synthesizer_node(state: AgentState) -> AgentState:
    """
    Analyzes and compiles fetched news articles.
    Highlights verified sources, flags misinformation indicators, and synthesizes a structured output.
    """
    state["trace"].append("Misinformation Synthesizer Node")
    
    articles = state.get("retrieved_info", [])
    category = state.get("news_category", "general")
    gemini_key = state.get("gemini_key")
    credibility = state.get("credibility_analysis", {})
    
    if not articles:
        state["final_response"] = f"Sorry, I couldn't find any recent articles under the '{category}' category at this time."
        return state

    # Offline compilation fallback in case Gemini fails or is missing
    def run_offline_synthesis():
        category_title = category.upper()
        synthesis = f"### 📰 Curated News Synthesis: {category_title}\n"
        synthesis += f"*Source Method: {credibility.get('method', 'Dynamic Lookup')}*\n\n"
        synthesis += f"🛡️ **Misinformation Guard Summary**:\n"
        synthesis += f"- ✅ Verified Sources: **{credibility.get('verified', 0)}**\n"
        synthesis += f"- ⚠️ Caution Suggested: **{credibility.get('caution', 0)}**\n"
        synthesis += f"- 🔍 Unverified Sources: **{credibility.get('unverified', 0)}**\n\n"
        synthesis += "---\n\n"
        
        for i, art in enumerate(articles, 1):
            cred = art["credibility"]
            status_emoji = "✅" if cred["status"] == "Verified" else "⚠️" if cred["status"] == "Caution" else "🔍"
            synthesis += f"#### {i}. {art['title']}\n"
            synthesis += f"**Source:** {art['source']} ({status_emoji} {cred['status']} - Credibility Score: {cred['score']}%)\n"
            synthesis += f"**Bias Profile:** {cred['bias']}\n"
            synthesis += f"**Summary:** {art['description']}\n"
            synthesis += f"[Read Original Article]({art['url']})\n\n"
            
        synthesis += "> 💡 *Note: Operating in local synthesis mode. To get an advanced AI-synthesized summary analyzing cross-source claims and tracking misinformation, enter your Gemini API Key in the sidebar.*"
        return synthesis

    if not gemini_key:
        state["final_response"] = run_offline_synthesis()
        return state

    # Advanced AI-powered synthesis prompt
    articles_data = []
    for art in articles:
        articles_data.append({
            "title": art["title"],
            "source": art["source"],
            "snippet": art["description"],
            "url": art["url"],
            "credibility_status": art["credibility"]["status"],
            "credibility_score": art["credibility"]["score"],
            "bias": art["credibility"]["bias"]
        })
        
    prompt = (
        f"You are NewsGenie, an AI Information and News Assistant. Your task is to review the following "
        f"news articles gathered for the category '{category}' and synthesize them into a highly engaging, structured report.\n\n"
        f"Follow these strict directives:\n"
        f"1. Create a dynamic headline-style summary of the top news.\n"
        f"2. Summarize each article, extracting key facts. Keep it concise and clean.\n"
        f"3. Incorporate a 'Misinformation & Reliability Guard' section. Evaluate the credibility of the sources, explicitly mentioning which ones are highly verified (e.g. Bloomberg, Reuters) and which ones should be treated with caution, based on the provided metadata.\n"
        f"4. Cite sources clearly using markdown links.\n"
        f"5. End with a 1-sentence warning on how users can cross-check these facts to protect against misinformation.\n\n"
        f"Articles Metadata to Synthesize:\n{json.dumps(articles_data, indent=2)}\n\n"
        f"Structured Synthesis Report:"
    )
    
    try:
        synthesis = call_gemini_api(prompt, gemini_key)
        
        # Inject standard dashboard summary at the top of the AI response
        header = (
            f"### 📰 AI News Synthesis: {category.upper()}\n"
            f"*Source Method: {credibility.get('method', 'Dynamic Lookup')}*\n\n"
            f"🛡️ **Misinformation Guard Dashboard**:\n"
            f"- ✅ Verified Sources: **{credibility.get('verified', 0)}** | "
            f"⚠️ Caution: **{credibility.get('caution', 0)}** | "
            f"🔍 Unverified: **{credibility.get('unverified', 0)}**\n\n"
            f"---\n\n"
        )
        state["final_response"] = header + synthesis
    except Exception as e:
        print(f"Synthesis Node LLM Error: {e}. Falling back to offline synthesis.")
        state["final_response"] = run_offline_synthesis()
        
    return state

# Define workflow graph routing
def route_after_classification(state: AgentState):
    if state.get("query_type") == "news":
        return "news_fetcher"
    return "general_assistant"

# Compile and build the LangGraph workflow
def build_workflow():
    workflow = StateGraph(AgentState)
    
    # Register Nodes
    workflow.add_node("router", router_node)
    workflow.add_node("news_fetcher", news_fetcher_node)
    workflow.add_node("general_assistant", general_assistant_node)
    workflow.add_node("misinformation_synthesizer", misinformation_synthesizer_node)
    
    # Configure graph paths
    workflow.set_entry_point("router")
    
    # Conditional routing edge from router node
    workflow.add_conditional_edges(
        "router",
        route_after_classification,
        {
            "news_fetcher": "news_fetcher",
            "general_assistant": "general_assistant"
        }
    )
    
    # Connect news path to synthesis
    workflow.add_edge("news_fetcher", "misinformation_synthesizer")
    
    # End points
    workflow.add_edge("misinformation_synthesizer", END)
    workflow.add_edge("general_assistant", END)
    
    return workflow.compile()

# Compile single global instance of the workflow
compiled_workflow = build_workflow()

def run_newsgenie_query(user_query: str, history: List[Dict[str, str]] = None, gemini_key: str = None, news_key: str = None) -> Dict[str, Any]:
    """
    High-level entry point to execute a query through the LangGraph workflow.

    Performs a fail-fast API key check BEFORE touching the graph. If a required
    key is missing, returns a structured error state immediately so the UI can
    surface a clear, actionable message to the user.
    """
    if history is None:
        history = []

    # ─── FAIL-FAST: Validate required API keys before doing anything ─────────
    key_report = config.validate_api_keys()
    if not key_report["valid"]:
        missing_list = "\n".join(f"  • `{k}`" for k in key_report["missing"])
        error_message = (
            "## ⛔ Configuration Error — Missing Required API Keys\n\n"
            "NewsGenie cannot start because the following **required** environment "
            "variables are not set:\n\n"
            f"{missing_list}\n\n"
            "### How to fix this\n"
            "1. Open (or create) the `.env` file in the `newsgenie/` directory.\n"
            "2. Add the missing keys:\n"
            "   ```\n"
            "   GEMINI_API_KEY=your_google_ai_studio_key_here\n"
            "   NEWS_API_KEY=your_newsapi_org_key_here   # optional but recommended\n"
            "   ```\n"
            "3. Restart the app with `streamlit run app.py`.\n\n"
            "> 💡 Get a free Gemini API key at [aistudio.google.com](https://aistudio.google.com/app/apikey).\n"
            "> 💡 Get a free NewsAPI key at [newsapi.org](https://newsapi.org/)."
        )
        # Return a fake-but-complete AgentState so the caller doesn't crash
        return {
            "messages": history + [{"role": "user", "content": user_query}],
            "query_type": "error",
            "news_category": None,
            "query_topic": None,
            "retrieved_info": [],
            "credibility_analysis": {},
            "final_response": error_message,
            "gemini_key": "",
            "news_key": "",
            "trace": ["⛔ Key Validation Failed"],
            "error": f"Missing keys: {', '.join(key_report['missing'])}",
        }
    # ─────────────────────────────────────────────────────────────────────────

    # Append the new user query to the history passed to the state
    messages = history + [{"role": "user", "content": user_query}]

    # Initialize the workflow state
    initial_state = AgentState(
        messages=messages,
        query_type="",
        news_category="",
        query_topic=None,
        retrieved_info=[],
        credibility_analysis={},
        final_response="",
        gemini_key=gemini_key or "",
        news_key=news_key or "",
        trace=[],
        error=""
    )

    # Run the workflow graph
    final_state = compiled_workflow.invoke(initial_state)
    return final_state
