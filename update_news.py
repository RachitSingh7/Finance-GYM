import json, re, html, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

FEEDS = {
    "Economic Times Markets": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "RBI": "https://rbi.org.in/pressreleases_rss.xml",
    "SEBI": "https://www.sebi.gov.in/sebirss.xml",
}

def summarise(text, title):
    text = html.unescape(text or "")
    text = re.sub(r"(?s)<(script|style)\b.*?</\1>|<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    if text.lower() == title.lower():
        return ""
    return text if len(text) <= 220 else text[:220].rsplit(" ", 1)[0] + "..."

def parse(data):
    out = []
    for item in ET.fromstring(data.strip()).iter("item"):
        title = html.unescape(re.sub(r"\s+", " ", item.findtext("title") or "")).strip()
        link = (item.findtext("link") or "").strip()
        if title and link.startswith("http"):
            out.append({"title": title, "link": link, "summary": summarise(item.findtext("description"), title), "date": (item.findtext("pubDate") or "").strip()})
    return out[:6]

def main():
    try:
        old = json.load(open("news.json", encoding="utf-8"))["sources"]
    except Exception:
        old = {}
    sources, ok = {}, 0
    for name, url in FEEDS.items():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (FinanceGym news reader)"})
            items = parse(urllib.request.urlopen(req, timeout=30).read())
            if not items:
                raise ValueError("no headlines found")
            sources[name] = {"items": items, "fetched": datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %I:%M %p IST")}
            ok += 1
            print(name, "OK", len(items))
        except Exception as error:
            print(name, "FAILED:", error)
            if name in old:
                sources[name] = old[name]
    if not ok:
        raise SystemExit("Every feed failed, so news.json was left unchanged.")
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump({"sources": sources}, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
