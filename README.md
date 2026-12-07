# 順藤摸瓜：展示網頁

2026 AIS3 資安專題黑客松作品「順藤摸瓜：從政府標案逐層拆解公部門軟硬體供應鏈的潛在曝險」的展示網站。

網址：https://yeee3642.github.io/ais3-2026-site/

這個 repo 只放靜態網頁：首頁（專案介紹、出處與授權）、多維度決策引擎、潛在曝險關係鏈圖。程式與資料在團隊的私有 repo。

所有結果都是依公開採購資料推論的**潛在曝險**，是盤點的線索，不代表機關確實存在漏洞。

## 怎麼更新

在團隊 repo 重跑管線並 commit 之後：

```
python -X utf8 tools/build_site.py --src ../ais3-2026
git add -A
git commit -m "更新網頁（來源 commit xxxxxxx）"
git push
```

`tools/build_site.py` 從團隊 repo 的 commit 讀檔（預設 HEAD，不讀工作樹）。兩個互動網頁的資料原封不動，只加兩樣東西：

- `<meta name="robots" content="noindex, nofollow, noarchive">`，請搜尋引擎不要收錄；
- 頁尾的資料出處與「潛在曝險」聲明。

需要 Python 3.11 以上與 `markdown` 套件。
