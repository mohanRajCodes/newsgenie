import time
import requests
from duckduckgo_search import DDGS

# List of highly trusted news outlets
TRUSTED_SOURCES = {
    "reuters": {"bias": "Least Bias", "credibility": 95, "status": "Verified", "category": "General"},
    "bloomberg": {"bias": "Least Bias", "credibility": 92, "status": "Verified", "category": "Finance"},
    "associated press": {"bias": "Least Bias", "credibility": 96, "status": "Verified", "category": "General"},
    "ap": {"bias": "Least Bias", "credibility": 96, "status": "Verified", "category": "General"},
    "bbc news": {"bias": "Left-Center", "credibility": 90, "status": "Verified", "category": "General"},
    "bbc": {"bias": "Left-Center", "credibility": 90, "status": "Verified", "category": "General"},
    "techcrunch": {"bias": "Least Bias", "credibility": 88, "status": "Verified", "category": "Technology"},
    "wired": {"bias": "Left-Center", "credibility": 89, "status": "Verified", "category": "Technology"},
    "the wall street journal": {"bias": "Right-Center", "credibility": 91, "status": "Verified", "category": "Finance"},
    "wsj": {"bias": "Right-Center", "credibility": 91, "status": "Verified", "category": "Finance"},
    "cnbc": {"bias": "Least Bias", "credibility": 88, "status": "Verified", "category": "Finance"},
    "espn": {"bias": "Least Bias", "credibility": 87, "status": "Verified", "category": "Sports"},
    "the athletic": {"bias": "Least Bias", "credibility": 90, "status": "Verified", "category": "Sports"},
    "reuters.com": {"bias": "Least Bias", "credibility": 95, "status": "Verified", "category": "General"},
    "bloomberg.com": {"bias": "Least Bias", "credibility": 92, "status": "Verified", "category": "Finance"},
    "apnews.com": {"bias": "Least Bias", "credibility": 96, "status": "Verified", "category": "General"},
    "nytimes.com": {"bias": "Left-Center", "credibility": 88, "status": "Verified", "category": "General"},
    "new york times": {"bias": "Left-Center", "credibility": 88, "status": "Verified", "category": "General"},
    "ft.com": {"bias": "Least Bias", "credibility": 93, "status": "Verified", "category": "Finance"},
    "financial times": {"bias": "Least Bias", "credibility": 93, "status": "Verified", "category": "Finance"}
}

