"""
全国スキー場 託児所情報スキャナー
SURF&SNOW (https://surfsnow.jp/open/) の全スキー場一覧を巡回し、
託児所・託児室・一時預かりサービスが利用可能なスキー場を抽出して ski_nurseries.json に出力します。
また、提携・周辺託児所やハピスノー等で確認された詳細データもマージされます。
"""

import urllib.request
import json
import re
import time
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.stdout.reconfigure(encoding='utf-8')

USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

# 手動・ハピスノー等の詳細託児所データ
CUSTOM_RESORTS = {
    "r0030": {
        "id": "r0030",
        "name": "キロロスノーワールド",
        "prefecture": "北海道",
        "address": "北海道余市郡赤井川村字常盤650番地",
        "lat": 43.06800867,
        "lng": 140.9895272,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0030s.htm",
        "official_url": "https://www.kiroro.co.jp/",
        "nursery_name": "キッズルーム ゆきのぽっけ",
        "nursery_url": "https://yukinopokke.com/",
        "has_nursery": True,
        "nursery_info": "■キッズルーム ゆきのぽっけ（キロロリゾートから車で約5分）\n【プラン】全日プラン（おいしいランチ・おやつ付）、午前プラン、午後プラン、短時間預かり対応\n【料金】全日 11,400円〜\n【対象】乳幼児〜未就学児対応\n「久しぶりに思い切り滑りたい！」お父さん・お母さんをサポートする赤井川村の託児所です。"
    },
    "r0945": {
        "id": "r0945",
        "name": "ニセコHANAZONOリゾート",
        "prefecture": "北海道",
        "address": "北海道虻田郡倶知安町岩尾別328-36 HANAZONO 308",
        "lat": 42.8932231,
        "lng": 140.7023837,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0945s.htm",
        "official_url": "https://hanazononiseko.com/ja",
        "nursery_name": "ニセコキッズクラブ (Hanazonoデイケア)",
        "nursery_url": "https://www.nisekokidsclub.com/ja/niseko-daycare/",
        "has_nursery": True,
        "nursery_info": "■ニセコキッズクラブ（Hanazonoデイケア）\nニセコ花園308にあるインターナショナル託児所・デイケア。\n【営業時間】9:00〜16:30（要事前予約）\n【対象年齢】1歳〜4歳（英語・日本語対応、ランチ・おやつ付き）\nゲレンデ直結のHANAZONO 308施設内でお子様を預けてスキーや観光を楽しめます。"
    },
    "r0331": {
        "id": "r0331",
        "name": "ルスツリゾート",
        "prefecture": "北海道",
        "address": "北海道虻田郡留寿都村字泉川13",
        "lat": 42.75235849,
        "lng": 140.9036279,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0331s.htm",
        "official_url": "https://rusutsu.com/",
        "nursery_name": "ルスツリゾート保育園",
        "nursery_url": "https://rusutsu.com/nursery-school/",
        "has_nursery": True,
        "nursery_info": "■ルスツリゾート保育園（ゲレンデ直結）\n【対象年齢】1歳～未就学児\n【営業時間】8:30～18:30\n【料金】60分 2,000円（昼食代1,300円・おやつ代250円）\n来場客の一時保育としても利用可能な企業主導型保育園。ゲレンデ直結でお迎えも便利です。"
    },
    "r1025": {
        "id": "r1025",
        "name": "グランデコスノーリゾート",
        "prefecture": "福島県",
        "address": "福島県耶麻郡北塩原村大字桧原字荒砂沢山1082",
        "lat": 37.69366826,
        "lng": 140.1326848,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r1025s.htm",
        "official_url": "https://grandecoresort.co.jp/",
        "nursery_name": "グランデコ託児所",
        "nursery_url": "https://grandecoresort.co.jp/snow/hall_map/#modaal-nursery",
        "has_nursery": True,
        "nursery_info": "■グランデコ託児所（マウンテンセンター内）\n【対象年齢】2歳～6歳（完全予約制・定員最大5名）\n【営業時間】10:30～12:00 / 14:00～15:30\n【料金】90分 8,000円\n少人数定員制で手厚く安心。パパ・ママも安心して極上パウダーを満喫できます。"
    },
    "r0788": {
        "id": "r0788",
        "name": "石打丸山スキー場",
        "prefecture": "新潟県",
        "address": "新潟県南魚沼市石打1655",
        "lat": 36.9765447,
        "lng": 138.7943865,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0788s.htm",
        "official_url": "https://ishiuchi.or.jp/",
        "nursery_name": "スキッズ・キャンプ「ゆきあそびプラン」",
        "nursery_url": "https://ishiuchi.or.jp/winter/skids-camp/",
        "has_nursery": True,
        "nursery_info": "■スキッズ・キャンプ「ゆきあそびプラン」（託児的プログラム）\n【対象年齢】3歳～9歳\n【営業時間】10:00～12:00 / 13:30～15:30（1日ランチ付き 10:00～15:30）\n【料金】120分 4,000円 / 240分 8,000円 / 1日ランチ付 10,500円\n専任スタッフと一緒に雪遊びやそり遊びを楽しめる託児的預かりプランです。"
    },
    "r0016": {
        "id": "r0016",
        "name": "タングラムスキーサーカス",
        "prefecture": "長野県",
        "address": "長野県上水内郡信濃町古海",
        "lat": 36.85252692,
        "lng": 138.263259,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0016s.htm",
        "official_url": "https://www.tangram.jp/ski/",
        "nursery_name": "ホテルタングラム託児室",
        "nursery_url": "https://www.tangram.jp/ski/school/nursery.php",
        "has_nursery": True,
        "nursery_info": "■ホテルタングラム託児室（ホテルタングラム内）\n【対象年齢】生後3ヶ月～未就学児\n【営業時間】9:15～12:00 / 13:15～16:00\n【料金】［3ヶ月～1歳］半日 5,000円 / 1日 9,000円　［2歳～］半日 4,500円 / 1日 8,000円\n併設ホテル内にある清潔・快適な託児室。1対1のシッタープランも用意されています。"
    },
    "r0144": {
        "id": "r0144",
        "name": "つがいけマウンテンリゾート",
        "prefecture": "長野県",
        "address": "長野県北安曇郡小谷村栂池",
        "lat": 36.75078034,
        "lng": 137.8646388,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0144s.htm",
        "official_url": "https://www.tsugaike.gr.jp/",
        "nursery_name": "かねなるキッズセンター",
        "nursery_url": "https://www.tsugaike.gr.jp/snow/facility",
        "has_nursery": True,
        "nursery_info": "■かねなるキッズセンター（鐘の鳴る丘ゲレンデ隣接）\n【対象年齢】1歳半～未就学児\n【営業時間】9:00～12:00 / 13:00～16:00（水曜・祝日定休）\n【料金】半日 7,000円 / 1日 12,000円\n清潔な広々空間！預けると子供と付き添い保護者1名分のキッズパーク入場料が無料に！"
    },
    "r0105": {
        "id": "r0105",
        "name": "佐久スキーガーデン「パラダ」",
        "prefecture": "長野県",
        "address": "長野県佐久市上平尾2066-1",
        "lat": 36.27880125,
        "lng": 138.5120357,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0105s.htm",
        "official_url": "https://www.saku-parada.jp/",
        "nursery_name": "PARADA託児所",
        "nursery_url": "https://www.saku-parada.jp/ski/index.php#kids",
        "has_nursery": True,
        "nursery_info": "■PARADA託児所（北パラダ内）\n【対象年齢】2歳～6歳（定員最大10名）\n【営業時間】9:00～12:00 / 13:00～16:00（土日祝・年末年始）\n【料金】半日 4,500円 / 1日 8,000円（15分延長 1,000円）\n高速道路直結のアクセス抜群なパラダ。最大10名の安心預かりです。"
    },
    "r0019": {
        "id": "r0019",
        "name": "JAM福井勝山マウンテンリゾート",
        "prefecture": "福井県",
        "address": "福井県勝山市170-70",
        "lat": 36.07276649,
        "lng": 136.555802,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0019s.htm",
        "official_url": "https://jamresort.jp/",
        "nursery_name": "JAM PRO SKI SCHOOL「キッズスノークラス」",
        "nursery_url": "https://jamresort.jp/activity-white/school/#kids-snow-class",
        "has_nursery": True,
        "nursery_info": "■JAM PRO SKI SCHOOL「キッズスノークラス」（託児的プログラム）\n【対象年齢】3歳～未就学児\n【営業時間】9:00～10:30 / 13:30～15:00\n【料金】90分 5,000円\n西日本最大級のキッズパークで楽しく遊べる託児的雪遊びクラスです。"
    },
    "r0020": {
        "id": "r0020",
        "name": "舞子スノーリゾート",
        "prefecture": "新潟県",
        "address": "新潟県南魚沼市舞子2056-108",
        "lat": 36.98298396,
        "lng": 138.826311,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0020s.htm",
        "official_url": "https://www.maiko-resort.com/",
        "nursery_name": "キッズルーム（託児室）",
        "nursery_url": "https://www.maiko-resort.com/winter/family.html",
        "has_nursery": True,
        "nursery_info": "■キッズルーム（託児室）日帰りスキーセンター2F\n【対象年齢】2歳～6歳\n【営業時間】土日祝 8:00～16:00 / 平日 8:30～12:00, 13:00～16:00\n【料金】1時間 1,500円（予約優先）\nおもちゃやビデオ、おやつタイムもある快適な託児室です。"
    },
    "r0038": {
        "id": "r0038",
        "name": "草津温泉スキー場",
        "prefecture": "群馬県",
        "address": "群馬県吾妻郡草津町大字草津字白根国有林158林班",
        "lat": 36.62908731,
        "lng": 138.587596,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0038s.htm",
        "official_url": "https://www.932-onsen.com/",
        "nursery_name": "ゆきこんこはうす",
        "nursery_url": "https://www.932-onsen.com/green/shisetsu/",
        "has_nursery": True,
        "nursery_info": "■ゆきこんこはうす（天狗山チケットセンター2F）\n【対象年齢】2歳～未就学児\n【営業時間】10:00～12:00 / 13:00～15:00（土日祝・年末年始）\n【料金】60分 3,000円（ネットオンライン予約可）\n専属保育士がお子様をお預かり！利用特典としてキッズパーク入場無料サービスあり。"
    },
    "r0166": {
        "id": "r0166",
        "name": "軽井沢スノーパーク",
        "prefecture": "群馬県",
        "address": "群馬県吾妻郡長野原町北軽井沢2032-16",
        "lat": 36.42331238,
        "lng": 138.6267844,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0166s.htm",
        "official_url": "https://karuizawa-snowpark.com/",
        "nursery_name": "軽井沢スキースクール託児施設",
        "nursery_url": "https://karuizawa-snowpark.com/facility/#sec5",
        "has_nursery": True,
        "nursery_info": "■軽井沢スキー＆スノーボードスクール託児施設\n【対象年齢】2歳～5歳\n【営業時間】9:30～11:30 / 13:00～15:00\n【料金】60分 3,500円（要予約）\n暖房完備の清潔な専用ルームで専任スタッフがしっかりサポートします。"
    },
    "r0107": {
        "id": "r0107",
        "name": "ふじてんスノーリゾート",
        "prefecture": "山梨県",
        "address": "山梨県南都留郡鳴沢村字富士山8545-1",
        "lat": 35.44230878,
        "lng": 138.6884341,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0107s.htm",
        "official_url": "https://www.fujiten.net/",
        "nursery_name": "ふじてんキッズルーム",
        "nursery_url": "https://www.fujiten.net/slopeguide/facility/",
        "has_nursery": True,
        "nursery_info": "■ふじてんキッズルーム（センターハウス内）\n【対象年齢】生後2ヶ月～小学生（乳幼児から対応！）\n【営業時間】9:00～12:00 / 13:00～16:00\n【料金】60分 1,700円〜 / 半日（180分）4,300円〜（Web予約で割引あり）\n生後2ヶ月から預けられる希少な託児所。1時間単位で使い勝手抜群です。"
    },
    "r0041": {
        "id": "r0041",
        "name": "エイブル白馬五竜",
        "prefecture": "長野県",
        "address": "長野県北安曇郡白馬村神城",
        "lat": 36.66296585,
        "lng": 137.8364821,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0041s.htm",
        "official_url": "https://www.hakubagoryu.jp/",
        "nursery_name": "いいもり託児所 / エスカル託児所",
        "nursery_url": "https://www.hakubagoryu.jp/facilities/kids/daycare-centre/",
        "has_nursery": True,
        "nursery_info": "■いいもり託児所（いいもりベースセンター内） / エスカル託児所（エスカルプラザ3F）\n【対象年齢】1歳～未就学児\n【営業時間】9:00～12:00 / 13:00～16:00\n【料金】半日 6,000円 / 1日 12,000円（要予約）\n1日利用でお預かりの場合、レストランランチ席キープサービスあり！"
    },
    "r0028": {
        "id": "r0028",
        "name": "野沢温泉スキー場",
        "prefecture": "長野県",
        "address": "長野県下高井郡野沢温泉村7653",
        "lat": 36.92007179,
        "lng": 138.4520296,
        "surfsnow_url": "https://surfsnow.jp/guide/htm/r0028s.htm",
        "official_url": "https://nozawaski.com/",
        "nursery_name": "託児所 ゆ～みん",
        "nursery_url": "https://nozawaski.com/winter/facilities/takuji/",
        "has_nursery": True,
        "nursery_info": "■託児所 ゆ～みん（日影インフォメーション2F）\n【対象年齢】1歳～6歳（未就学児）\n【営業時間】8:30～12:00 / 13:00～16:15\n【料金】60分 2,000円 / 半日 4,000円 / 1日 7,000円\n保育士資格を持つスタッフが常駐！定員上限あり・事前予約制で安心です。"
    }
}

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

    # 否定文判定
    negative_pattern = r'託児(?:所|室|サービス)?(?:では|は)?(?:ありません|ございません|なし)'

    snippets = []
    has_nursery = False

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

    if kp_html:
        for img in re.findall(r'<img[^>]+src=["\'][^"\']*takuji(?:\_off)?\.gif["\'][^>]*>', kp_html):
            if 'takuji_off.gif' not in img:
                has_nursery = True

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
                
    # カスタムリゾート（提携託児所、Hapisnow情報）をマージ
    resort_dict = {r['id']: r for r in results}
    for cid, cdata in CUSTOM_RESORTS.items():
        resort_dict[cid] = cdata

    final_results = list(resort_dict.values())
    final_results.sort(key=lambda x: (x.get("prefecture") or "", x.get("name") or ""))

    elapsed = time.time() - start_time
    print(f"\nスキャン完了！ 所要時間: {elapsed:.1f}秒")
    print(f"託児所のあるスキー場: 計 {len(final_results)} 箇所")

    output_path = "ski_nurseries.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(final_results, f, ensure_ascii=False, indent=2)
    print(f"データを {output_path} に保存しました。")

if __name__ == "__main__":
    main()
