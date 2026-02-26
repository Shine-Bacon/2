# 503 小隊 — 班級管理系統

## 📁 檔案結構

```
503app/
├── app.py              ← Flask 後端（API + 資料庫）
├── 503squad.db         ← SQLite 資料庫（自動建立）
├── 啟動系統.bat        ← Windows 啟動
├── 啟動系統.sh         ← Mac / Linux 啟動
├── README.md
└── static/
    └── index.html      ← 網頁前端
```

## 🚀 使用方式

### Windows
直接雙擊 `啟動系統.bat`

### Mac / Linux
```bash
chmod +x 啟動系統.sh
./啟動系統.sh
```

### 手動啟動
```bash
pip install flask
python app.py
```

然後開啟瀏覽器：**http://localhost:5503**

---

## 🗄️ 資料庫結構（503squad.db）

| 資料表 | 說明 |
|--------|------|
| `members` | 24 位同學資料 |
| `scores` | 每位同學的分數 |
| `score_log` | 加分/扣分紀錄（含時間） |
| `homeworks` | 作業清單 |
| `officers` | 班級幹部 |
| `draw_history` | 抽籤紀錄 |

可用 **DB Browser for SQLite** 直接開啟 `503squad.db` 查看。

## ✅ 系統需求
- Python 3.8+
- Flask（`pip install flask`）
- 任何現代瀏覽器

---
© 2025 503 小隊
