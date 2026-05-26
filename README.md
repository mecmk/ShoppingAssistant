# Local AI Shopping Assistant

A terminal-based RAG chatbot that scrapes live eBay listings and uses Claude to answer shopping questions with real product data.

## How it works

1. Scrapes eBay for product listings matching your query
2. Embeds them into a local ChromaDB vector store using `sentence-transformers`
3. On each chat turn, retrieves the top-20 most relevant listings and injects them into Claude's context (prompt-cached for efficiency)
4. Streams Claude's response back as a conversational recommendation

## Setup

**Requirements:** Python 3.10+, an [Anthropic API key](https://console.anthropic.com/)

```bash
# Install dependencies
pip install -r requirements.txt

# Add your API key
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY=sk-ant-...
```

Or use the provided setup script:

```bash
bash setup.sh
```

## Usage

```bash
# Chat using existing data (auto-scrapes on first run, default query: iPhone 14)
python main.py

# Scrape a different product
python main.py --query "Samsung Galaxy S24"

# Force a fresh scrape
python main.py --refresh

# Debug logging
python main.py --debug
```

**In-chat commands:** `reset` (clear history) · `stats` (show store info) · `quit`

## Configuration

Edit [config.py](config.py) to change:

| Setting | Default | Description |
|---|---|---|
| `CLAUDE_MODEL` | `claude-sonnet-4-6` | Claude model to use |
| `CHROMA_DB_PATH` | `./chroma_db` | Local vector store path |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence-transformer model (~80MB) |

## Stack

- **LLM:** Claude via Anthropic SDK (streamed, prompt-cached)
- **Vector store:** ChromaDB (local)
- **Embeddings:** `sentence-transformers` (`all-MiniLM-L6-v2`, 384-dim)
- **Scraping:** `requests` + `BeautifulSoup4`
- **UI:** `rich`
