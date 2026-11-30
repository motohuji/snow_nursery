# 全国スキー場 託児所マップ (Ski Resort Nursery Map)

全国のスキー場の中から、**託児所・託児室・一時預かりサービス**が利用できるスキー場を地図上にまとめて探せるWebサイトです。

- **データ元**: [SURF&SNOW オープン情報](https://surfsnow.jp/open/)（全376箇所のゲレンデを自動スキャン）
- **地図ライブラリ**: Leaflet.js + OpenStreetMap（APIキー不要・完全無料）
- **ホスティング**: Render Static Site（完全無料・スリープなし）

---

## 📁 ディレクトリ構成

```text
snow_nursery/
├── index.html            # メインHTML（地図・サイドバーUI）
├── style.css             # デザイン・レスポンシブスタイル
├── app.js                # 地図描画・ピン配置・検索フィルタ制御
├── ski_nurseries.json    # 託児所スキー場データ（緯度経度・託児詳細付き）
├── scan_all_resorts.py   # SURF&SNOWから最新データを再収集するPythonスクリプト
└── README.md             # 本説明書
```

---

## 🚀 ローカルでの動作確認方法

Pythonの簡易Webサーバーを立ち上げるだけでブラウザから確認できます。

```bash
# ターミナルで実行
python -m http.server 8080
```

ブラウザで [http://localhost:8080/](http://localhost:8080/) を開いてください。

---

## 🌐 Render へのデプロイ手順

本サイトはサーバーサイド処理不要の静的Webサイト（Static Site）として構築されているため、**Renderの無料枠（Static Site）** で常時高速・スリープなしで公開できます。

### Step 1: GitHub にリポジトリを作成してプッシュ

```bash
git init
git add index.html style.css app.js ski_nurseries.json scan_all_resorts.py README.md
git commit -m "Initial commit: Ski nursery map"

# GitHubで作成したリポジトリURLを紐付けてプッシュ
git remote add origin https://github.com/<あなたのユーザー名>/snow_nursery.git
git branch -M main
git push -u origin main
```

### Step 2: Render で Static Site を作成

1. [Render.com](https://render.com/) にログインします。
2. ダッシュボード右上の **「New +」** → **「Static Site」** を選択します。
3. 先ほどプッシュした GitHub リポジトリ（`snow_nursery`）を選択・連携します。
4. 設定画面で以下を入力します：
   - **Name**: お好みのサイト名（例: `ski-nursery-map`）
   - **Branch**: `main`
   - **Build Command**: （空欄のままでOK）
   - **Publish Directory**: `.` （ドット / カレントディレクトリ）
5. **「Create Static Site」** ボタンをクリックします。

数秒〜数十秒でビルドが完了し、`https://ski-nursery-map.onrender.com` のような専用URLが発行され、全世界に即時公開されます！

---

## 🔄 データの定期更新（シーズンごとの再スキャン）

スキー場の託児所情報や営業状況が更新された際は、スクリプトを1回実行するだけで最新の `ski_nurseries.json` が生成されます。

```bash
python scan_all_resorts.py
```

生成された `ski_nurseries.json` を `git commit & git push` すれば、Renderが自動検知してWebサイトも数秒で最新情報に更新されます。
