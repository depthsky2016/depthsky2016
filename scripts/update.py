#!/usr/bin/env python3
"""把「最近发布」和「最近在写」填进 README 的标记区间。
用法：python3 scripts/update.py [README 路径...]；GitHub Action 每天跑一次。"""
import datetime, json, os, re, sys, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

REPOS = ["filewise", "shotbox", "zapthen", "freshen"]
NAMES = {"filewise": "Filewise", "shotbox": "Shotbox", "zapthen": "Zapthen", "freshen": "常新 Freshen"}
FEED = "https://sidegiants.com/en/feed.xml"   # 2026-12-05 起业余巨头有英文版；GitHub 访客以海外为主，列英文文章
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

def get(url, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme", "Accept": accept})
    if TOKEN and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()

def releases(n=4):
    out = []
    for repo in REPOS:
        try:
            r = json.loads(get(f"https://api.github.com/repos/depthsky2016/{repo}/releases/latest"))
            bj = (datetime.datetime.fromisoformat(r["published_at"].replace("Z", "+00:00")) + datetime.timedelta(hours=8)).strftime("%Y-%m-%d")  # 和文章一样按北京时间记日期
            out.append((bj, f'<a href="{r["html_url"]}">{NAMES[repo]} {r["tag_name"]}</a>'))  # (date, link)
        except Exception as e:
            print("release skip", repo, e, file=sys.stderr)
    out.sort(reverse=True)
    return "<br>\n".join(f"<code>{d[5:]}</code> {line}" for d, line in out[:n])

def posts(n=4):
    root = ET.fromstring(get(FEED, "application/rss+xml"))
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = it.findtext("pubDate")
        if not title or not link:
            continue
        d = parsedate_to_datetime(pub).strftime("%Y-%m-%d") if pub else ""
        short = re.split(r"[：:]", title)[0]
        items.append((d, f'<a href="{link}?ct=github-profile">{short}</a>'))
    items.sort(reverse=True)
    return "<br>\n".join(f"<code>{d[5:]}</code> {t}" for d, t in items[:n])

def fill(text, key, body):
    return re.sub(rf"(<!-- {key}:start -->).*?(<!-- {key}:end -->)", lambda m: m.group(1) + "\n" + body + "\n" + m.group(2), text, flags=re.S)

if __name__ == "__main__":
    rel, pos = releases(), posts()
    for path in sys.argv[1:] or ["README.md"]:
        s = open(path, encoding="utf-8").read()
        new = fill(fill(s, "releases", rel), "posts", pos)
        if new != s:
            open(path, "w", encoding="utf-8").write(new)
            print("updated", path)
