"""
Configuration settings for Competitive Intelligence Agent
"""
import os
from dotenv import load_dotenv

# Load environment variables for local development
load_dotenv()


def get_secret(key: str, default: str = None) -> str:
    """
    Universal secret getter - works both locally and on Streamlit Cloud.
    
    CRITICAL: Does NOT access st.secrets during module import!
    Only accesses environment variables during import.
    """
    # ONLY use environment variables (works for both local .env and will work for cloud later)
    value = os.getenv(key)
    if value is not None:
        return value
    
    # Return default
    return default


class Config:
    """Application configuration"""
    
    # API Keys - reads from environment only during import
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
    
    # OpenAI Settings
    OPENAI_MODEL = "gpt-3.5-turbo"
    OPENAI_TEMPERATURE = 0.7
    MAX_TOKENS = 1000
    
    # Research Settings
    MAX_SEARCH_RESULTS = 10
    RESEARCH_DAYS_BACK = 30
    
    # Content Settings
    POST_STYLES = [
        "News Analysis",
        "Educational Explainer",
        "Personal Opinion",
        "Engagement Question",
        "Trend Prediction"
    ]
    
    # RAG Settings
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200
    TOP_K_RESULTS = 5
    
    # Cache Settings
    CACHE_ENABLED = True
    CACHE_TTL_HOURS = 24
    CACHE_DIR = os.getenv("CACHE_DIR", "data/cache")
    
    # Streamlit Settings
    PAGE_TITLE = "🔍 Competitive Intelligence + Content Generator"
    PAGE_ICON = "🔍"
    LAYOUT = "wide"
    
    @classmethod
    def load_streamlit_secrets(cls):
        """
        Load secrets from Streamlit after app starts.
        Call this AFTER set_page_config()!
        """
        try:
            import streamlit as st
            if hasattr(st, 'secrets'):
                cls.OPENAI_API_KEY = st.secrets.get("OPENAI_API_KEY", cls.OPENAI_API_KEY)
                cls.NEWS_API_KEY = st.secrets.get("NEWS_API_KEY", cls.NEWS_API_KEY)
        except:
            pass  # Use environment variables instead
    
    @classmethod
    def validate(cls):
        """Validate that required API keys are present"""
        if not cls.OPENAI_API_KEY:
            return False, "OPENAI_API_KEY not found"
        return True, "Configuration valid"