# Curated high-quality mock news to guarantee the app has beautiful outputs even when completely offline or API limits hit
MOCK_NEWS = {
    "technology": [
        {
            "title": "Gemini 1.5 Pro Unleashed with 1 Million Token Context Window",
            "source": "TechCrunch",
            "url": "https://techcrunch.com/2026/gemini-1-5-pro-release",
            "description": "Google has officially released Gemini 1.5 Pro, featuring a massive context window of 1 million tokens, allowing the AI to process entire books, hours of video, or large codebases in a single prompt.",
            "content": "Google has officially released Gemini 1.5 Pro, featuring a massive context window of 1 million tokens, allowing the AI to process entire books, hours of video, or large codebases in a single prompt. This represents a significant leap forward in conversational AI capabilities, enabling developers and enterprise clients to perform hyper-contextual analysis at scale. Benchmark results indicate that Gemini 1.5 Pro outperforms previous iterations in complex reasoning, coding support, and multi-modal synthesis.",
            "publishedAt": "2026-07-11T14:30:00Z"
        },
        {
            "title": "Apple Reveals Vision Pro 2 Featuring Integrated Apple Intelligence",
            "source": "Wired",
            "url": "https://www.wired.com/story/apple-vision-pro-2-announcement",
            "description": "Apple has announced its next-generation Vision Pro 2 headset, integrating deep system-level AI capabilities that allow real-time transcription, language translation, and intelligent spatial environments.",
            "content": "Apple has announced its next-generation Vision Pro 2 headset, integrating deep system-level AI capabilities that allow real-time transcription, language translation, and intelligent spatial environments. The new spatial computing device is lighter, features dual 4K micro-OLED displays with higher refresh rates, and introduces 'Spatial Intelligence'—a suite of contextual AI utilities running locally on the device's advanced M4 and R2 processors.",
            "publishedAt": "2026-07-10T09:15:00Z"
        },
        {
            "title": "Quantum Computing Reaches Practical Benchmarks in Logistics Optimization",
            "source": "MIT Technology Review",
            "url": "https://www.technologyreview.com/quantum-computing-logistics",
            "description": "Researchers have successfully demonstrated quantum supremacy in real-world supply chain optimization tasks, solving complex routing problems in seconds that would take supercomputers days.",
            "content": "Researchers have successfully demonstrated quantum supremacy in real-world supply chain optimization tasks, solving complex routing problems in seconds that would take supercomputers days. Utilizing a hybrid quantum-classical processor array containing 128 logical qubits, the researchers optimized global shipping lane operations under dynamic weather conditions, proving that quantum computing has graduated from purely theoretical physics to practical commercial applications.",
            "publishedAt": "2026-07-09T18:45:00Z"
        }
    ],
    "finance": [
        {
            "title": "Federal Reserve Signals Rate Cuts Amid Easing Inflation Pressures",
            "source": "Bloomberg",
            "url": "https://www.bloomberg.com/news/fed-signals-rate-cuts-2026",
            "description": "The Federal Reserve indicated it may begin cutting interest rates in the upcoming quarter, citing steady progress toward its 2% inflation target and stable job market figures.",
            "content": "The Federal Reserve indicated it may begin cutting interest rates in the upcoming quarter, citing steady progress toward its 2% inflation target and stable job market figures. Wall Street responded favorably to the news, with the S&P 500 and Nasdaq indices closing at record highs. Chairman Powell noted that while the central bank remains vigilant, recent economic indicators suggest a soft landing is well within reach, prompting adjustments in monetary tightening.",
            "publishedAt": "2026-07-12T10:00:00Z"
        },
        {
            "title": "Global Tech Stocks Rally Following Blockbuster Earnings Reports",
            "source": "Reuters",
            "url": "https://www.reuters.com/business/global-stocks-rally-tech-earnings",
            "description": "Global stock markets surged as major semiconductor and cloud infrastructure providers reported earnings that blew past analyst projections, driven by relentless enterprise AI demand.",
            "content": "Global stock markets surged as major semiconductor and cloud infrastructure providers reported earnings that blew past analyst projections, driven by relentless enterprise AI demand. In London, the FTSE 100 hit a six-month high, while Asian markets in Tokyo and Seoul closed up over 2.5%. Financial analysts suggest that enterprise capital expenditure on AI and server infrastructure shows no signs of slowing, supporting long-term growth valuations.",
            "publishedAt": "2026-07-11T16:20:00Z"
        },
        {
            "title": "European Union Formulates Comprehensive Digital Asset Tax Framework",
            "source": "The Wall Street Journal",
            "url": "https://www.wsj.com/articles/eu-crypto-tax-framework-2026",
            "description": "The European Commission has proposed a standardized taxation framework for digital currencies and blockchain assets across all 27 member states to prevent tax evasion and clarify regulatory rules.",
            "content": "The European Commission has proposed a standardized taxation framework for digital currencies and blockchain assets across all 27 member states to prevent tax evasion and clarify regulatory rules. The framework, expected to take effect next fiscal year, establishes clear classifications for utility tokens, stablecoins, and governance assets. While crypto advocacy groups expressed concern over potential compliance costs, institutions welcomed the regulatory certainty.",
            "publishedAt": "2026-07-10T11:05:00Z"
        }
    ],
    "sports": [
        {
            "title": "ICC Men's Cricket World Cup: Dramatic Final Over Decides Champions in Thrilling Finish",
            "source": "ESPN",
            "url": "https://www.espn.com/cricket/world-cup-final-2026",
            "description": "A thrilling final over in the cricket world cup final saw the chasing team hit two consecutive sixes to clinch the trophy in front of a packed stadium.",
            "content": "A thrilling final over in the cricket world cup final saw the chasing team hit two consecutive sixes to clinch the trophy in front of a packed stadium. With 12 runs needed off the last 6 deliveries, the batsman showcased extreme poise and power to secure a historical victory, capping off a tournament celebrated for its high scores and intense rivalries.",
            "publishedAt": "2026-07-12T21:00:00Z"
        },
        {
            "title": "Athletics Championships: Records Tumble in Men's and Women's Finals",
            "source": "ESPN",
            "url": "https://www.espn.com/athletics/championships-records-2026",
            "description": "A historic night at the World Athletics Championships saw three world records broken in a single session, highlighted by a blistering performance in the women's 400m hurdles.",
            "content": "A historic night at the World Athletics Championships saw three world records broken in a single session, highlighted by a blistering performance in the women's 400m hurdles. Fans in the stadium witnessed athletes push the boundaries of human speed and endurance. Sports scientists credit advanced running shoe composite designs and optimized training regimens using biometric feedback for the sudden surge in record-breaking athletic performances.",
            "publishedAt": "2026-07-12T20:10:00Z"
        },
        {
            "title": "FIFA Unveils New High-Tech Offside Automation for Next World Cup",
            "source": "BBC Sport",
            "url": "https://www.bbc.co.uk/sport/football/fifa-offside-automation",
            "description": "FIFA has announced the deployment of an AI-driven, ball-embedded sensor array coupled with skeletal-tracking cameras to deliver instantaneous and error-free offside calls.",
            "content": "FIFA has announced the deployment of an AI-driven, ball-embedded sensor array coupled with skeletal-tracking cameras to deliver instantaneous and error-free offside calls. The system, which tracks 29 skeletal points per player at 120 frames per second, aims to eliminate prolonged VAR delay times. Pre-tournament testing demonstrated a 99.8% accuracy rate, paving the way for faster matches and clearer visual explanations for viewers on-screen.",
            "publishedAt": "2026-07-11T12:00:00Z"
        }
    ]
}

