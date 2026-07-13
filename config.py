import os
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv

# Load local environment variables if a .env file exists
load_dotenv()

def get_gemini_api_key(custom_key=None):
    """
    Get the Gemini API key. Checks custom key first, then environment variables.
    """
    if custom_key:
        return custom_key.strip()
    
    # Try common environment variables for Gemini / Google AI Studio
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if key:
        return key.strip()
    return None

def get_news_api_key(custom_key=None):
    """
    Get the NewsAPI key. Checks custom key first, then environment variables.
    """
    if custom_key:
        return custom_key.strip()
    
    key = os.environ.get("NEWS_API_KEY")
    if key:
        return key.strip()
    return None

def validate_api_keys():
    """
    Checks all required API keys and returns a validation report.

    Returns a dict:
      {
        "valid": bool,            # True only when ALL required keys are present
        "gemini_present": bool,
        "news_present": bool,
        "missing": [str],         # Human-readable list of missing key names
        "warnings": [str],        # Keys that are optional but improve experience
      }
    """
    gemini_key = get_gemini_api_key()
    news_key   = get_news_api_key()

    missing  = []
    warnings = []

    # GEMINI_API_KEY is required for LLM routing & synthesis
    if not gemini_key:
        missing.append("GEMINI_API_KEY (or GOOGLE_API_KEY)")

    # NEWS_API_KEY is optional – the app falls back to DuckDuckGo without it
    if not news_key:
        warnings.append("NEWS_API_KEY – live headlines unavailable, using web search fallback")

    return {
        "valid":           len(missing) == 0,
        "gemini_present":  gemini_key is not None,
        "news_present":    news_key is not None,
        "missing":         missing,
        "warnings":        warnings,
    }
