import os
from dotenv import load_dotenv

load_dotenv()

API_URL: str = os.getenv("LEON_API_URL", "http://localhost:8000").rstrip("/")
LLM_PROVIDER: str = os.getenv("LEON_LLM_PROVIDER", "gemini").lower()
ADMIN_API_KEY: str = os.getenv("ADMIN_API_KEY", "")

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