def analyze_source_credibility(source_name, url=None):
    """
    Analyzes the reliability and credibility of a news source.
    Filters misinformation by checking domain bias and scoring trustworthiness.
    """
    if not source_name:
        return {
            "score": 50,
            "status": "Unverified",
            "bias": "Unknown",
            "details": "Source name was not provided. Caution advised when reviewing information."
        }
    
    clean_name = source_name.lower().strip()
    
    # Check exact and substring matches in trusted sources
    matched_info = None
    for key, val in TRUSTED_SOURCES.items():
        if key in clean_name or clean_name in key:
            matched_info = val
            break
            
    if matched_info:
        return {
            "score": matched_info["credibility"],
            "status": matched_info["status"],
            "bias": matched_info["bias"],
            "details": f"Established news organization with a profile of {matched_info['bias'].lower()} and verified editorial standards."
        }
    
    # Check common warning patterns for unverified/sensationalized sources
    sensational_domains = ["breitbart", "infowars", "dailymail", "daily mail", "buzzfeed", "rt.com", "sputnik", "nationalenquirer"]
    for s_dom in sensational_domains:
        if s_dom in clean_name:
            return {
                "score": 40,
                "status": "Caution",
                "bias": "High Bias / Sensationalist",
                "details": "This source has a track record of editorial bias or sensationalized clickbait reporting. Double-check claims."
            }
            
    # Default fallbacks
    if url:
        # If it's a known URL format, give a moderate score
        if any(ext in url for ext in [".edu", ".gov", ".org"]):
            return {
                "score": 85,
                "status": "Verified",
                "bias": "Academic/Institutional",
                "details": "Published by an educational, governmental, or non-profit organization. Generally reliable."
            }
            
    return {
        "score": 65,
        "status": "Unverified",
        "bias": "Balanced/Uncategorized",
        "details": "Independent source or personal blog. Editorial standards are not verified. Verify facts from other outlets."
    }

