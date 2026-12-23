"""DuckDuckGo search provider used by REX."""
from ddgs import DDGS

def search_web(query, max_results=4):
    query = (query or "").strip()
    if len(query) < 2:
        return []
    with DDGS(timeout=15) as search:
        results = search.text(query, region="tr-tr", safesearch="moderate", max_results=max_results)
    cleaned = []
    seen = set()
    for item in results or []:
        title = str(item.get("title") or "").strip()
        url = str(item.get("href") or "").strip()
        body = str(item.get("body") or "").strip()
        if title and url.startswith(("https://", "http://")) and url not in seen:
            seen.add(url)
            cleaned.append({"title": title[:180], "url": url[:500], "snippet": body[:800]})
    return cleaned
