"""
RAG-powered shopping chatbot using Claude.

Architecture:
  1. Embed user query with sentence-transformers
  2. Retrieve top-20 most similar products from ChromaDB
  3. Inject products into Claude's context (prompt-cached for efficiency)
  4. Stream Claude's response back to the caller
"""

import anthropic

from config import CLAUDE_MODEL
from vectorstore import ProductVectorStore


_SYSTEM_TEMPLATE = """\
You are an expert AI shopping assistant. You help users find the best deals on smartphones by \
analyzing real product listings from multiple sources (eBay, Swappa, Back Market, Amazon Renewed).

Your expertise:
- Comparing product value across conditions (New > Like New > Excellent > Very Good > Good > Fair)
- Identifying the best price-to-quality ratio for each user's budget
- Flagging important details: storage capacity, carrier lock status, known issues
- Giving concrete, actionable recommendations with prices

Rules:
- Recommend ONLY products from the PRODUCT LISTINGS section below
- Always mention the exact price and condition for each recommendation
- If a user specifies a budget, do not recommend products above it
- Rank primarily by value (quality per dollar), not just lowest price
- A "Good" refurbished phone from a reputable source often beats a "Fair" phone
- Be concise but thorough — users want recommendations, not essays

Database: {count} real product listings from live scraping + curated sources.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PRODUCT LISTINGS (ranked by relevance to your query):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{products}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\
"""


class ShoppingChatbot:
    def __init__(self, vector_store: ProductVectorStore):
        self._client = anthropic.Anthropic()
        self._store = vector_store
        self._history: list[dict] = []

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def chat(self, user_message: str) -> str:
        """Send a message, stream the response to stdout, return full text."""
        products = self._store.search(user_message, n_results=20)
        system = _SYSTEM_TEMPLATE.format(
            count=self._store.count(),
            products=self._format_products(products),
        )

        self._history.append({"role": "user", "content": user_message})

        full_text = ""

        # Prompt cache the system prompt (product listings change rarely per turn).
        # Using adaptive thinking OFF for chat — fast, conversational responses.
        with self._client.messages.stream(
            model=CLAUDE_MODEL,
            max_tokens=2048,
            system=[
                {
                    "type": "text",
                    "text": system,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=self._history,
            thinking={"type": "disabled"},
        ) as stream:
            for text in stream.text_stream:
                print(text, end="", flush=True)
                full_text += text

        print()  # terminal newline
        self._history.append({"role": "assistant", "content": full_text})
        return full_text

    def reset(self):
        self._history.clear()

    def history_length(self) -> int:
        return len(self._history)

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    @staticmethod
    def _format_products(results: list[dict]) -> str:
        if not results:
            return "No matching products found in database."

        lines = []
        for i, r in enumerate(results, 1):
            m = r["metadata"]
            line = f"{i:2}. [{m['source']}] {m['title']}"
            line += f"\n     Price: ${m['price']:.2f}  |  Condition: {m['condition']}"
            extras = []
            if m.get("storage"):
                extras.append(f"Storage: {m['storage']}")
            if m.get("carrier"):
                extras.append(f"Carrier: {m['carrier']}")
            if extras:
                line += f"  |  {' | '.join(extras)}"
            if m.get("url"):
                line += f"\n     URL: {m['url'][:90]}"
            lines.append(line)

        return "\n\n".join(lines)