def get_news_by_category(category, api_key=None, query=None):
    """
    Fetches real-time news based on a category and query context.
    Priority:
    1. NewsAPI (if key provided and query succeeds)
    2. DuckDuckGo News Search
    3. High-quality Curated Mock News (as reliable fallback)
    """
    category = category.lower().strip()
    
    # Standard NewsAPI categories: business, entertainment, general, health, science, sports, technology
    # We map 'finance' to 'business'
    newsapi_category = category
    if category == "finance":
        newsapi_category = "business"
        
    articles = []
    fetch_success = False
    fetch_method = ""

    # Method 1: NewsAPI
    if api_key:
        try:
            # If query is specified, use everything search endpoint, otherwise top-headlines category
            if query:
                url = f"https://newsapi.org/v2/everything?q={query}&pageSize=6&apiKey={api_key}"
                fetch_method = f"NewsAPI (Search for '{query}')"
            else:
                url = f"https://newsapi.org/v2/top-headlines?category={newsapi_category}&country=us&pageSize=6&apiKey={api_key}"
                fetch_method = f"NewsAPI (Live Feed for '{category}')"
                
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                raw_articles = data.get("articles", [])
                if raw_articles:
                    for art in raw_articles:
                        if art.get("title") and art.get("url"):
                            articles.append({
                                "title": art["title"],
                                "source": art.get("source", {}).get("name", "Unknown Source"),
                                "url": art["url"],
                                "description": art.get("description", "") or "",
                                "content": art.get("content", "") or art.get("description", "") or "",
                                "publishedAt": art.get("publishedAt", "")
                            })
                    if articles:
                        fetch_success = True
        except Exception as e:
            # Log error and fall through to DuckDuckGo search
            print(f"NewsAPI error: {e}. Falling back to DuckDuckGo search.")

    # Method 2: DuckDuckGo News Search
    if not fetch_success:
        try:
            # Map query keywords
            if query:
                search_query = f"{query} news"
            else:
                search_query = f"{category} news"
                if category == "finance":
                    search_query = "finance business economy news"
                elif category == "technology":
                    search_query = "technology tech innovation AI news"
                elif category == "sports":
                    search_query = "sports headlines match news"

            with DDGS() as ddgs:
                ddgs_results = list(ddgs.news(keywords=search_query, max_results=6))
                
            if ddgs_results:
                for res in ddgs_results:
                    articles.append({
                        "title": res.get("title", ""),
                        "source": res.get("source", "Web Search"),
                        "url": res.get("url", ""),
                        "description": res.get("body", ""),
                        "content": res.get("body", ""),
                        "publishedAt": res.get("date", "")
                    })
                if articles:
                    fetch_success = True
                    fetch_method = f"DuckDuckGo News Search for '{query if query else category}'"
        except Exception as e:
            print(f"DuckDuckGo search error: {e}. Falling back to curated mock news.")

    # Method 3: Curated Mock News Fallback
    if not fetch_success:
        # Retrieve mock news for the category (or default to technology)
        mock_category = category if category in MOCK_NEWS else "technology"
        articles = MOCK_NEWS[mock_category]
        fetch_method = f"Curated Demonstration Feed (Offline Fallback for '{category}')"

    # Post-process articles to inject credibility scoring
    for art in articles:
        cred = analyze_source_credibility(art["source"], art["url"])
        art["credibility"] = cred

    return {
        "success": True,
        "method": fetch_method,
        "category": category,
        "articles": articles
    }

def search_web(query, max_results=5):
    """
    Performs a general text search query via DuckDuckGo.
    """
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        if results:
            formatted_results = []
            for res in results:
                # DDGS text returns keys: title, href, body
                formatted_results.append({
                    "title": res.get("title", ""),
                    "url": res.get("href", ""),
                    "snippet": res.get("body", "")
                })
            return {"success": True, "results": formatted_results}
    except Exception as e:
        print(f"Web search error: {e}")
        
    # Return mock results if offline/failed to prevent breakages
    return {
        "success": False,
        "results": [
            {
                "title": f"Search Results for '{query}'",
                "url": "https://example.com",
                "snippet": f"Could not connect to live search index for query: '{query}'. Please verify your internet connection. (Offline Simulation)"
            }
        ]
    }
