import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = "claude-sonnet-4-6"

CHROMA_DB_PATH = "./chroma_db"
COLLECTION_NAME = "shopping_products"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"  # 384-dim, ~80MB, fast
