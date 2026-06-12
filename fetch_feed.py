"""
Kraax daily AI news feed fetcher.
Run manually: py fetch_feed.py
Saves today's feed to YYYY-MM-DD.md in the same folder.
Sources: Hacker News, Reddit r/artificial, Google News RSS.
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

def fetch_reddit():
    items = []
    subs = ['artificial', 'MachineLearning', 'singularity', 'LocalLLaMA']
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    for sub in subs:
        try:
            r = requests.get(f'https://www.reddit.com/r/{sub}/top.json?limit=10&t=day',
                           headers=headers, timeout=10)
            posts = r.json()['data']['children']
            for p in posts:
                d = p['data']
                title = d.get('title', '')
                score = d.get('score', 0)
                url = d.get('url', '')
                permalink = 'https://reddit.com' + d.get('permalink', '')
                if score > 50:
                    items.append((score, f"[r/{sub}] {title}", permalink))
        except Exception as e:
            print(f'Reddit {sub} error: {e}')
    items.sort(reverse=True)
    return items[:10]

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
                title = re.sub(r'\s*-\s*\S+$', '', title)  # remove source suffix
                items.append((0, title, link))
        except Exception as e:
            print(f'Google News error: {e}')
    return items[:10]

def main():
    print(f'Fetching feed for {TODAY}...')

    hn = fetch_hackernews()
    gnews = fetch_google_news()

    lines = [f'# AI Feed — {TODAY}\n']

    lines.append('## Hacker News\n')
    if hn:
        for score, title, url in hn:
            lines.append(f'- [{title}]({url}) *(score: {score})*')
    else:
        lines.append('- no relevant items')

    lines.append('\n## Google News\n')
    if gnews:
        for _, title, url in gnews:
            lines.append(f'- [{title}]({url})')
    else:
        lines.append('- no relevant items')

    OUT_FILE.write_text('\n'.join(lines), encoding='utf-8')
    total = len(hn) + len(gnews)
    print(f'Done. {total} items saved to {OUT_FILE.name}')

if __name__ == '__main__':
    main()
