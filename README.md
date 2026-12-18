# 土耳其環線 · 19 天旅行手帖

Miffy 配色的手機旅行手帖，將原始簡報重新排為可直接閱讀的每日交通、景點、美食與住宿資訊。

- 日期：9/24–10/12
- [網站](https://nibbles724bot.github.io/TravelTurkey)
- [原始簡報](https://docs.google.com/presentation/d/1R3rRgthyyVZKir0g0Ztm9C8AtsBktX26/edit)
- 純靜態 HTML/CSS/JavaScript，可直接開啟 `index.html`，不需要安裝套件。外部地圖與來源需要網路。

## 手機 app 版面

- 900px 以下一次只顯示一個畫面，底部分頁為首頁、行程、地圖、美食、準備；桌面維持側欄與連續長頁。
- 行程頁上方有 19 天日期條，美食與準備頁有城市／資料切換條。左右滑動內容可換到前後一天或前後一項，瀏覽器返回鍵也會回到前一個畫面。
- 旅途中「行程」分頁會直接打開當天。
- 可從瀏覽器「加入主畫面」，以獨立視窗開啟（仍需網路，沒有離線快取）。
- 每個城市有自己的顏色與貼紙：對照在 `scripts/build.py` 的 `REGIONS`，顏色在 `style.css`，圖案在 `assets/stickers.svg`。字型使用 Google Fonts 的 Chiron GoRound TC，載入失敗時改用系統圓體或黑體。

## 每日網址與預算

- 每天有易讀網址，例如第 7 天是 `#day-07`、預算頁是 `#budget`；舊的 `#slide-16` 連結仍可開啟，並會自動換成新網址。
- 預算頁（`budget.json`）列出每人台幣預估總額：機票、國內線、住宿、餐飲與其他交通依 2026/12/18 查到的行情估算，活動與車票沿用原稿價格，預設 2 人同行、同日匯率。人數與匯率可在頁面上改，只存在目前瀏覽器；更新行情時改 `budget.json` 的 `estimates` 與 `rates` 後重建。

## 景點照片

- 每個景點有一張 Wikimedia Commons 授權照片，資料在 `sight-photos.json`（以景點名稱對應），點縮圖可看大圖。作者與授權列在「資料來源」頁的「景點照片授權」。
- 照片直接由 Wikimedia 載入，需要網路；載入失敗時只隱藏照片，文字照常顯示。

## 閱讀與導覽

- 手機行程目錄使用日期與標題分行的面板，可直接跳到 19 天行程與城市、美食、交通資料。面板內可搜尋、按類型篩選；桌面側欄也有目錄入口，按 `M` 可直接打開。
- 交通方式、預估時間與班次說明分開顯示；正文維持 16px，另可在搜尋區放大文字。
- 景點、餐廳、住宿區域、沿途城市與交通起訖點提供 Google Maps 搜尋連結；不代表地址已核實或飯店已選定。
- 支援中英文地名、全形字元、常見簡體別名、重音忽略、多關鍵字、精確 Day／日期搜尋與命中標示。結果依相關度排序並提供摘要，可按行程、美食、交通準備分類；`/` 開啟搜尋，`Enter` 讀第一筆，`Esc` 關閉手機搜尋。
- `?q=` 與 `kind=` 可保存搜尋詞與分類；每日前後導覽與錨點網址可直接開啟。返回上一頁時會還原搜尋狀態。
- 行前清單、字級與最近閱讀位置保存在目前瀏覽器，不會跨裝置同步。
- 已依要求移除收藏、複製連結按鈕與所有原始投影片縮圖，只有右上角保留原始簡報入口。首頁兔子插畫保留。
- 旅行資訊保留原稿內容與資料年份，這次排版更新沒有重新查核班次、價格或入境規則。

## 更新與驗證

編輯 `slides.json` 或 `scripts/build.py` 後重建網站：

```sh
python3 scripts/build.py
python3 scripts/validate.py
node --test tests/guide-core.test.cjs
node --check app.js
```

本機預覽：

```sh
python3 -m http.server 8000
```

開啟 http://localhost:8000 。GitHub Pages 已設定從 `main` 根目錄自動部署。

`slides.json` 保留原稿擷取資料，`assets/slides/` 是先前版本的原稿圖像存檔，目前網站不再載入。本輪 [50 項優化](OPTIMIZATIONS-50.md) 附有對應變更；更早記錄見 [IMPROVEMENTS.md](IMPROVEMENTS.md)。
