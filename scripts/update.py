#!/usr/bin/env python3
"""把「最近发布」和「最近在写」填进 README 的标记区间。
用法：python3 scripts/update.py [README 路径...]；由 GitHub Action 运行，见 .github/workflows/update.yml。"""
import datetime, html, json, os, re, sys, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

REPOS = ["filewise", "shotbox", "zapthen", "freshen"]
NAMES = {"filewise": "Filewise", "shotbox": "Shotbox", "zapthen": "Zapthen", "freshen": "常新 Freshen"}
# 访客以海外为主，有英文版的列英文；2026-12-27 起新文章常常只有中文版，没有英文版的就列中文，不让这一栏停住
FEED_EN = "https://sidegiants.com/en/feed.xml"
FEED_ZH = "https://sidegiants.com/feed.xml"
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

def feed_items(url):
    """返回 {不带语言前缀的路径: (发布时间, 标题, 链接)}，中英文同一篇的路径相同。"""
    out = {}
    for it in ET.fromstring(get(url, "application/rss+xml")).iter("item"):
        title, link, pub = ((it.findtext(k) or "").strip() for k in ("title", "link", "pubDate"))
        if title and link and pub:
            path = re.sub(r"^https?://[^/]+(/en(?=/))?", "", link)
            out[path] = (parsedate_to_datetime(pub), title, link)
    return out

def posts(n=4):
    zh, en = feed_items(FEED_ZH), feed_items(FEED_EN)
    items = []
    for path in zh.keys() | en.keys():
        _, title, link = en.get(path) or zh[path]
        when = (zh.get(path) or en[path])[0]   # 补英文版不会把旧文章顶上来
        items.append((when, link, re.split(r"[：:]", title)[0]))
    items.sort(reverse=True)
    return "<br>\n".join(f'<code>{w:%m-%d}</code> <a href="{l}?ct=github-profile">{html.escape(t, quote=False)}</a>' for w, l, t in items[:n])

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
