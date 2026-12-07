#!/usr/bin/env python3
"""把 ais3-2026（團隊私有 repo）的兩個互動網頁與專案介紹，組成可以直接放上 GitHub Pages 的靜態網站。

用法（在這個 repo 的根目錄）：

    python -X utf8 tools/build_site.py --src ../ais3-2026

一律從來源 repo 的某個 commit（預設 HEAD）讀檔，不讀工作樹，所以網站內容一定對得上一個 commit。
兩個互動網頁的資料原封不動，只在 <head> 加 noindex、在 </body> 前加出處與「潛在曝險」聲明。
需要 Python 3.11 以上與 markdown 套件（python -m pip install markdown）。
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent

# (來源路徑, 網站上的檔名, 標題, 說明)；說明沿用專案介紹與 README 的原句
TOOLS = [
    ("out/full/decision_engine.html", "decision_engine.html", "多維度決策引擎",
     "五維度雷達拆解、跨來源衝突檢視、新情報即時匯入重評模擬；逐案明細與機關彙總可以排序、下載。"),
    ("out/full/chain_graph.html", "chain_graph.html", "潛在曝險關係鏈圖",
     "可以從廠牌、得標廠商或機關出發，逐層展開；下方有可排序、可下載的表格。"),
]
INTRO = "專案介紹.md"
ORGANIZER_README = "data/AIS3-HK2_A-procurement_2026-10-31/README.md"
EXTERNAL_README = "data/external/README.md"

ROBOTS = '<meta name="robots" content="noindex, nofollow, noarchive">'
DISCLAIMER = "所有結果都是依公開採購資料推論的潛在曝險，是盤點的線索，不代表機關確實存在漏洞。"
FONT = "system-ui,-apple-system,'Segoe UI','Noto Sans TC','Microsoft JhengHei',sans-serif"

TOOL_FOOTER = f"""
<footer id="site-attribution" style="max-width:1200px;margin:40px auto 0;padding:14px 20px 32px;border-top:1px solid rgba(127,127,127,.35);font:12px/1.75 {FONT};opacity:.85">
<p style="margin:0 0 6px"><strong>潛在曝險，不是確定的漏洞。</strong>{DISCLAIMER}</p>
<p style="margin:0 0 6px">資料出處：決標與招標公告取自政府電子採購網（經 PCC-API 取得）；共契品項目錄取自數位發展部數位產業署政府軟體採購網；CVE 與 CPE 衍生自 NIST NVD 資料；KEV 取自 CISA Known Exploited Vulnerabilities Catalog（CC0 1.0）；TVN、警示、警訊取自 TWCERT/CC，著作權屬 TWCERT/CC，這裡只保留結構化欄位、短摘要與出處網址。其他外部來源與授權見首頁。</p>
<p style="margin:0"><a href="./" style="color:inherit">← 回首頁</a>　<a href="./#sources" style="color:inherit">出處與授權</a></p>
</footer>
"""


def git(src: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(src), *args], check=True, capture_output=True,
                          text=True, encoding="utf-8").stdout.strip()


def git_show(src: Path, rev: str, path: str) -> str:
    raw = subprocess.run(["git", "-C", str(src), "show", f"{rev}:{path}"], check=True,
                         capture_output=True).stdout
    return raw.decode("utf-8")


def inject(page: str) -> str:
    """加 noindex 與頁尾；資料一個字都不動（最後用長度核對）。"""
    m = re.search(r"<meta charset=\"utf-8\">", page, re.I) or re.search(r"<head[^>]*>", page, re.I)
    assert m, "找不到 <head> 或 <meta charset>"
    page2 = page[:m.end()] + "\n" + ROBOTS + page[m.end():]
    assert page2.count("</body>") == 1, "</body> 不是剛好一個，不知道頁尾該插在哪"
    i = page2.rfind("</body>")
    page2 = page2[:i] + TOOL_FOOTER + page2[i:]
    assert len(page2) == len(page) + len("\n" + ROBOTS) + len(TOOL_FOOTER)
    return page2


def section(md: str, heading: str) -> str:
    m = re.search(rf"^{re.escape(heading)}\s*$(.*?)(?=^## |\Z)", md, re.M | re.S)
    assert m, f"找不到「{heading}」這一節"
    return m.group(1)


def autolink(md: str) -> str:
    # Python-Markdown 不會自動把裸網址變成連結
    return re.sub(r"(?<![(<\"`])(https?://[^\s|（）()<>`]+?)(?=[\s|，。；）)]|$)", r"<\1>", md)


def organizer_table(readme: str) -> str:
    rows = [l for l in section(readme, "## 來源、授權與出處").splitlines() if l.startswith("|")]
    return autolink("\n".join(rows))


def external_table(readme: str) -> str:
    rows = [l for l in section(readme, "## 總表").splitlines() if l.startswith("|")]
    out = []
    for i, line in enumerate(rows):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        # 欄位：資料夾｜內容｜發布者｜授權｜規模｜可以怎麼用 → 只留內容、發布者、授權
        out.append("|---|---|---|" if i == 1 else "| " + " | ".join(cells[1:4]) + " |")
    return "\n".join(out)


def prep_intro(md: str) -> str:
    lines = md.splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]                       # 首頁頂端自己有標題
    out = []
    for line in lines:
        if line.startswith("> 這份文件由") or line.startswith("> 要改文字請改"):
            continue                            # 給 repo 讀者看的產生說明
        out.append(line)
        if line.strip() == "## 怎麼看成果":
            out += ["", "這個網站放的是下表有連結的兩個互動網頁；其他檔案在團隊的 repo 裡。"]
    md = "\n".join(out)
    for src, name, *_ in TOOLS:
        md = md.replace(f"`{src}`", f"[`{name}`]({name})")
    return md


def md_html(md: str) -> str:
    return markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists"], output_format="html")


PAGE = """<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
{robots}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{ color-scheme: light dark; --page:#f7f7f5; --surface:#ffffff; --text:#111110; --text-2:#52514e; --muted:#85837d; --border:#dcdbd4; --accent:#1c5cab; --accent-soft:rgba(28,92,171,.08); --warn-bg:#fff8eb; --warn-border:#e0a84b; }}
@media (prefers-color-scheme: dark) {{ :root {{ --page:#0d0f12; --surface:#16191e; --text:#eef0f4; --text-2:#b4bac4; --muted:#7e8591; --border:#2b313b; --accent:#63a4ff; --accent-soft:rgba(99,164,255,.12); --warn-bg:#2a2112; --warn-border:#8a6a2e; }} }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; background: var(--page); color: var(--text); }}
body {{ font: 15px/1.75 {font}; }}
main {{ max-width: 920px; margin: 0 auto; padding: 48px 24px 64px; }}
header h1 {{ font-size: 28px; line-height: 1.35; margin: 0 0 8px; }}
.sub {{ color: var(--text-2); margin: 0 0 18px; }}
.note {{ background: var(--warn-bg); border: 1px solid var(--warn-border); border-radius: 8px; padding: 10px 14px; margin: 0 0 22px; }}
.tools {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin: 0 0 10px; }}
.tool {{ display: block; text-decoration: none; color: inherit; background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 16px 18px; transition: border-color .15s, background .15s; }}
.tool:hover, .tool:focus-visible {{ border-color: var(--accent); background: var(--accent-soft); }}
.tool b {{ display: block; font-size: 17px; color: var(--accent); margin-bottom: 4px; }}
.tool span {{ display: block; color: var(--text-2); font-size: 14px; }}
.tool small {{ display: block; color: var(--muted); margin-top: 8px; font-size: 12px; }}
.hint {{ color: var(--muted); font-size: 13px; margin: 0; }}
article h2 {{ font-size: 21px; margin: 44px 0 10px; padding-top: 14px; border-top: 1px solid var(--border); }}
article h3 {{ font-size: 17px; margin: 28px 0 8px; }}
article table {{ border-collapse: collapse; margin: 12px 0 18px; font-size: 14px; display: block; overflow-x: auto; }}
article th, article td {{ border: 1px solid var(--border); padding: 6px 10px; text-align: left; vertical-align: top; }}
article th {{ background: var(--surface); white-space: nowrap; }}
article blockquote {{ margin: 12px 0; padding: 2px 14px; border-left: 3px solid var(--border); color: var(--text-2); }}
article code {{ font-family: ui-monospace, "Cascadia Mono", Consolas, monospace; font-size: .88em; background: var(--accent-soft); padding: 1px 5px; border-radius: 4px; }}
a {{ color: var(--accent); }}
footer {{ color: var(--muted); font-size: 13px; border-top: 1px solid var(--border); margin-top: 48px; padding-top: 14px; }}
</style>
</head>
<body>
<main>
<header>
<h1>{title}</h1>
<p class="sub">{subtitle}</p>
<p class="note"><strong>潛在曝險，不是確定的漏洞。</strong>{disclaimer}</p>
<div class="tools">
{cards}
</div>
<p class="hint">兩個網頁都把資料內嵌在檔案裡，第一次開啟要下載 {size_range} MB，請稍候幾秒。</p>
</header>
<article>
{intro}
<h2 id="sources">出處與授權</h2>
{sources}
</article>
<footer>網頁產生於 {built}，內容來自團隊 repo 的 commit <code>{commit}</code>；資料截至 {asof}。</footer>
</main>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", type=Path, default=ROOT.parent / "ais3-2026", help="ais3-2026 的本機路徑")
    ap.add_argument("--rev", default="HEAD", help="從哪個 commit 讀檔（預設 HEAD）")
    ap.add_argument("--out", type=Path, default=ROOT, help="輸出資料夾（預設這個 repo 的根目錄）")
    a = ap.parse_args()

    commit = git(a.src, "rev-parse", "--short", a.rev)
    intro_md = git_show(a.src, a.rev, INTRO)
    m = re.search(r"資料截至 (\d{4}-\d{2}-\d{2})", intro_md)
    asof = m.group(1) if m else "（未標示）"
    title = intro_md.splitlines()[0].lstrip("# ").strip()

    sizes = []
    cards = []
    for src, name, label, desc in TOOLS:
        page = git_show(a.src, a.rev, src)
        out = inject(page)
        (a.out / name).write_text(out, encoding="utf-8", newline="\n")
        mb = len(out.encode("utf-8")) / 1e6
        sizes.append(mb)
        cards.append(f'<a class="tool" href="{name}"><b>{label} →</b><span>{desc}</span>'
                     f'<small>{name}・{mb:.1f} MB</small></a>')
        print(f"{name}: {mb:.1f} MB")

    ext = git_show(a.src, a.rev, EXTERNAL_README)
    m = re.search(r"取得日期：(.+?)。", ext)
    ext_date = f"（取得日期 {m.group(1)}）" if m else ""
    sources_md = "\n".join([
        "主辦單位提供的三包資料：",
        "",
        organizer_table(git_show(a.src, a.rev, ORGANIZER_README)),
        "",
        f"自行取得的外部資料{ext_date}：",
        "",
        external_table(ext),
        "",
        "- CVE 與 CPE 衍生自 NIST NVD 資料（公共領域）；本作品未經 NVD 背書或認證。",
        "- 標示「政府資料開放授權條款第 1 版」的資料，依該條款釋出：<https://data.gov.tw/license>。",
        "- CWE 編號對照取自 MITRE CWE，Copyright © The MITRE Corporation；*CWE is a trademark of The MITRE Corporation.*",
        "- 全部都是被動取得的公開資料，沒有對任何機關或廠商的系統做掃描、探測或登入嘗試。",
    ])

    lo, hi = min(sizes), max(sizes)
    index = PAGE.format(
        robots=ROBOTS, title=title, font=FONT, disclaimer=DISCLAIMER,
        subtitle=f"2026 AIS3 資安專題黑客松作品（主題：公部門軟硬體供應鏈安全）・資料截至 {asof}",
        cards="\n".join(cards), size_range=f"{lo:.0f}～{hi:.0f}" if round(lo) != round(hi) else f"約 {hi:.0f}",
        intro=md_html(prep_intro(intro_md)), sources=md_html(sources_md),
        built=dt.date.today().isoformat(), commit=commit, asof=asof,
    )
    (a.out / "index.html").write_text(index, encoding="utf-8", newline="\n")
    (a.out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"index.html: {len(index.encode('utf-8')) / 1e3:.0f} KB（來源 commit {commit}，資料截至 {asof}）")


if __name__ == "__main__":
    main()
