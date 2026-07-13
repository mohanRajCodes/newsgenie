# Course End Project Report: NewsGenie
## AI-Powered Information and News Assistant

---

### Section 1: AI Chatbot Design
#### 1. Conversation Management Strategy
NewsGenie uses a state-preserving chat session architecture built on top of Streamlit's `st.session_state` and LangGraph's dynamic `AgentState`.
* **Context Preservation**: The conversation history is stored as a list of dictionaries with `"role"` and `"content"`.
* **History Truncation**: To prevent exceeding token limits on long chats, only the last six messages are passed as context to the Gemini LLM during generation, safeguarding system prompt instructions.
* **Trace Verification**: For auditing and transparency, every time a response is generated, the path of graph nodes traversed during execution is captured in the state (e.g. `["Router Node", "News Fetcher Node", "Misinformation Synthesizer Node"]`) and displayed in the user interface.

#### 2. Query Differentiation Blueprint (Intent Routing)
To separate conversational queries from news-gathering intents, NewsGenie runs a dual-layer router:
1. **Primary LLM Classifier**: The system prompts Gemini with strict system instructions, asking it to inspect the user's latest message and return a JSON block specifying whether it's `"news"` or `"general"`, and identify a category (`"technology"`, `"finance"`, or `"sports"`).
2. **Deterministic Heuristic Backup**: If the API key is missing or calls time out, the system automatically falls back to an NLP keyword matching ruleset. It checks the text for common news tokens (e.g., *latest, headlines, update, stock, market, f1, AI*) and extracts category labels automatically, ensuring uninterrupted routing.

*LLM Classification Prompt Blueprint:*
```
You are an expert query router. Your job is to classify the user's input query into either a 'news' query (requesting current updates, headlines, or real-time events) or a 'general' query (questions, chat, recipes, explanations of static concepts, coding support).
If it is a 'news' query, identify which category matches best: 'technology', 'finance', or 'sports'.
Output ONLY a raw JSON block in this exact format: {"type": "news"|"general", "category": "technology"|"finance"|"sports"|null}.
Do not include markdown tags, just output the raw JSON string.
```

---

### Section 2: Real-Time News Integration
#### 1. API Integration Architecture
NewsGenie integrates **NewsAPI** (top-headlines endpoint) as its primary real-time news feed.
To make the system highly resilient, a tiered retrieval pipeline is implemented:
* **Tier 1 (NewsAPI)**: Active when the user supplies a valid NewsAPI key.
* **Tier 2 (DuckDuckGo News API)**: Automatically triggered if no key is entered or if the NewsAPI rate limits/failures occur. It performs dynamic scraping of search results.
* **Tier 3 (Curated Mock Feed)**: Active when the app is completely offline or both services are unavailable, ensuring clean, formatted content loads instantly.

#### 2. Source Credibility & Misinformation Filter
A simulated source validator inspects the publisher name of each article. It scores them based on established journalistic reputation and editorial bias:
* **Verified Sources (Trust Score: 85% - 98%)**: BBC, Reuters, Bloomberg, Associated Press, TechCrunch, Wired, The Wall Street Journal, ESPN.
* **Caution Sources (Trust Score: 40% - 50%)**: Known tabloids, clickbait sites, or extreme political blogs (e.g., Daily Mail, InfoWars).
* **Unverified Sources (Trust Score: 60% - 65%)**: Personal blogs or independent social media posts.

#### 3. Sample News Output Structure (Representing Tech, Finance, Sports)
Below is the structured output format synthesized by NewsGenie:

```json
[
  {
    "title": "Gemini 1.5 Pro Unleashed with 1 Million Token Context Window",
    "source": "TechCrunch",
    "url": "https://techcrunch.com/2026/gemini-1-5-pro-release",
    "description": "Google has officially released Gemini 1.5 Pro, featuring a massive context window of 1 million tokens...",
    "publishedAt": "2026-07-11T14:30:00Z",
    "credibility": {
      "score": 88,
      "status": "Verified",
      "bias": "Least Bias",
      "details": "Established news organization with a profile of least bias and verified editorial standards."
    }
  },
  {
    "title": "Federal Reserve Signals Rate Cuts Amid Easing Inflation Pressures",
    "source": "Bloomberg",
    "url": "https://www.bloomberg.com/news/fed-signals-rate-cuts-2026",
    "description": "The Federal Reserve indicated it may begin cutting interest rates in the upcoming quarter...",
    "publishedAt": "2026-07-12T10:00:00Z",
    "credibility": {
      "score": 92,
      "status": "Verified",
      "bias": "Least Bias",
      "details": "Established news organization with a profile of least bias and verified editorial standards."
    }
  },
  {
    "title": "FIFA Unveils New High-Tech Offside Automation for Next World Cup",
    "source": "BBC Sport",
    "url": "https://www.bbc.co.uk/sport/football/fifa-offside-automation",
    "description": "FIFA has announced the deployment of an AI-driven, ball-embedded sensor array coupled with skeletal-tracking cameras...",
    "publishedAt": "2026-07-11T12:00:00Z",
    "credibility": {
      "score": 90,
      "status": "Verified",
      "bias": "Left-Center",
      "details": "Established news organization with a profile of left-center and verified editorial standards."
    }
  }
]
```

---

### Section 3: Workflow & Error Handling
#### 1. LangGraph State Machine Flowchart
The following diagram demonstrates how state transitions are managed inside the graph workflow:

```mermaid
graph TD
    Start([User Input Query]) --> Router[1. Router Node]
    Router -->|If News Intent| Fetcher[2a. News Fetcher Node]
    Router -->|If General Intent| Assistant[2b. General Assistant Node]
    Fetcher --> Synthesizer[3. Misinformation Synthesizer]
    Synthesizer --> Output([Display Final Response + Node Execution Trace])
    Assistant --> Output
```

#### 2. Exception and Error Recovery Matrix
| Scenario | Detection Mechanism | Mitigation / Fallback Action |
|---|---|---|
| **Missing Gemini Key** | Checked at graph initialization | Switches Gemini nodes to "Demo Mode", performing a background DuckDuckGo search to retrieve dynamic answers from web snippets while preserving layout structure. |
| **Missing NewsAPI Key** | Inspected in `news_service.py` | Transparently bypasses NewsAPI requests and switches the fetch node to query DuckDuckGo News search API. |
| **Complete Network Outage**| HTTP request exceptions thrown | Catches connection issues and returns high-quality pre-seeded mock news articles for Tech, Finance, and Sports. |
| **Rate Limit / Quota Exceeded**| Response status code 429 | Bypasses AI-based analysis synthesis and performs local programmatic parsing of retrieved snippets directly. |

---

### Section 4: Technical Setup & Verification
#### 1. Requirements
Install the project dependencies locally in your Python environment:
```bash
streamlit>=1.30.0
langgraph>=0.0.15
google-generativeai>=0.3.0
duckduckgo-search>=5.0.0
python-dotenv>=1.0.0
```

#### 2. How to Launch
1. Navigate to the project directory:
   ```bash
   cd newsgenie
   ```
2. Activate your virtual environment and run the application:
   ```bash
   source venv/bin/activate
   streamlit run app.py
   ```
3. Populate your **`GEMINI_API_KEY`** (and optionally **`NEWS_API_KEY`**) inside the **`.env`** file in the project folder to unlock live chatbot reasoning and synthesis reports.
