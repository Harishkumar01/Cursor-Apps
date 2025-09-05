from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import httpx
from cachetools import TTLCache
from typing import List, Optional
from datetime import datetime

# CryptoPanic free API endpoint (no API key needed for public news)
NEWS_API_URL = "https://cryptopanic.com/api/v1/posts/?auth_token=demo&public=true"

# Cache: maxsize=100, TTL=300 seconds (5 minutes)
news_cache = TTLCache(maxsize=100, ttl=300)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def fetch_news_from_api():
    async with httpx.AsyncClient() as client:
        resp = await client.get(NEWS_API_URL)
        resp.raise_for_status()
        return resp.json()

def parse_articles(data):
    articles = []
    for item in data.get("results", []):
        articles.append({
            "title": item.get("title"),
            "source": item.get("source", {}).get("title", "Unknown"),
            "published_at": item.get("published_at"),
            "url": item.get("url"),
            "category": item.get("kind", "News"),
        })
    return articles

@app.get("/news")
async def get_news(q: Optional[str] = Query(None), category: Optional[str] = Query(None)):
    # Use cache if available
    if "news" in news_cache:
        data = news_cache["news"]
    else:
        try:
            data = await fetch_news_from_api()
            news_cache["news"] = data
        except Exception as e:
            return {"error": "Failed to fetch news.", "details": str(e)}
    articles = parse_articles(data)
    # Filter by keyword
    if q:
        articles = [a for a in articles if q.lower() in (a["title"] or "").lower()]
    # Filter by category
    if category:
        articles = [a for a in articles if a["category"].lower() == category.lower()]
    # Format published date
    for a in articles:
        try:
            a["published_at"] = datetime.fromisoformat(a["published_at"]).strftime("%Y-%m-%d %H:%M")
        except Exception:
            pass
    return {"articles": articles}
