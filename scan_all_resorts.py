"""
全国スキー場 託児所情報スキャナー
SURF&SNOW (https://surfsnow.jp/open/) の全スキー場一覧を巡回し、
託児所・託児室・一時預かりサービスが利用可能なスキー場を抽出して ski_nurseries.json に出力します。
"""

import urllib.request
import json
import re
import time
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.stdout.reconfigure(encoding='utf-8')

USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

def get_resort_list():
    url = "https://surfsnow.jp/open/"
    req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        html = resp.read().decode('utf-8', errors='ignore')
    
    scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL)
    for s in scripts:
        try:
            data = json.loads(s)
            if data.get("@type") == "ItemList" and "itemListElement" in data:
                return data["itemListElement"]
        except:
            pass
    return []

def fetch_url(url, retries=2, delay=0.5):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.read().decode('utf-8', errors='ignore')
        except Exception:
            if i < retries - 1:
                time.sleep(delay)
    return ""

def clean_html_text(raw_html):
    text = re.sub(r'<(?:br|p|div|li|tr|th|td)[^>]*>', '\n', raw_html, flags=re.I)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'height="\d+"', '', text)
    text = re.sub(r'width="\d+"', '', text)
    text = re.sub(r'alt=""', '', text)
    text = re.sub(r'class="[^"]+"', '', text)
    text = re.sub(r'[=\"]', ' ', text)
    lines = [line.strip() for line in text.split('\n')]
    lines = [line for line in lines if line and not line.startswith('---')]
    
    seen = set()
    dedup = []
    for l in lines:
        if l not in seen and len(l) > 2:
            seen.add(l)
            dedup.append(l)
    return '\n'.join(dedup)

def process_resort(item):
    name = item.get("name", "").strip()
    rel_url = item.get("url", "")
    m = re.search(r'(r\d{4})s\.htm', rel_url)
    if not m:
        return None
    code = m.group(1)
    
    s_url = f"https://surfsnow.jp/guide/htm/{code}s.htm"
    fa_url = f"https://surfsnow.jp/guide/htm/{code}fa.htm"
    kp_url = f"https://surfsnow.jp/guide/htm/{code}kp.htm"
    
    s_html = fetch_url(s_url)
    if not s_html:
        return None
        
    res = {
        "id": code,
        "name": name,
        "prefecture": "",
        "address": "",
        "lat": None,
        "lng": None,
        "surfsnow_url": s_url,
        "has_nursery": False,
        "nursery_info": "",
        "official_url": ""
    }
    
    # 緯度・経度・住所 (JSON-LD)
    for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s_html, re.DOTALL):
        try:
            jd = json.loads(s)
            if jd.get("@type") == "SkiResort":
                geo = jd.get("geo", {})
                addr = jd.get("address", {})
                res["prefecture"] = addr.get("addressRegion", "").strip()
                locality = addr.get("addressLocality", "").strip()
                res["address"] = f"{res['prefecture']}{locality}"
                if geo.get("latitude") and geo.get("longitude"):
                    try:
                        res["lat"] = float(geo.get("latitude"))
                        res["lng"] = float(geo.get("longitude"))
                    except:
                        pass
                break
        except:
            pass

    # 公式サイトリンク
    official_match = re.search(r'<a[^>]+href=["\'](https?://[^"\']+)["\'][^>]*>(?:公式サイト|公式HP|ホームページ|公式Web)</a>', s_html, re.I)
    if official_match:
        res["official_url"] = official_match.group(1)

    time.sleep(0.08)
    fa_html = fetch_url(fa_url)
    time.sleep(0.08)
    kp_html = fetch_url(kp_url)

    # 否定文判定（託児サービスなし・託児所はありません 等）
    negative_pattern = r'託児(?:所|室|サービス)?(?:では|は)?(?:ありません|ございません|なし)'

    snippets = []
    has_nursery = False

    # 施設ページ (fa.htm)
    if fa_html:
        for img in re.findall(r'<img[^>]+src=["\'][^"\']*takuji(?:\_off)?\.gif["\'][^>]*>', fa_html):
            if 'takuji_off.gif' not in img:
                has_nursery = True
                
        if '託児' in fa_html:
            for match in re.finditer(r'託児(?:所|室|サービス)?', fa_html):
                st = max(0, match.start() - 100)
                en = min(len(fa_html), match.end() + 300)
                raw = fa_html[st:en]
                if re.search(negative_pattern, raw):
                    continue
                snip = clean_html_text(raw)
                if snip and snip not in snippets:
                    snippets.append(snip)
                    has_nursery = True
                    
        if re.search(r'(?:一時保育|保育園|ベビーシッター).*?(?:預か|預け)', fa_html):
            for match in re.finditer(r'(?:一時保育|保育園|ベビーシッター)', fa_html):
                st = max(0, match.start() - 100)
                en = min(len(fa_html), match.end() + 300)
                snip = clean_html_text(fa_html[st:en])
                if snip and snip not in snippets:
                    snippets.append(snip)
                    has_nursery = True

    # キッズパークページ (kp.htm) - takuji.gif アイコン判定
    if kp_html:
        for img in re.findall(r'<img[^>]+src=["\'][^"\']*takuji(?:\_off)?\.gif["\'][^>]*>', kp_html):
            if 'takuji_off.gif' not in img:
                has_nursery = True

    # トップページ (s.htm)
    if '託児' in s_html:
        for match in re.finditer(r'託児(?:所|室|サービス)?', s_html):
            st = max(0, match.start() - 80)
            en = min(len(s_html), match.end() + 250)
            raw = s_html[st:en]
            if re.search(negative_pattern, raw):
                continue
            snip = clean_html_text(raw)
            if snip and snip not in snippets:
                snippets.append(snip)
                has_nursery = True

    if has_nursery:
        res["has_nursery"] = True
        combined = "\n".join(snippets).strip()
        # 否定文が含まれていないか最終フィルタ
        if any(neg in combined for neg in ["託児サービスございません", "託児所はありません", "託児所ではありません", "託児所はございません", "託児はございません", "託児はありません"]):
            return None
            
        if combined:
            res["nursery_info"] = combined[:800]
        else:
            res["nursery_info"] = "託児所・キッズルーム預かり対応施設あり（SURF&SNOW施設案内より）"
        return res
        
    return None

def main():
    print("SURF&SNOW オープン情報 (https://surfsnow.jp/open/) からスキー場一覧を取得中...")
    resorts = get_resort_list()
    total = len(resorts)
    print(f"取得スキー場総数: {total} 箇所\nスキャンを開始します...")
    
    results = []
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(process_resort, item): item for item in resorts}
        completed = 0
        for future in as_completed(futures):
            completed += 1
            item = futures[future]
            try:
                data = future.result()
                if data and data.get("has_nursery"):
                    results.append(data)
                    print(f"[{completed:3d}/{total}] ★ 託児所あり: {data['name']} ({data['prefecture']})")
                else:
                    if completed % 30 == 0:
                        print(f"[{completed:3d}/{total}] スキャン進行中... (現在検出数: {len(results)})")
            except Exception:
                pass
                
    elapsed = time.time() - start_time
    print(f"\nスキャン完了！ 所要時間: {elapsed:.1f}秒")
    print(f"託児所のあるスキー場: 計 {len(results)} 箇所")
    
    results.sort(key=lambda x: (x.get("prefecture") or "", x.get("name") or ""))
    
    output_path = "ski_nurseries.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"データを {output_path} に保存しました。")

if __name__ == "__main__":
    main()
