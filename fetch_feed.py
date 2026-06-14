"""
Kraax daily AI news feed fetcher.
Run manually: py fetch_feed.py [YYYY-MM-DD]
Saves feed to YYYY-MM-DD.md in the same folder.
Sources: Hacker News, Google News RSS, Lobsters, Product Hunt, Hugging Face blog.
"""

import json, requests, re, sys, io
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

FEED_DIR = Path(__file__).parent
TODAY = sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat()
OUT_FILE = FEED_DIR / f"{TODAY}.md"

KEYWORDS = ['ai', 'llm', 'claude', 'openai', 'gemini', 'grok', 'agent', 'model',
            'anthropic', 'mistral', 'cloudflare', 'replicate', 'hugging face',
            'machine learning', 'neural', 'transformer', 'inference']

def is_relevant(text):
    t = text.lower()
    return any(k in t for k in KEYWORDS)

def fetch_hackernews():
    items = []
    try:
        top = requests.get('https://hacker-news.firebaseio.com/v0/topstories.json', timeout=10).json()
        for sid in top[:60]:
            s = requests.get(f'https://hacker-news.firebaseio.com/v0/item/{sid}.json', timeout=5).json()
            if not s or s.get('type') != 'story':
                continue
            title = s.get('title', '')
            if is_relevant(title):
                url = s.get('url', f"https://news.ycombinator.com/item?id={sid}")
                score = s.get('score', 0)
                items.append((score, title, url))
    except Exception as e:
        print(f'HN error: {e}')
    items.sort(reverse=True)
    return items[:10]

def fetch_lobsters():
    items = []
    try:
        r = requests.get('https://lobste.rs/t/ai.json', timeout=10)
        for story in r.json()[:20]:
            title = story.get('title', '')
            url = story.get('url') or f"https://lobste.rs{story.get('short_id_url', '')}"
            score = story.get('score', 0)
            if score > 5:
                items.append((score, title, url))
    except Exception as e:
        print(f'Lobsters error: {e}')
    items.sort(reverse=True)
    return items[:5]

def fetch_producthunt():
    items = []
    try:
        r = requests.get('https://www.producthunt.com/feed', timeout=10)
        root = ET.fromstring(r.content)
        for item in root.findall('.//item')[:30]:
            title = item.findtext('title', '')
            link = item.findtext('link', '')
            if is_relevant(title):
                items.append((0, title, link))
    except Exception as e:
        print(f'Product Hunt error: {e}')
    return items[:5]

def fetch_huggingface():
    items = []
    try:
        r = requests.get('https://huggingface.co/blog/feed.xml', timeout=10)
        root = ET.fromstring(r.content)
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        entries = root.findall('atom:entry', ns) or root.findall('.//item')
        for entry in entries[:10]:
            title = (entry.findtext('atom:title', '', ns) or entry.findtext('title', '')).strip()
            link_el = entry.find('atom:link', ns)
            link = (link_el.get('href') if link_el is not None else '') or entry.findtext('link', '')
            if title:
                items.append((0, title, link))
    except Exception as e:
        print(f'HuggingFace error: {e}')
    return items[:5]

def fetch_google_news():
    items = []
    queries = ['AI+agent+2026', 'LLM+release+2026', 'artificial+intelligence+breakthrough']
    for q in queries:
        try:
            url = f'https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en'
            r = requests.get(url, timeout=10)
            root = ET.fromstring(r.content)
            for item in root.findall('.//item')[:5]:
                title = item.findtext('title', '')
                link = item.findtext('link', '')
                title = re.sub(r'\s*-\s*\S+$', '', title)
                items.append((0, title, link))
        except Exception as e:
            print(f'Google News error: {e}')
    return items[:10]

def main():
    print(f'Fetching feed for {TODAY}...')

    hn = fetch_hackernews()
    lobsters = fetch_lobsters()
    ph = fetch_producthunt()
    hf = fetch_huggingface()
    gnews = fetch_google_news()

    lines = [f'# AI Feed — {TODAY}\n']

    lines.append('## Hacker News\n')
    if hn:
        for score, title, url in hn:
            lines.append(f'- [{title}]({url}) *(score: {score})*')
    else:
        lines.append('- no relevant items')

    lines.append('\n## Lobsters\n')
    if lobsters:
        for score, title, url in lobsters:
            lines.append(f'- [{title}]({url}) *(score: {score})*')
    else:
        lines.append('- no relevant items')

    lines.append('\n## Product Hunt\n')
    if ph:
        for _, title, url in ph:
            lines.append(f'- [{title}]({url})')
    else:
        lines.append('- no relevant items')

    lines.append('\n## Hugging Face\n')
    if hf:
        for _, title, url in hf:
            lines.append(f'- [{title}]({url})')
    else:
        lines.append('- no relevant items')

    lines.append('\n## Google News\n')
    if gnews:
        for _, title, url in gnews:
            lines.append(f'- [{title}]({url})')
    else:
        lines.append('- no relevant items')

    OUT_FILE.write_text('\n'.join(lines), encoding='utf-8')
    total = len(hn) + len(lobsters) + len(ph) + len(hf) + len(gnews)
    print(f'Done. {total} items saved to {OUT_FILE.name}')

if __name__ == '__main__':
    main()
