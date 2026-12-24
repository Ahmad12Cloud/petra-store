#!/usr/bin/env python3
"""Petra Power product pages + sitemap.

Builds /p/<CODE>/index.html for every active product: a real, readable page
(name, price, sizes, full description, photos, WhatsApp order buttons) that
Google can index, with Product structured data.  Also writes /sitemap.xml.
WhatsApp/Facebook previews keep working through the og: tags.
Run by .github/workflows/links.yml (hourly + manual).
"""
import hashlib, html, json, os, re, shutil, subprocess, sys, urllib.parse, urllib.request
from datetime import datetime, timezone

SB_URL = "https://akkshuvvgjqkattbxvvk.supabase.co"
SB_KEY = os.environ.get("SB_ANON_KEY", "").strip()
STORE = "https://petrapowerstore.com/shop/"
SITE = "https://petrapowerstore.com"
BRAND = "Petra Power Energy"
EMAIL = "info@petrapowerstore.com"  # V292: public company email (forwards to petrapowerstore@gmail.com)
MAIL_LINK = '<a class="ml" href="mailto:%s" dir="ltr">✉️ %s</a>' % (EMAIL, EMAIL)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = SITE + "/icon-512.png"
OG_IMG = SITE + "/img/og-petra-power.jpg"  # share-preview image (owner chose his official logo scene, Dec 2026)
DEFAULT_CONTACTS = [{"name": "فرع لبنان", "phone": "+961 76 685 783", "where": {"elec": True}},
                    {"name": "فرع سوريا", "phone": "+963 957 320 372", "where": {"elec": True}}]


def get(url, headers=None, method="GET"):
    req = urllib.request.Request(url, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read()


def sb(path):
    _, b = get(SB_URL + "/rest/v1/" + path, {"apikey": SB_KEY, "Authorization": "Bearer " + SB_KEY})
    return json.loads(b)


def products():
    if not SB_KEY:
        sys.exit("SB_ANON_KEY missing")
    out, off = [], 0
    while True:
        rows = sb("products?select=code,name_ar,name_en,description_ar,description_en,images,active,price,"
                  "category_name,updated_at,extra->priceMax,extra->sizes,extra->sizePrices,extra->sizeLabel,"
                  "extra->department,extra->code2,extra->soldOut,currency,id,barcode,model,created_at&active=eq.true&order=code.asc&limit=1000&offset=%d" % off)
        out += rows
        if len(rows) < 1000:
            return out
        off += 1000


GROUPS_DEFAULT = [
    ("القواطع", ["قواطع صغيرة MCB – AC", "قواطع صغيرة MCB – DC", "قواطع صناعية MCCB – DC", "قواطع ذكية Smart MCB – AC / DC"]),
    ("الكونتاكتورات", ["كونتاكتور مودولار (Contactor)", "كونتاكتورات تحكّم · صناعي"]),
    ("الحمايات والتحكّم", ["ريليه حماية 3 فاز – مع نيوترال · بدون نيوترال", "بروتكشن 3 فاز · سنجل فاز – حماية فولتاج", "تايمرات – ريليه وقت", "حساسات ضوئية (فوتوسيل)"]),
    ("مفاتيح التحويل والعزل", ["ATS تلقائي / يدوي", "أيزوليتر DC (مفاتيح عزل)"]),
    ("القياس والعدادات", ["أجهزة القياس والفحص – أفوميتر · كلامب ميتر", "عدادات تابلو – فولتميتر · أمبيرميتر · ملتيميتر"]),
    ("الفيوزات", ["بورد فيوز 1000V_DC", "بورد فيوز AC", "فيوزات DC"]),
    ("الكوسات والأدوات", ["كوسات وأطراف كابلات – أنبوبي بلاستيك · نحاس · ألمنيوم", "كبّاسات وأدوات تركيب – MC4 · كوسات أنبوبي · مشكّل"]),
    ("المكيفات", ["مكيفات (Air Conditioners)", "مكيفات ميديا (Midea)", "مكيفات فيليبس (Philips)", "مكيفات إل جي (LG)", "مكيفات تي سي إل (TCL)", "مكيفات سامسونج (Samsung)"]),
]


COVERS = {}  # V241: main-section name -> cover image the owner picked


REVIEWS = {}  # V244: product code -> published customer reviews (newest first)


def reviews():
    REVIEWS.clear()
    try:
        rows = sb("product_reviews?select=product_code,name,rating,body,reply,created_at&status=eq.published&order=created_at.desc&limit=10000")
    except Exception as e:  # the store must still build if reviews can't be read
        print("reviews: skipped (%s)" % e)
        return
    for r in rows:
        if isinstance(r, dict) and r.get("product_code") and 1 <= int(r.get("rating") or 0) <= 5:
            REVIEWS.setdefault(r["product_code"].strip(), []).append(r)


def reviews_html(code, rv):
    """Visible review block. Shows every published review, so the numbers match the structured data exactly."""
    star = lambda n: "★" * n + '<i>%s</i>' % ("★" * (5 - n))
    h = '<section class="rv" id="reviews"><h2>⭐ تقييمات الزباين</h2>'
    if rv:
        n = len(rv)
        avg = sum(int(r["rating"]) for r in rv) / n
        cnt = {k: sum(1 for r in rv if int(r["rating"]) == k) for k in range(1, 6)}
        h += '<div class="rsum"><div class="rbig"><b>%.1f</b><span class="st">%s</span><small>من %d تقييم</small></div><div class="rbars">%s</div></div>' % (
            avg, star(int(round(avg))), n,
            "".join('<div class="rb"><span>%d</span><div><i style="width:%d%%"></i></div><em>%d</em></div>' % (k, round(cnt[k] * 100 / n), cnt[k]) for k in (5, 4, 3, 2, 1)))
    else:
        h += '<p class="rnone">ما في تقييمات لهالمنتج بعد. كون أول واحد بيقيّمه!</p>'
    h += '<button type="button" class="rwrite" onclick="peRv()">⭐ اكتب تقييمك</button>'
    h += ('<form class="rform" id="rform" hidden onsubmit="return peRvSend(event)"><div class="rpick" id="rpick">%s</div>'
          '<label>اسمك<input id="rname" maxlength="40" required minlength="2" autocomplete="name"></label>'
          '<label>رأيك بالمنتج *<textarea id="rbody" maxlength="1000" required minlength="5" rows="4" placeholder="الجودة، التركيب، السعر، التوصيل…"></textarea></label>'
          '<p class="rnote">✓ تقييمك بينشر بعد مراجعة سريعة من فريق بترا باور</p><button type="submit" class="rwrite">إرسال التقييم</button><p class="rmsg" id="rmsg"></p></form>') % (
        "".join('<button type="button" onclick="peRvStar(%d)">★</button>' % k for k in range(1, 6)))
    for r in rv:
        h += '<div class="ri"><div class="rh"><b>%s</b><small>%s</small></div><span class="st">%s</span><p>%s</p>%s</div>' % (
            html.escape(clean(r.get("name") or "", 40)), html.escape((r.get("created_at") or "")[:10]), star(int(r["rating"])),
            html.escape((r.get("body") or "").strip()[:1000]),
            ('<div class="rrep"><b>↩︎ ردّ بترا باور</b>%s</div>' % html.escape((r.get("reply") or "").strip()[:1000])) if (r.get("reply") or "").strip() else "")
    h += ('<script>var peS=0;function peRv(){var f=document.getElementById("rform");f.hidden=false;f.scrollIntoView({behavior:"smooth",block:"center"});}'
          'function peRvStar(k){peS=k;var b=document.querySelectorAll("#rpick button");for(var i=0;i<b.length;i++)b[i].className=i<k?"on":"";}'
          'function peRvSend(e){e.preventDefault();var m=document.getElementById("rmsg");if(!peS){m.textContent="اختار عدد النجوم أول";return false;}'
          'var n=document.getElementById("rname").value.trim(),t=document.getElementById("rbody").value.trim();m.textContent="⏳";'
          'fetch(%s+"/rest/v1/product_reviews",{method:"POST",headers:{apikey:%s,Authorization:"Bearer "+%s,"Content-Type":"application/json",Prefer:"return=minimal"},'
          'body:JSON.stringify({product_code:%s,name:n,rating:peS,body:t})}).then(function(r){if(!r.ok)throw 0;'
          'document.getElementById("rform").innerHTML="<p class=rnote>✅ شكراً! وصلنا تقييمك، وبينشر بعد مراجعة سريعة.</p>";})'
          '.catch(function(){m.textContent="ما انبعت التقييم، جرّب كمان مرة";});return false;}</script>') % (
        json.dumps(SB_URL), json.dumps(SB_KEY), json.dumps(SB_KEY), json.dumps(code))
    return h + "</section>"

def groups():
    """Main sections as the owner arranged them in the store (V232), else the default."""
    try:
        rows = sb("store_settings?select=g:data->pp232Groups&id=eq.1")
        g = rows[0].get("g") if rows else None
        if isinstance(g, list) and g:
            COVERS.clear()
            COVERS.update({(x.get("name") or ""): x["cover"] for x in g if isinstance(x, dict) and isinstance(x.get("cover"), str) and x["cover"].startswith("https://")})
            return [(x.get("name") or "", [c for c in (x.get("cats") or []) if isinstance(c, str)]) for x in g if isinstance(x, dict)]
    except Exception as e:
        print("groups fallback:", e)
    return GROUPS_DEFAULT


HOME_DEFAULT = {"title": "Petra Power Energy", "line2": "معدات كهربائية وطاقة شمسية",
                "desc": "قواطع، كونتاكتورات، ATS، حمايات وأجهزة قياس — أسعار واضحة وطلب مباشر عبر واتساب.",
                "btn": "🛒 تصفّح المتجر", "color": "#1b1b1b", "size": "s",
                "slides": [{"img": "/img/home-1.webp", "alt": "من نحن – لا نبيعك مجرد جهاز… نساعدك على بناء نظام يعمل بكفاءة ويحمي استثمارك – Petra Power Energy"}]}


def home_cfg():
    """owner-edited home hero (store_settings.data.pp250Home); every value is checked before use"""
    cfg = dict(HOME_DEFAULT)
    try:
        rows = sb("store_settings?select=h:data->pp250Home&id=eq.1")
        h = rows[0].get("h") if rows else None
    except Exception as e:
        print("home fallback:", e)
        h = None
    if isinstance(h, dict):
        for k, n in (("title", 80), ("line2", 120), ("desc", 300), ("btn", 40)):
            v = h.get(k)
            if isinstance(v, str) and v.strip():
                cfg[k] = v.strip()[:n]
        if isinstance(h.get("color"), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", h["color"]):
            cfg["color"] = h["color"]
        if h.get("size") in ("s", "m", "l"):
            cfg["size"] = h["size"]
        sl = []
        for x in h.get("slides") or []:
            if not isinstance(x, dict):
                continue
            u = str(x.get("img") or "")
            if u.startswith(SB_URL + "/storage/v1/object/public/") or re.fullmatch(r"/img/[\w.-]+\.(webp|jpg|png)", u):
                sl.append({"img": u, "alt": str(x.get("alt") or "")[:150]})
        if isinstance(h.get("slides"), list):
            cfg["slides"] = sl[:6]
    return cfg


def contacts():
    try:
        rows = sb("store_settings?select=c:data->pp210Contacts&id=eq.1")
        c = rows[0].get("c") if rows else None
        if isinstance(c, list) and c:
            return c
    except Exception as e:
        print("contacts fallback:", e)
    return DEFAULT_CONTACTS


def clean(t, n):
    t = re.sub(r"<[^>]+>", " ", t or "")
    t = re.sub(r"\s+", " ", t).strip()
    return (t[: n - 1] + "…") if len(t) > n else t


def no_flags(t):
    # regional-indicator flag emoji (the phone 🇸🇾 is the old flag) are dropped
    return re.sub(r"[\U0001F1E6-\U0001F1FF]", "", t or "").strip()


_thumb = {}


def thumb_or_full(full):
    if full in _thumb:
        return _thumb[full]
    res = full
    if "/storage/v1/object/public/product-images/" in full:
        try:
            st, _ = get(full + ".t.webp", method="HEAD")
            if st == 200:
                res = full + ".t.webp"
        except Exception:
            pass
    _thumb[full] = res
    return res


def imgs_of(p):
    return [x for x in (p.get("images") or []) if isinstance(x, str) and x.startswith("https://")]


def complete(p):
    """Only finished products go to Google: a real description and at least one photo.
    Unfinished ones still get a page (store links keep working) but it is noindex and stays out of the sitemap / home."""
    return len(re.sub(r"\s+", " ", p.get("description_ar") or "").strip()) >= 40 and bool(imgs_of(p))


def money(v):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return ""
    if n <= 0:
        return ""
    return ("%.2f" % n) if round(n * 100) % 100 else ("%d" % round(n))


def is_ac(p):
    if (p.get("department") or "") == "ac" or (p.get("code") or "").upper().startswith("MK-"):
        return True
    cat = p.get("category_name") or ""
    return "مكيف" in cat or "المكيفات" in cat


def desc_html(t):
    out, ul = [], []

    def flush():
        if ul:
            out.append("<ul>" + "".join("<li>%s</li>" % x for x in ul) + "</ul>")
            ul.clear()
    for raw in (t or "").split("\n"):
        line = raw.strip()
        if not line:
            flush()
            continue
        if line.startswith("- "):
            ul.append(html.escape(line[2:]))
            continue
        flush()
        if line.endswith(":") and len(line) < 60:
            out.append("<h3>%s</h3>" % html.escape(line[:-1]))
        else:
            out.append("<p>%s</p>" % html.escape(line))
    flush()
    return "\n".join(out)


def brand_of(p):
    m = re.search(r"\(Brand\)\s*:\s*([^\n]+)", p.get("description_ar") or "") or \
        re.search(r"Brand:\s*([^\n]+)", p.get("description_en") or "")
    return m.group(1).strip() if m else ""


CSS = """*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Tahoma,Arial,sans-serif;background:#f6f2e8;color:#1b1b1b;line-height:1.7}
a{color:inherit}.top{background:#000;display:flex;align-items:center;justify-content:space-between;padding:10px 14px;position:sticky;top:0;z-index:2}
.brand{display:flex;align-items:center;gap:8px;text-decoration:none}.brand img{width:43px;height:43px}
.bl{display:flex;flex-direction:column;align-items:center;font-family:Arial,sans-serif;font-weight:800;color:#d4af37;text-transform:uppercase;line-height:1.15}
.bl .l1{font-size:16px}.bl .l2{font-size:12px}
.all{background:linear-gradient(#ffd34d,#f29a10);color:#141414;font-weight:800;text-decoration:none;border-radius:12px;padding:7px 12px;font-size:14px}
.wrap{max-width:760px;margin:0 auto;padding:12px}.card{background:#fff;border-radius:20px;overflow:hidden;box-shadow:0 4px 14px rgba(0,0,0,.08)}
.hero{width:100%;height:auto;aspect-ratio:1/1;object-fit:contain;background:#fff;display:block}
.in{padding:14px 16px}h1{font-size:22px;line-height:1.4;margin:0 0 4px}.en{direction:ltr;text-align:left;color:#666;font-size:14px;margin:0 0 6px}
.price{color:#e07b00;font-size:30px;font-weight:800;direction:ltr;unicode-bidi:isolate;display:inline-block}.ask{color:#555;font-size:18px;font-weight:700}
.contact{margin:12px 0 6px;text-align:center}.contact .lb{display:block;font-size:13px;color:#777;margin-bottom:6px}
.warow{display:flex;justify-content:center;gap:8px;flex-wrap:nowrap}
.wa{display:inline-flex;align-items:center;gap:5px;background:#f0f9f3;border:1px solid #d6eedf;border-radius:20px;padding:5px 12px;font-size:14px;font-weight:700;color:#2c6b45;text-decoration:none;white-space:nowrap}
.more{text-align:center;margin:8px 0 12px}.go{display:inline-flex;align-items:center;gap:6px;background:#fff8e6;border:1px solid #efd9a0;border-radius:22px;padding:7px 16px;font-size:14px;font-weight:700;color:#6b4e00;text-decoration:none}
table{border-collapse:collapse;width:100%;margin:8px 0;font-size:15px}td,th{border:1px solid #eee;padding:6px 8px;text-align:center}th{background:#faf6ea}
.d h3{font-size:17px;margin:16px 0 4px;color:#7a5a00}.d p{margin:6px 0}.d ul{margin:4px 0;padding-inline-start:20px}
.gal{display:flex;gap:8px;overflow-x:auto;padding:4px 0}.gal img{height:150px;width:auto;border-radius:12px;background:#fff;border:1px solid #eee}
details{margin-top:14px;background:#faf6ea;border-radius:12px;padding:8px 12px}summary{font-weight:800;cursor:pointer}
details .d{direction:ltr;text-align:left}.rel{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.rel a{background:#fff;border-radius:14px;text-decoration:none;padding:8px;font-size:13px;font-weight:700;box-shadow:0 2px 8px rgba(0,0,0,.06)}
.rel img{width:100%;height:auto;aspect-ratio:1/1;object-fit:contain;border-radius:10px}h2{font-size:18px;margin:20px 0 8px}
.pol{margin:4px 0 12px;border:1px solid #eadcbc;background:#fffaf0;border-radius:12px}.pol summary{display:flex;justify-content:space-between;align-items:center;padding:11px 14px;font-weight:700;cursor:pointer;list-style:none}.pol summary::-webkit-details-marker{display:none}.pol summary span{color:#b85f00;font-size:14px}.pol .in2{padding:0 14px 12px}.pol .r{display:flex;justify-content:space-between;gap:10px;padding:5px 0;font-weight:700}.pol .r b{color:#b85f00;white-space:nowrap}.pol .n{direction:ltr;unicode-bidi:isolate}.pol .s{font-size:13.5px;color:#7d6b48;margin:2px 0 6px}.pol .t{font-weight:800;margin-top:6px}.pol .hr{border-top:1px dashed #ecd9ad;margin:6px 0}
.codes{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 2px}.codes span{border-radius:10px;padding:4px 11px;font-size:14px;font-weight:800}.codes .c1{background:#111;color:#f5c23e}.codes .c2{background:#fff4d6;color:#7a5200;border:1px solid #f0c96a;font-weight:700}.codes b{direction:ltr;unicode-bidi:isolate;display:inline-block}
.na{display:inline-block;background:#eee;color:#555;border-radius:20px;padding:4px 14px;font-weight:800;margin:6px 0}.note{background:#fff8e6;border:1px solid #efd9a0;border-radius:12px;padding:9px 12px;font-weight:700;margin-bottom:10px}
.cat{display:inline-block;background:#fff3cd;border-radius:20px;padding:2px 12px;font-size:13px;margin-bottom:6px;text-decoration:none}
footer{text-align:center;color:#777;font-size:13px;padding:22px 10px}
.rv{background:#fff;border-radius:20px;box-shadow:0 4px 14px rgba(0,0,0,.08);padding:14px 16px;margin-top:14px}.rv h2{font-size:19px;margin:0 0 10px}
.rsum{display:flex;gap:14px;align-items:center}.rbig{text-align:center;min-width:92px}.rbig b{font-size:36px;line-height:1;display:block;direction:ltr}.rbig small{font-size:12px;color:#777;display:block}
.st{color:#f2a900;font-size:16px;letter-spacing:1px}.st i{color:#ddd;font-style:normal}
.rbars{flex:1}.rb{display:flex;align-items:center;gap:6px;font-size:12px;color:#555}.rb span{width:12px;text-align:center}.rb div{flex:1;height:7px;background:#eee;border-radius:4px;overflow:hidden}.rb div i{display:block;height:100%;background:#f2a900}.rb em{font-style:normal;width:18px;text-align:left}
.rnone{color:#777;margin:4px 0}.rwrite{display:block;width:100%;margin:12px 0 4px;border:0;background:linear-gradient(#ffd34d,#f29a10);border-radius:12px;padding:10px;font-weight:800;font-size:15px;color:#141414;cursor:pointer;font-family:inherit}
.rform label{display:block;font-size:13px;font-weight:700;color:#444;margin:9px 0 0}.rform input,.rform textarea{display:block;width:100%;margin-top:4px;border:1.5px solid #e3d7b5;border-radius:12px;padding:10px 12px;font:inherit;font-size:15px;background:#fffdf8}
.rpick{display:flex;justify-content:center;gap:4px;direction:ltr}.rpick button{border:0;background:none;font-size:38px;line-height:1;color:#ddd;cursor:pointer;padding:0 2px}.rpick button.on{color:#f2a900}
.rnote{font-size:12px;color:#0a6a2e;background:#f3fbf5;border-radius:10px;padding:7px 9px;margin:9px 0 0}.rmsg{font-size:13px;color:#c0262f;margin:4px 0 0}
.ri{border-top:1px solid #eee;padding:10px 0}.rh{display:flex;justify-content:space-between;gap:8px}.rh b{font-size:14.5px}.rh small{font-size:11.5px;color:#999;direction:ltr}
.ri p{margin:3px 0 0;font-size:14.5px;white-space:pre-wrap;word-break:break-word}.rrep{margin-top:7px;background:#faf6ea;border-right:3px solid #d4af37;border-radius:8px;padding:6px 9px;font-size:13.5px;color:#5a4500}.rrep b{display:block;font-size:12px;color:#7a5a00}"""

PAGE = """<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | {brand}</title>{robots}
<meta name="description" content="{desc}">
<meta property="og:type" content="product">
<meta property="og:site_name" content="{brand}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{ogimg}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{url}">
<link rel="icon" href="/icon-192.png">
<script type="application/ld+json">{ld}</script>
<style>{css}</style>
</head><body>
<header class="top"><a class="brand" href="{store}" aria-label="{brand}"><img src="/pe-logo.webp?v=2" alt="{brand}" width="43" height="43"><span class="bl"><span class="l1">Petrapower</span><span class="l2">Energy</span></span></a><a class="all" href="{store}">🛒 كل المنتجات</a></header>
<main class="wrap"><div class="note" id="was" hidden></div><script>(function(){{var m=/[?&]was=([A-Za-z0-9_-]{{2,40}})/.exec(location.search);if(m){{var e=document.getElementById("was");e.textContent="ℹ️ المنتج "+m[1]+" توقّف، وهيدا البديل:";e.hidden=false;}}}})()</script><article class="card">
<img class="hero" src="{img}" alt="{title_attr}" width="800" height="800">
<div class="in">
{catlink}<h1>{title}</h1>
{en}
{price}
{codes}{wa}<div class="more"><a class="go" href="{target}">🛒 اكتشف منتجات أكثر</a></div>
{sizes}
<div class="d">{body}</div>
{gallery}
{endesc}
</div></article>
{reviews}
{related}
</main>
<footer>{brand} · بيروت – لبنان · دمشق – سوريا<br><a href="mailto:info@petrapowerstore.com" dir="ltr">✉️ info@petrapowerstore.com</a><br><a href="{store}">petrapowerstore.com</a></footer>
<script defer src="/v.js?1" data-pp400 data-p="{pid}"></script>
</body></html>
"""


def build_page(p, by_cat, contact_list):
    code = p["code"]
    url = SITE + "/p/" + code + "/"
    target = STORE + "?p=" + code + "&src=link"
    name = clean(p.get("name_ar") or p.get("name_en") or code, 140)
    name_en = clean(p.get("name_en") or "", 160)
    desc = clean(p.get("description_ar") or "", 180) or BRAND
    imgs = imgs_of(p)
    hero = imgs[0] if imgs else LOGO
    og = thumb_or_full(hero) if imgs else OG_IMG
    lo = money(p.get("price"))
    hi = money(p.get("priceMax"))
    if lo and hi and hi != lo:
        price = '<div class="price">%s – %s $</div>' % (lo, hi)
    elif lo:
        price = '<div class="price">%s $</div>' % lo
    else:
        price = '<div class="ask">السعر عند الطلب</div>'
    # sizes
    sizes_html = ""
    sizes = p.get("sizes") or []
    sp = p.get("sizePrices") or {}
    if isinstance(sizes, list) and len(sizes) > 1:
        label = html.escape(p.get("sizeLabel") or "القياس")
        rows = []
        for s in sizes:
            v = money(sp.get(s)) if isinstance(sp, dict) else ""
            rows.append("<tr><td dir=\"ltr\">%s</td><td dir=\"ltr\">%s</td></tr>" % (html.escape(str(s)), (v + " $") if v else "—"))
        sizes_html = "<table><tr><th>%s</th><th>السعر</th></tr>%s</table>" % (label, "".join(rows))
    # whatsapp
    ac = is_ac(p)
    msg = "مرحبا، بدي استفسر عن: %s (%s)\n%s" % (name, code, url)
    wa = []
    for c in contact_list:
        w = c.get("where") or {}
        if (ac and not w.get("ac")) or ((not ac) and not w.get("elec")):
            continue
        num = re.sub(r"\D", "", c.get("phone") or "")
        if not num:
            continue
        label = re.sub(r"^(فرع|قسم)\s+", "", no_flags(c.get("name") or ""))
        wa.append('<a class="wa" href="https://wa.me/%s?text=%s"><svg viewBox="0 0 32 32" width="17" height="17" aria-hidden="true"><path fill="#25D366" d="M16 3C8.8 3 3 8.7 3 15.8c0 2.5.7 4.9 2 7L3 29l6.4-2c2 1.1 4.3 1.7 6.6 1.7 7.2 0 13-5.7 13-12.8S23.2 3 16 3z"/><path fill="#fff" d="M23.3 19.2c-.4-.2-2.3-1.1-2.6-1.2-.4-.1-.6-.2-.9.2-.3.4-1 1.2-1.2 1.4-.2.2-.4.3-.8.1-.4-.2-1.6-.6-3-1.9-1.1-1-1.9-2.2-2.1-2.6-.2-.4 0-.6.2-.8l.6-.7c.2-.2.3-.4.4-.7.1-.3 0-.5 0-.7l-1.2-2.8c-.3-.7-.6-.6-.9-.6h-.7c-.3 0-.7.1-1 .5-.4.4-1.4 1.3-1.4 3.2s1.4 3.7 1.6 4c.2.3 2.8 4.2 6.7 5.9 2.5 1 3.4 1.1 4.6.9.7-.1 2.3-.9 2.6-1.8.3-.9.3-1.7.2-1.8-.1-.2-.4-.3-.8-.5z"/></svg> %s</a>' % (
            num, urllib.parse.quote(msg), html.escape(label)))
    gal = ""
    if len(imgs) > 1:
        gal = '<div class="gal">' + "".join('<img src="%s" alt="%s" loading="lazy">' % (html.escape(u), html.escape(name)) for u in imgs[1:]) + "</div>"
    endesc = ""
    if (p.get("description_en") or "").strip():
        endesc = '<details><summary>English</summary><div class="d">%s</div></details>' % desc_html(p["description_en"])
    cat = p.get("category_name") or ""
    catlink = ('<a class="cat" href="%s">%s</a>' % (html.escape(CAT_URL.get(cat) or STORE), html.escape(cat))) if cat else ""
    rel = [q for q in by_cat.get(cat, []) if q["code"] != code][:6] if cat else []
    related = ""
    if rel:
        related = "<h2>منتجات من نفس القسم</h2><div class=\"rel\">" + "".join(
            '<a href="/p/%s/"><img src="%s" alt="%s">%s</a>' % (
                html.escape(q["code"]), html.escape(thumb_or_full(imgs_of(q)[0]) if imgs_of(q) else LOGO),
                html.escape(clean(q.get("name_ar") or q["code"], 110)), html.escape(clean(q.get("name_ar") or q["code"], 80)))
            for q in rel) + "</div>"
    ld = {"@context": "https://schema.org", "@type": "Product", "name": name, "sku": code,
          "image": imgs or [LOGO], "description": clean(p.get("description_ar") or "", 4000), "url": url}
    if name_en:
        ld["alternateName"] = name_en
    b = brand_of(p)
    if b:
        ld["brand"] = {"@type": "Brand", "name": b}
    # Google «global identifier»: real barcode (GTIN) and the maker's model number (MPN) — only when known
    gt = re.sub(r"\D", "", str(p.get("barcode") or ""))
    if len(gt) in (8, 12, 13, 14):
        ld["gtin"] = gt
    mpn = clean(str(p.get("code2") or p.get("model") or ""), 60)
    if mpn:
        ld["mpn"] = mpn
    # Google Search Console flagged «category» as an invalid value (it expects Google's own product
    # taxonomy), so it is left out of the structured data; the visible category link stays on the page.
    if lo:
        if hi and hi != lo:
            ld["offers"] = {"@type": "AggregateOffer", "priceCurrency": "USD", "lowPrice": lo, "highPrice": hi,
                            "url": url, "availability": "https://schema.org/InStock",
                            "seller": {"@type": "Organization", "name": BRAND}}
            sz = p.get("sizes") if isinstance(p.get("sizes"), list) else []
            # Google «offerCount»: how many sizes/options this product is sold in (real count, from the product's sizes)
            ld["offers"]["offerCount"] = max(2, len([x for x in sz if str(x).strip()]))
        else:
            ld["offers"] = {"@type": "Offer", "priceCurrency": "USD", "price": lo, "url": url,
                            "availability": "https://schema.org/InStock",
                            "seller": {"@type": "Organization", "name": BRAND}}
    rv = REVIEWS.get(code, [])
    if rv:  # only real, published reviews; same numbers as the visible block
        ld["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": round(sum(int(r["rating"]) for r in rv) / len(rv), 1),
                                 "reviewCount": len(rv), "bestRating": 5, "worstRating": 1}
        ld["review"] = [{"@type": "Review", "author": {"@type": "Person", "name": clean(r.get("name") or "", 40)},
                         "datePublished": (r.get("created_at") or "")[:10], "reviewBody": (r.get("body") or "").strip()[:1000],
                         "reviewRating": {"@type": "Rating", "ratingValue": int(r["rating"]), "bestRating": 5, "worstRating": 1}} for r in rv[:10]]
    ldj = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    return PAGE.format(pid=html.escape(str(p.get("id") or "")), robots="" if complete(p) else '\n<meta name="robots" content="noindex,follow">', title=html.escape(name), title_attr=html.escape(name), brand=BRAND, desc=html.escape(desc),
                       ogimg=html.escape(og), url=url, ld=ldj, css=CSS, store=STORE, img=html.escape(hero),
                       catlink=catlink, en=('<p class="en">%s</p>' % html.escape(name_en)) if name_en else "",
                       price=price, codes=codes_html(code, p.get("code2")), wa=('<div class="contact"><span class="lb">تواصل معنا</span><div class="warow">%s</div></div>' % "".join(wa)) if wa else "", target=html.escape(target), sizes=sizes_html,
                       body=desc_html(p.get("description_ar") or ""), gallery=gal, endesc=endesc, related=related,
                       reviews=reviews_html(code, rv))


# ---------------------------------------------------------------- home page (/)
# Real landing page for Google (was an instant redirect to /shop/).
# Font: Noto Sans Arabic, self-hosted in /fonts (SIL OFL), so every phone shows the same letters.
AR_RANGE = "U+0600-06FF,U+0750-077F,U+0870-08FF,U+FB50-FDFF,U+FE70-FEFF,U+200C-200F"
LA_RANGE = "U+0000-00FF,U+2010-2027,U+20AC"
FONT_CSS = "".join(
    "@font-face{font-family:'PE Sans';src:url('/fonts/noto-sans-arabic-%s-%d-normal.woff2') format('woff2');"
    "font-weight:%d;font-display:swap;unicode-range:%s}" % (sub, w, w, rng)
    for w in (400, 700, 800) for sub, rng in (("arabic", AR_RANGE), ("latin", LA_RANGE)))

WA_SVG = ('<svg viewBox="0 0 32 32" width="18" height="18" aria-hidden="true"><path fill="#25D366" d="M16 3C8.8 3 3 8.7 3 15.8c0 2.5.7 4.9 2 7L3 29l6.4-2c2 1.1 4.3 1.7 6.6 1.7 7.2 0 13-5.7 13-12.8S23.2 3 16 3z"/>'
          '<path fill="#fff" d="M23.3 19.2c-.4-.2-2.3-1.1-2.6-1.2-.4-.1-.6-.2-.9.2-.3.4-1 1.2-1.2 1.4-.2.2-.4.3-.8.1-.4-.2-1.6-.6-3-1.9-1.1-1-1.9-2.2-2.1-2.6-.2-.4 0-.6.2-.8l.6-.7c.2-.2.3-.4.4-.7.1-.3 0-.5 0-.7l-1.2-2.8c-.3-.7-.6-.6-.9-.6h-.7c-.3 0-.7.1-1 .5-.4.4-1.4 1.3-1.4 3.2s1.4 3.7 1.6 4c.2.3 2.8 4.2 6.7 5.9 2.5 1 3.4 1.1 4.6.9.7-.1 2.3-.9 2.6-1.8.3-.9.3-1.7.2-1.8-.1-.2-.4-.3-.8-.5z"/></svg>')

HOME_CSS = """*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Tahoma,Arial,sans-serif;background:#f6f2e8;color:#1b1b1b;line-height:1.7}
a{color:inherit;text-decoration:none}.top{background:#000;display:flex;align-items:center;justify-content:space-between;padding:10px 14px;position:sticky;top:0;z-index:2}
.brand{display:flex;align-items:center;gap:8px}.brand img{width:43px;height:43px}
.bl{display:flex;flex-direction:column;align-items:center;font-family:Arial,sans-serif;font-weight:800;color:#d4af37;text-transform:uppercase;line-height:1.15}.bl .l1{font-size:16px}.bl .l2{font-size:12px}
.all{background:linear-gradient(#ffd34d,#f29a10);color:#141414;font-weight:800;border-radius:12px;padding:7px 12px;font-size:14px}
.hero{background:linear-gradient(160deg,#111 0%,#1d1a12 60%,#3a2c08 100%);color:#fff;padding:22px 16px 20px;text-align:center}
.hero .lg{width:84px;height:84px}.hero h1{font-size:21px;line-height:1.5;margin:8px 0 6px;color:#fff;font-weight:800}.hero h1 em{font-style:normal;color:#f5c23e}
.hero p{font-size:14px;color:#ddd;margin:0 auto 14px;max-width:560px}
.cta{display:inline-block;background:linear-gradient(#ffd34d,#f29a10);color:#141414;font-weight:800;border-radius:24px;padding:10px 26px;font-size:16px}
.warow{display:flex;justify-content:center;gap:8px;margin-top:12px;flex-wrap:wrap}
.wa{display:inline-flex;align-items:center;gap:5px;background:#f0f9f3;border:1px solid #d6eedf;border-radius:20px;padding:5px 12px;font-size:14px;font-weight:700;color:#2c6b45;white-space:nowrap}
.chips{display:flex;gap:6px;justify-content:center;flex-wrap:wrap;margin-top:14px}.chips span{border:1px solid #6b5520;color:#f0d68a;border-radius:16px;padding:2px 10px;font-size:12px}
.br{margin-top:12px;display:flex;gap:6px;justify-content:center;flex-wrap:wrap;align-items:center;font-size:13px}.br b{color:#f5c23e;width:100%}
.br span{background:rgba(255,255,255,.08);border:1px solid #6b5520;color:#fff;border-radius:16px;padding:3px 12px}
.wrap{max-width:760px;margin:0 auto;padding:4px 12px 10px}h2{font-size:19px;margin:20px 2px 10px;display:flex;align-items:center;gap:8px}h2:before{content:"";width:5px;height:20px;background:#f29a10;border-radius:3px}
.pr{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}
.cats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.ct{background:#fff;border-radius:14px;padding:5px 5px 7px;box-shadow:0 2px 8px rgba(0,0,0,.07);display:flex;flex-direction:column;text-align:center}
.ct img,.pc img{width:100%;height:auto;aspect-ratio:1/1;object-fit:contain;border-radius:10px}.ct b{font-size:11px;line-height:1.4;margin-top:5px;font-weight:800;min-height:31px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.ct span{font-size:10.5px;color:#a06a00;font-weight:700;margin-top:auto}
.sh{display:flex;align-items:center;justify-content:space-between;margin:22px 2px 8px}.sh h3{margin:0;font-size:17px;font-weight:800;display:flex;align-items:center;gap:7px}.sh h3:before{content:"";width:4px;height:17px;background:#f29a10;border-radius:3px}
.sh a{font-size:13px;font-weight:700;color:#a06a00;white-space:nowrap}
.p3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px}.p3 .pc{min-width:0;padding:5px 5px 7px;border-radius:12px}.p3 .pc b{font-size:11.5px;min-height:34px;line-height:1.45;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.p3 .pc small{min-height:0;font-size:10.5px;color:#666;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:1px 0 3px}.p3 .pc i{font-size:14px}
@media(min-width:600px){.cats{grid-template-columns:repeat(6,minmax(0,1fr))}.p3{grid-template-columns:repeat(4,minmax(0,1fr))}}
.box{background:#fff;border-radius:18px;padding:14px 16px;box-shadow:0 2px 8px rgba(0,0,0,.07);font-size:14.5px}.box p{margin:0 0 8px}
.sv{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:6px}.sv div{background:#faf6ea;border-radius:12px;padding:8px;font-size:13px;font-weight:700;text-align:center}
.sv div small{display:block;font-weight:400;color:#777;font-size:11.5px;direction:ltr}
.pc{background:#fff;border-radius:16px;padding:8px;box-shadow:0 2px 8px rgba(0,0,0,.07);font-size:12.5px;display:flex;flex-direction:column}
.pc b{line-height:1.45;min-height:38px;font-size:13.5px}.pc small{display:block;color:#666;font-size:11.5px;line-height:1.4;min-height:32px;text-align:left}
.pc i{font-style:normal;color:#e07b00;font-weight:800;font-size:17px;direction:ltr;unicode-bidi:isolate;margin-top:auto}
.loc{display:grid;gap:10px}.lc{background:#fff;border-radius:16px;padding:12px 14px;box-shadow:0 2px 8px rgba(0,0,0,.07);display:flex;gap:10px;align-items:center}
.lc .ic{font-size:26px}.lc b{display:block;font-size:15px}.lc span{font-size:13px;color:#555;direction:ltr;display:inline-block}
.more{text-align:center;margin:14px 0 4px}.go{display:inline-flex;gap:6px;background:#fff8e6;border:1px solid #efd9a0;border-radius:22px;padding:7px 16px;font-size:14px;font-weight:700;color:#6b4e00}
details{margin-top:12px;background:#faf6ea;border-radius:12px;padding:8px 12px;font-size:13.5px}summary{font-weight:800;cursor:pointer}
.soc{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}.soc a{background:#fff;border-radius:16px;padding:10px 12px;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,.07);display:flex;align-items:center;gap:10px;min-width:0}
.soc svg{width:38px;height:38px;border-radius:50%;padding:7px;flex:none}.soc b{display:block;font-size:15px;line-height:1.3}.soc small{display:block;color:#777;font-size:11px;direction:ltr;text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
footer{background:#000;color:#bbb;text-align:center;font-size:12.5px;padding:18px 10px;margin-top:20px}footer b{color:#d4af37}.hero{padding:16px 16px 18px}.hero h1{font-size:19px;margin:0 0 4px}.hero h1 em{display:block;font-size:16px}.hero p{font-size:13.5px;margin:0 auto 12px}.act{display:flex;gap:8px;justify-content:center;align-items:center;flex-wrap:wrap}.act .cta{padding:8px 20px;font-size:15px}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}.hs{position:relative;max-width:760px;margin:12px auto 0;padding:0 12px}.sl{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;border-radius:18px;box-shadow:0 4px 16px rgba(0,0,0,.18);background:#111}.sl::-webkit-scrollbar{display:none}.sl a{flex:0 0 100%;scroll-snap-align:center}.sl img{width:100%;height:auto;aspect-ratio:2/1;object-fit:cover;scroll-snap-align:center;display:block}.dt{position:absolute;bottom:10px;left:0;right:0;display:flex;gap:5px;justify-content:center}.dt i{width:7px;height:7px;border-radius:4px;background:rgba(255,255,255,.6);transition:width .3s}.dt i.on{width:18px;background:#ffcf5a}.hs+.hero{background:none;color:#1b1b1b;padding:12px 16px 4px;display:flex;flex-direction:column;align-items:center}.hs+.hero h1{margin:0}.hs+.hero h1 em{color:#b8860b;font-size:15px}.hs+.hero p{color:#555;font-size:13px;margin:4px auto 10px}.fw{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin:8px 0}footer .ml{display:table;margin:8px auto 2px;color:#e8d9a8;font-size:14.5px;font-weight:700}
.fb{border:1px solid #2f5a3d;border-radius:14px;padding:5px 12px;display:flex;flex-direction:column;align-items:center}.fb a{display:inline-flex;align-items:center;gap:5px;color:#ddd;font-size:12.5px}.fb .tl{color:#9a9a9a;font-size:11.5px}.fw svg{width:15px;height:15px}.hero .cta{padding:8px 22px;font-size:15px}.ab p{margin:0 0 10px;font-size:14.5px}.ab .rm{display:block;text-align:center;margin-top:10px;border:1.5px solid #e3d6b5;border-radius:12px;padding:9px;font-weight:800;color:#7a5200}"""


# official social pages (clean links, no tracking parameters)
SOCIAL = [
    ("YouTube", "https://www.youtube.com/@deye.installation", "Petra Power Energy", "#ff0000",
     '<path fill="#fff" d="M9.5 7.5v9l7.5-4.5z"/>'),
    ("Facebook", "https://www.facebook.com/share/1EJPw6eAka/", "Petra Power Energy", "#1877f2",
     '<path fill="#fff" d="M13.5 21v-7.5H16l.4-3h-2.9V8.6c0-.9.3-1.5 1.5-1.5h1.5V4.4c-.3 0-1.2-.1-2.2-.1-2.2 0-3.7 1.3-3.7 3.8v2.4H8v3h2.6V21z"/>'),
    ("TikTok", "https://www.tiktok.com/@petrapowerenergy", "@petrapowerenergy", "#111",
     '<path fill="#fff" d="M16.6 5.8A4.3 4.3 0 0 1 15.5 3h-3.1v12.4a2.6 2.6 0 1 1-2.6-2.6c.3 0 .5 0 .8.1V9.7a5.7 5.7 0 1 0 4.9 5.7V9a7.3 7.3 0 0 0 4.3 1.4V7.3a4.3 4.3 0 0 1-3.2-1.5z"/>'),
    ("Instagram", "https://www.instagram.com/petrapower_energy/", "@petrapower_energy", "linear-gradient(45deg,#f9a825,#e1306c,#833ab4)",
     '<rect x="4" y="4" width="16" height="16" rx="5" fill="none" stroke="#fff" stroke-width="2"/><circle cx="12" cy="12" r="3.6" fill="none" stroke="#fff" stroke-width="2"/><circle cx="17" cy="7" r="1.2" fill="#fff"/>'),
]


def arabic_count(n):
    if n == 1:
        return "منتج واحد"
    if n == 2:
        return "منتجان"
    return ("%d منتجات" % n) if n <= 10 else ("%d منتجاً" % n)


def phone_for(contact_list, cc, fallback):
    for c in contact_list:
        num = re.sub(r"\D", "", c.get("phone") or "")
        if num.startswith(cc) and (c.get("where") or {}).get("elec"):
            return c.get("phone").strip()
    return fallback


def featured_cfg():
    """V394: the owner's «منتجات مختارة» list (edited in the admin, V273)"""
    d = {"on": True, "title": "منتجات مختارة", "codes": ["PP-0001", "PP-0015", "PP-0030", "PP-0025", "PP-0009", "PP-0011", "PP-0003", "B20"]}
    try:
        rows = sb("store_settings?select=f:data->pp273Featured&id=eq.1")
        v = rows[0].get("f") if rows else None
    except Exception as e:
        print("featured fallback:", e)
        v = None
    if isinstance(v, dict):
        d.update(v)
    return d


def rcard(p):
    name = clean(p.get("name_ar") or p["code"], 140)
    cur = "€" if str(p.get("currency") or "").upper() == "EUR" else "$"
    url = "/p/%s/" % html.escape(p["code"])
    if p.get("soldOut"):
        btn = '<span class="off">غير متوفر حالياً</span>'
    elif p.get("sizes"):
        btn = '<a class="add" href="/shop/?p=%s">اختر القياس</a>' % urllib.parse.quote(p["code"])
    else:
        btn = '<button type="button" class="add" data-id="%s">أضف للسلة</button>' % html.escape(str(p["id"]))
    return ('<div class="pc"><a href="%s"><img src="%s" alt="%s" width="300" height="300" loading="lazy"><b>%s</b></a>'
            '<i>%s %s</i>%s</div>') % (url, html.escape(thumb_or_full(imgs_of(p)[0])), html.escape(name), html.escape(name), money(p.get("price")), cur, btn)


def row_html(title, ps, more):
    return '<div class="sh"><h3>%s</h3><a href="%s">عرض الكل ←</a></div><div class="row">%s</div>' % (
        html.escape(title), html.escape(more), "".join(rcard(p) for p in ps))


HOME_JS = r"""<script>(function(){
var K="petrapower-v16-basket-browser";
function get(){try{var a=JSON.parse(localStorage.getItem(K)||"[]");return Array.isArray(a)?a:[]}catch(e){return[]}}
function badge(){var n=get().reduce(function(t,x){return t+(x.qty||0)},0),b=document.getElementById("cn");b.textContent=n;b.hidden=!n}
document.addEventListener("click",function(e){var b=e.target.closest("button.add");if(!b)return;var a=get(),id=b.dataset.id,it=a.filter(function(x){return x.id===id&&!x.size})[0];
if(it)it.qty=Math.min(999,it.qty+1);else a.push({id:id,qty:1,size:""});
try{localStorage.setItem(K,JSON.stringify(a))}catch(x){location.href="/shop/";return}
badge();b.textContent="✓ انضاف";setTimeout(function(){b.textContent="أضف للسلة"},1500)});
window.addEventListener("pageshow",badge);badge();
var still=matchMedia("(prefers-reduced-motion: reduce)").matches;
document.querySelectorAll(".row").forEach(function(r){var seen=false,hold=0;
function stop(){hold=Date.now()+6000}
["touchstart","touchmove","touchend","pointerdown","wheel","focusin"].forEach(function(n){r.addEventListener(n,stop,{passive:true})});
if(still||!window.IntersectionObserver)return;
new IntersectionObserver(function(x){seen=x[0].isIntersecting},{threshold:.6}).observe(r);
setInterval(function(){if(!seen||document.hidden||Date.now()<hold||r.scrollWidth<=r.clientWidth+4)return;
if(Math.abs(r.scrollLeft)+r.clientWidth>=r.scrollWidth-4)r.scrollTo({left:0,behavior:"smooth"});
else r.scrollBy({left:-(r.firstElementChild.offsetWidth+8),behavior:"smooth"})},3500)});
var q=document.getElementById("q"),o=document.getElementById("qr"),L=JSON.parse(document.getElementById("qd").textContent);
function norm(v){return v.toLowerCase().replace(/[أإآ]/g,"ا").replace(/ة/g,"ه").replace(/ى/g,"ي")}
function find(){var w=norm(q.value.trim()).split(/\s+/).filter(Boolean);o.textContent="";if(!w.length){o.hidden=true;return}
L.filter(function(p){var t=norm(p[0]+" "+p[1]);return w.every(function(k){return t.indexOf(k)>-1})}).slice(0,8).forEach(function(p){
var a=document.createElement("a");a.href="/p/"+p[0]+"/";var i=new Image();i.src=p[2];i.alt="";var s=document.createElement("span");s.textContent=p[1];a.append(i,s);o.append(a)});
if(!o.firstChild){var m=document.createElement("a");m.href="/shop/";m.textContent="ما لقينا شي — افتح المتجر وابحث هونيك";o.append(m)}o.hidden=false}
q.addEventListener("input",find);document.getElementById("sf").addEventListener("submit",function(e){e.preventDefault();find();var a=o.querySelector("a");if(a)location.href=a.href});
})();</script>"""


HOME_CSS_V394 = """
.top{position:static}.cart{position:relative;font-size:26px;padding:2px 6px}.cart em{position:absolute;top:-2px;left:-4px;background:#f29a10;color:#000;font:800 12px/18px Arial;min-width:18px;border-radius:9px;text-align:center}.cart em[hidden]{display:none}
.sb{position:sticky;top:0;z-index:5;background:#000;padding:4px 12px 10px}.sb form{display:flex;gap:4px;background:#fff;border-radius:10px;padding:4px;max-width:736px;margin:0 auto}
.sb input{flex:1;min-width:0;border:0;outline:0;font:inherit;font-size:16px;padding:0 8px}.sb button{border:0;background:#f5a623;border-radius:8px;padding:6px 14px;font-size:16px}
#qr{position:absolute;left:12px;right:12px;max-width:736px;margin:4px auto 0;background:#fff;border-radius:10px;box-shadow:0 8px 24px rgba(0,0,0,.25);max-height:65vh;overflow:auto}#qr a{display:flex;gap:8px;align-items:center;padding:7px 10px;border-bottom:1px solid #eee;font-size:13px}#qr img{width:44px;height:44px;object-fit:contain}
nav.cats{display:flex;gap:10px;overflow-x:auto;background:#fff;padding:10px 12px;scrollbar-width:none}nav.cats .ct{flex:0 0 72px;box-shadow:none;padding:0;background:none;border-radius:0}
nav.cats .ct img{width:66px;height:66px;margin:0 auto;border-radius:50%;border:2px solid #f5a623;object-fit:contain;background:#fff;padding:4px}nav.cats .ct b{min-height:0;font-size:11.5px}nav.cats .ct span{display:none}
.trust{display:flex;justify-content:space-around;background:#fff;padding:9px;font-size:14px;font-weight:800;margin-top:8px}
.row{display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x proximity;scrollbar-width:none;padding-bottom:4px}.row::-webkit-scrollbar,nav.cats::-webkit-scrollbar{display:none}
.row .pc{flex:0 0 44%;max-width:190px;min-width:0;scroll-snap-align:start}.row .pc b{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:12.5px;min-height:36px}
.row .pc i{display:block;margin:4px 0 6px;text-align:right}.add,.off{display:block;width:100%;border:0;border-radius:20px;background:#f5a623;color:#141414;font:800 13.5px/1.4 inherit;font-family:inherit;padding:7px 4px;text-align:center;cursor:pointer}.off{background:#eee;color:#777}
"""


def store_home(title, desc, ldj, cats, grps, lb, sy, msg):
    """V402: / = the same app as /shop/ (built from shop/index.html), with Google's title, description and JSON-LD,
    plus a real list of sections and product links. The two big blocks (CSS, JS) go to shop/app/ so that the
    HTML stays small: Google reads only about the first 2 MB of a file."""
    with open(os.path.join(ROOT, "shop", "index.html"), encoding="utf-8") as f:
        src = f.read()

    def one(s, a, b):
        if s.count(a) != 1:
            raise ValueError("expected once, found %d: %s" % (s.count(a), a[:70]))
        return s.replace(a, b)
    blocks = [m for m in re.finditer(r"<(script|style)>(.*?)</\1>", src, re.S) if len(m.group(2)) > 100000]
    if [m.group(1) for m in blocks] != ["style", "script"]:
        raise ValueError("app blocks changed: %s" % [m.group(1) for m in blocks])
    out, pos, pre = [], 0, []
    os.makedirs(os.path.join(ROOT, "shop", "app"), exist_ok=True)
    for m in blocks:
        body, ext = m.group(2), {"style": "css", "script": "js"}[m.group(1)]
        with open(os.path.join(ROOT, "shop", "app", "app." + ext), "w", encoding="utf-8") as f:
            f.write(body)
        url = "/shop/app/app.%s?v=%s" % (ext, hashlib.sha1(body.encode("utf-8")).hexdigest()[:10])
        out += [src[pos:m.start()], '<link rel="stylesheet" href="%s">' % url if ext == "css" else '<script src="%s"></script>' % url]
        if ext == "js":
            pre.append('<link rel="preload" as="script" href="%s">' % url)
        pos = m.end()
    s = "".join(out) + src[pos:]
    # sections and product links: a visible, closed list at the end of the home page
    sec, used = [], set()

    def block(name, ps):
        ps = sorted(ps, key=lambda p: p.get("code") or "")
        url = CAT_URL.get(name)
        li = "".join('<li><a href="/p/%s/">%s</a></li>' % (urllib.parse.quote(p["code"]), html.escape(clean(p.get("name_ar") or p["code"], 140))) for p in ps[:60])
        head = '<a href="%s">%s</a>' % (html.escape(url), html.escape(name)) if url else html.escape(name)
        sec.append("<h2>%s</h2><ul>%s</ul>" % (head, li))
    for gname, gcats in grps:
        subs = [c for c in gcats if c in cats]
        used.update(subs)
        if subs:
            block(gname if len(subs) > 1 else subs[0], [p for c in subs for p in cats[c]])
    for c, ps in cats.items():
        if c not in used:
            block(c, ps)
    wa = "".join('<li><a href="https://wa.me/%s?text=%s">واتساب – %s</a></li>' % (re.sub(r"\D", "", n), msg, t)
                 for n, t in ((lb, "بيروت – لبنان"), (sy, "دمشق – القزاز – سوريا")))
    directory = ('<details id="pp402-dir" hidden><summary>كل الأقسام والمنتجات</summary>'
                 '<h1>Petra Power Energy – معدات كهربائية وطاقة شمسية</h1>'
                 '<p>لا نبيعك مجرد جهاز… نساعدك على بناء نظام يعمل بكفاءة ويحمي استثمارك. حلول طاقة شمسية وكهرباء وتحكّم للمنازل والمنشآت التجارية والمصانع، '
                 'تبدأ بفهم مشكلتك قبل اختيار أي منتج — وبخبرة في مشاريع تتجاوز <bdi dir="ltr">15 MW</bdi>.</p>'
                 '<p>تصميم وتنفيذ أنظمة شمسية (On-Grid · Off-Grid) · تابلوهات تحكّم · توفير وقود المولدات (Fuel Save) · معدات كهربائية أصلية (MCB · MCCB · ATS).</p>'
                 + "".join(sec) + "<h2>تواصل معنا</h2><ul>" + wa + "</ul></details>")
    s = one(s, '<div id="flash" class="flash hide" role="status"></div>', '<div id="flash" class="flash hide" role="status"></div>' + directory)
    a, b = s.index("<title>"), s.index('<meta name="petrapower-build"')
    T, D = html.escape(title), html.escape(desc)
    head = """<title>{t}</title>
<meta name="description" content="{d}"><meta property="og:type" content="website"><meta property="og:site_name" content="{n}"><meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:image" content="{i}"><meta property="og:url" content="{u}/"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{i}"><link rel="canonical" href="{u}/">
<script>
/* old links (?p=CODE, ?src=, #...) and the installed app open /shop/ exactly as before */
(function(){{var s=location.search,h=location.hash,a=false;try{{a=matchMedia("(display-mode: standalone)").matches||navigator.standalone;}}catch(e){{}}
if(s||h||a)location.replace("/shop/"+s+h);}})();
</script>
<script type="application/ld+json">{l}</script>{p}
""".format(t=T, d=D, n=BRAND, i=OG_IMG, u=SITE, l=ldj, p="".join(pre))
    s = s[:a] + head + s[b:]
    for x in ('href="manifest.webmanifest"', 'href="icon-192.png?v=2"', 'href="apple-touch-icon.png?v=5"'):
        s = one(s, x, x.replace('href="', 'href="/shop/'))
    s = one(s, "serviceWorker.register('sw.js')", "serviceWorker.register('/shop/sw.js')")
    s = one(s, "fetch('version.json?t='", "fetch('/shop/version.json?t='")
    s = one(s, '<meta name="theme-color" content="#14213d">', '<meta name="theme-color" content="#000000">')
    if os.environ.get("GITHUB_ACTIONS"):  # the workflow commits what is staged; it does not name this folder itself
        subprocess.run(["git", "add", "shop/app"], cwd=ROOT, check=True)
    return s


def build_home(rows, contact_list):
    elec = [p for p in rows if not is_ac(p)]
    # main sections (grouped like the store), each with its sub-sections listed for Google
    cats = {}
    for p in elec:
        c = p.get("category_name") or ""
        if c:
            cats.setdefault(c, []).append(p)
    tiles, used = [], set()

    def tile(name, ps, subs, gname=None):
        own = COVERS.get(gname or name)
        ok = own and (any(own in imgs_of(p) for p in ps) or "/storage/v1/object/public/product-images/site/" in own)  # V243: or a photo the owner uploaded
        img = own if ok else next((imgs_of(p)[0] for p in ps if imgs_of(p)), None)
        alt = name + ((" – " + " · ".join(subs)) if len(subs) > 1 else "")
        return '<a class="ct" href="%s"><img src="%s" alt="%s" width="150" height="150" loading="lazy"><b>%s</b><span>%s</span></a>' % (
            html.escape(CAT_URL.get(name) or STORE), html.escape(thumb_or_full(img) if img else LOGO), html.escape(alt), html.escape(name), arabic_count(len(ps)))

    secs = []

    def section(name, ps):
        ps = sorted([p for p in ps if money(p.get("price")) and imgs_of(p)], key=lambda p: p.get("code") or "")
        if ps:
            secs.append(row_html(name, ps[:10], CAT_URL.get(name) or STORE))
    for gname, gcats in groups():
        subs = [c for c in gcats if c in cats]
        used.update(subs)
        if not subs:
            continue
        ps = [p for c in subs for p in cats[c]]
        tiles.append(tile(gname if len(subs) > 1 else subs[0], ps, subs, gname))
        section(gname if len(subs) > 1 else subs[0], ps)
    for c, ps in cats.items():
        if c not in used:
            tiles.append(tile(c, ps, [c]))
            section(c, ps)
    cat_html = "".join(tiles)
    # newest 10 priced products
    new = sorted([p for p in elec if money(p.get("price")) and imgs_of(p)],
                 key=lambda p: p.get("created_at") or "", reverse=True)[:10]
    new_html = row_html("وصل حديثاً", new, STORE) if new else ""
    fc = featured_cfg()
    by_code = {p["code"].upper(): p for p in elec if money(p.get("price")) and imgs_of(p)}
    picked = [by_code[c] for c in (str(x).strip().upper() for x in (fc.get("codes") or [])) if c in by_code][:10]
    feat = row_html(str(fc.get("title") or "منتجات مختارة")[:60], picked, STORE) if picked and fc.get("on") is not False else ""
    index = [[p["code"], clean(p.get("name_ar") or p["code"], 140), thumb_or_full(imgs_of(p)[0])] for p in elec if imgs_of(p)]
    qd = json.dumps(index, ensure_ascii=False).replace("</", "<\\/")
    # WhatsApp (same main numbers as the product pages)
    msg = urllib.parse.quote("مرحبا، بدي استفسر عن منتجاتكم\n" + SITE + "/")
    wa = []
    for c in contact_list:
        if not (c.get("where") or {}).get("elec"):
            continue
        num = re.sub(r"\D", "", c.get("phone") or "")
        if num:
            label = re.sub(r"^(فرع|قسم)\s+", "", no_flags(c.get("name") or ""))
            wa.append('<a class="wa" href="https://wa.me/%s?text=%s">%s %s</a>' % (num, msg, WA_SVG, html.escape(label)))
    lb = phone_for(contact_list, "961", "+961 76 685 783")
    sy = phone_for(contact_list, "963", "+963 957 320 372")
    hc = home_cfg()
    slides = hc["slides"]
    slider = ""
    if slides:
        imgs = "".join('<a href="%s" tabindex="-1"><img src="%s" alt="%s" width="1200" height="600"%s></a>' % (html.escape(STORE + ("#about" if x["img"].endswith("/home-1.webp") else "")), 
            html.escape(x["img"]), html.escape(x["alt"] or BRAND),
            ' fetchpriority="high"' if i == 0 else ' loading="lazy"') for i, x in enumerate(slides))
        dots = "".join('<i></i>' for _ in slides) if len(slides) > 1 else ""
        slider = ('<section class="hs"><div class="sl" id="hsl">%s</div>%s</section>' % (imgs, '<div class="dt" id="hdt">%s</div>' % dots if dots else ""))
        if len(slides) > 1:
            slider += ('<script>(function(){var s=document.getElementById("hsl"),d=document.getElementById("hdt").children,n=d.length,c=0,t;'
                       'function mark(){var i=Math.round(Math.abs(s.scrollLeft)/s.clientWidth);for(var k=0;k<n;k++)d[k].className=k===i?"on":"";c=i}'
                       'function go(){t=setTimeout(function(){var i=(c+1)%n;s.scrollTo({left:(getComputedStyle(s).direction==="rtl"?-1:1)*i*s.clientWidth,behavior:"smooth"});go()},4500)}'
                       's.addEventListener("scroll",function(){clearTimeout(window.__hst);window.__hst=setTimeout(mark,80)},{passive:true});'
                       's.addEventListener("touchstart",function(){clearTimeout(t)},{passive:true});s.addEventListener("touchend",function(){clearTimeout(t);go()},{passive:true});mark();go()})();</script>')
    if slides:
        # the slider photos carry the message (like Amazon / Noon); the H1 stays in the page for Google and screen readers
        herotext = '<h1 class="vh">%s – %s</h1>' % (html.escape(hc["title"]), html.escape(hc["line2"]))
    else:
        herotext = ('<section class="hero"><h1 style="color:%s;font-size:%dpx">%s <em>%s</em></h1><p>%s</p><a class="cta" href="%s">%s</a></section>'
                    % (hc["color"], {"s": 17, "m": 19, "l": 23}[hc["size"]], html.escape(hc["title"]), html.escape(hc["line2"]),
                       html.escape(hc["desc"]), html.escape(STORE), html.escape(hc["btn"])))
    title = "Petra Power Energy – معدات كهربائية وطاقة شمسية في بيروت، لبنان وسوريا"
    desc = ("متجر Petra Power Energy للمعدات الكهربائية والطاقة الشمسية في بيروت – لبنان ودمشق – سوريا: "
            "قواطع MCB و MCCB، كونتاكتورات، ATS، حمايات فولتاج وفازات، أيزوليتر DC وأجهزة قياس، مع طلب مباشر عبر واتساب.")
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": BRAND, "url": SITE + "/", "inLanguage": ["ar", "en"]},
          {"@context": "https://schema.org", "@type": "Store", "name": BRAND, "alternateName": "Petra Power",
           "url": SITE + "/", "logo": LOGO, "image": LOGO, "description": desc, "telephone": lb, "email": EMAIL,
           "address": {"@type": "PostalAddress", "addressLocality": "Beirut", "addressCountry": "LB"},
           "areaServed": [{"@type": "Country", "name": "Lebanon"}, {"@type": "Country", "name": "Syria"}],
           "department": [{"@type": "Store", "name": BRAND + " – Damascus", "telephone": sy,
                           "address": {"@type": "PostalAddress", "addressLocality": "Damascus – Al-Qazzaz", "addressCountry": "SY"}}],
           "sameAs": [u for _, u, _, _, _ in SOCIAL],
           "knowsAbout": ["Solar energy", "On-Grid", "Off-Grid", "Control panels", "Fuel Save", "MCB", "MCCB", "ATS", "Contactor"]}]
    ldj = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    page = """<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#000000">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{brand}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{ogimg}">
<meta property="og:url" content="{site}/">
<link rel="canonical" href="{site}/">
<link rel="icon" href="/icon-192.png">
<link rel="preload" href="/fonts/noto-sans-arabic-arabic-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<script>
/* old links (?p=CODE, #...) and the installed app still open the store directly */
(function(){{var s=location.search,h=location.hash,a=false;try{{a=matchMedia("(display-mode: standalone)").matches||navigator.standalone;}}catch(e){{}}
if(s||h||a)location.replace("/shop/"+s+h);}})();
</script>
<script type="application/ld+json">{ld}</script>
<style>{font}{css}</style>
</head><body>
<header class="top"><a class="brand" href="/" aria-label="{brand}"><img src="/pe-logo.webp?v=2" alt="{brand}" width="43" height="43"><span class="bl"><span class="l1">Petrapower</span><span class="l2">Energy</span></span></a><a class="cart" href="/shop/?cart=1" aria-label="السلة">🛒<em id="cn" hidden></em></a></header>
<div class="sb"><form id="sf" role="search"><input id="q" type="search" placeholder="دوّر على قاطع، تايمر، ريليه…" autocomplete="off" aria-label="بحث"><button aria-label="بحث">🔍</button></form><div id="qr" hidden></div></div>
<nav class="cats" aria-label="الأقسام">{cats}</nav>
{slider}{herotext}
<div class="trust"><span>🚚 توصيل</span><a href="https://wa.me/{lbn}?text={msg}">💬 واتساب</a></div>
<main class="wrap">
{feat}
{newsec}
{secs}
<div class="more"><a class="go" href="{store}">🛒 اكتشف منتجات أكثر</a></div>
<h2>من نحن</h2>
<div class="box ab"><p>لا نبيعك مجرد جهاز… نساعدك على بناء نظام يعمل بكفاءة ويحمي استثمارك. حلول طاقة شمسية وكهرباء وتحكّم للمنازل والمنشآت التجارية والمصانع، تبدأ بفهم مشكلتك قبل اختيار أي منتج — وبخبرة في مشاريع تتجاوز <bdi dir="ltr">15 MW</bdi>.</p>
<details><summary>خدماتنا</summary><div class="sv"><div>☀️ تصميم وتنفيذ أنظمة شمسية<small>On-Grid · Off-Grid</small></div><div>🎛️ تابلوهات تحكّم<small>Control Panels</small></div><div>⛽ توفير وقود المولدات<small>Fuel Save</small></div><div>🔌 معدات كهربائية أصلية<small>MCB · MCCB · ATS</small></div></div></details><a class="rm" href="/shop/#about">📖 اقرأ المزيد عنّا</a></div>
<h2>تابع مشاريعنا</h2><div class="soc">{social}</div>
</main>
<footer><b>{brand}</b><div class="fw"><div class="fb"><a href="https://wa.me/{lbn}?text={msg}" aria-label="واتساب – بيروت">{wasvg} بيروت – لبنان</a><a class="tl" href="tel:+{lbn}">فرعنا في لبنان</a></div><div class="fb"><a href="https://wa.me/{syn}?text={msg}" aria-label="واتساب – دمشق">{wasvg} دمشق – القزاز – سوريا</a><a class="tl" href="tel:+{syn}">فرعنا في سوريا</a></div></div>{mail}<a href="{store}">petrapowerstore.com</a></footer>
<script type="application/json" id="qd">{qd}</script>
{js}
<script defer src="/v.js?1" data-pp400></script>
</body></html>
""".format(title=html.escape(title), desc=html.escape(desc), brand=BRAND, logo=LOGO, ogimg=OG_IMG, site=SITE, store=html.escape(STORE),
           ld=ldj, font=FONT_CSS, css=HOME_CSS + HOME_CSS_V394, wa="".join(wa), cats=cat_html, secs="".join(secs),
           newsec=new_html, feat=feat, qd=qd, js=HOME_JS,
           slider=slider, herotext=herotext,
           lb=html.escape(lb), sy=html.escape(sy), lbn=re.sub(r"\D", "", lb), syn=re.sub(r"\D", "", sy), msg=msg, wasvg=WA_SVG, mail=MAIL_LINK,
           social="".join('<a href="%s" target="_blank" rel="noopener" aria-label="%s"><svg viewBox="0 0 24 24" style="background:%s" aria-hidden="true">%s</svg><b>%s</b></a>' % (
               html.escape(u), n, bg, ic, n) for n, u, h, bg, ic in SOCIAL))
    try:  # V402: petrapowerstore.com opens the store itself; the old page above stays as the fallback
        page = store_home(title, desc, ldj, cats, groups(), lb, sy, msg)
    except Exception as e:
        print("!! store home not built, old landing page kept:", e)
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)


# ---------------------------------------------------------------- V247: permanent codes, archive, old links
def codes_html(code, code2):
    c2 = clean(str(code2 or ""), 60)
    return '<div class="codes"><span class="c1">كود المتجر: <b>%s</b></span>%s</div>' % (
        html.escape(code), ('<span class="c2">كود: <b>%s</b></span>' % html.escape(c2)) if c2 else "") + POLICY


# V248: shipping & returns — one quiet line, details open on tap (works without JavaScript)
POLICY = ('<details class="pol"><summary><b>🚚 الشحن والاستبدال</b><span>عرض السياسة ‹</span></summary><div class="in2">'
          '<div class="t">الشحن</div><div class="r"><span>🚚 الشحن داخل لبنان</span><b class="n">$2 – $10</b></div>'
          '<div class="r"><span>🚚 الشحن داخل سوريا</span><b class="n">$2 – $10</b></div>'
          '<p class="s">تُحدَّد التكلفة حسب المنطقة وتُؤكَّد قبل الإرسال.</p><div class="hr"></div>'
          '<div class="t">إذا وصل المنتج تالفاً</div><div class="r"><span>↩️ استبدال المنتج التالف</span><b>خلال 48 ساعة</b></div>'
          '<p class="s">إذا وصلك المنتج تالفاً، فأبلغنا خلال 48 ساعة من الاستلام مع صورة للمنتج، ونستبدله وتكاليف الشحن علينا. وإذا لم يعد المنتج متوفراً، نعيد لك ثمنه، أو تختار منتجاً آخر وتدفع فرق السعر إن وُجد.</p>'
          '<p class="s" style="color:#4a3a1c">للاستفسار بشكل مفصّل، يمكنك التواصل معنا.</p></div></details>')


def registry():
    """pp247Gone: old code -> {id, to} (deleted / code changed); pp247Arch: code -> archived (hidden) product."""
    try:
        rows = sb("store_settings?select=g:data->pp247Gone,a:data->pp247Arch&id=eq.1")
        r = rows[0] if rows else {}
        g = r.get("g") if isinstance(r.get("g"), dict) else {}
        a = r.get("a") if isinstance(r.get("a"), dict) else {}
        return g, a
    except Exception as e:
        print("registry fallback:", e)
        return {}, {}


GOOD_CODE = re.compile(r"[A-Za-z0-9_-]{2,40}")


def redirect_page(to_url, note):
    u = html.escape(to_url)
    return ('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex,follow"><link rel="canonical" href="%s"><meta http-equiv="refresh" content="0;url=%s">'
            '<title>%s</title><script>location.replace(%s)</script></head><body style="font-family:Tahoma,Arial,sans-serif;text-align:center;padding:40px">'
            '<p>%s</p><p><a href="%s">%s</a></p></body></html>') % (u, u, BRAND, json.dumps(to_url), html.escape(note), u, u)


def archived_page(code, a, by_cat, active_by_id, contact_list):
    url = SITE + "/p/" + code + "/"
    name = clean(a.get("n") or code, 140)
    img = a.get("img") if isinstance(a.get("img"), str) and a.get("img", "").startswith("https://") else LOGO
    cat = a.get("c") or ""
    ac = (a.get("d") == "ac") or code.upper().startswith("MK-")
    msg = "مرحبا، بدي اعرف إيمتى بيتوفّر: %s (%s)\n%s" % (name, code, url)
    wa = []
    for c in contact_list:
        w = c.get("where") or {}
        if (ac and not w.get("ac")) or ((not ac) and not w.get("elec")):
            continue
        num = re.sub(r"\D", "", c.get("phone") or "")
        if num:
            label = re.sub(r"^(فرع|قسم)\s+", "", no_flags(c.get("name") or ""))
            wa.append('<a class="wa" href="https://wa.me/%s?text=%s">%s بلّغني لما يتوفّر · %s</a>' % (num, urllib.parse.quote(msg), WA_SVG, html.escape(label)))
    rel = [q for q in by_cat.get(cat, [])][:6] if cat else []
    related = ""
    if rel:
        related = "<h2>منتجات مشابهة</h2><div class=\"rel\">" + "".join(
            '<a href="/p/%s/"><img src="%s" alt="%s">%s</a>' % (
                html.escape(q["code"]), html.escape(thumb_or_full(imgs_of(q)[0]) if imgs_of(q) else LOGO),
                html.escape(clean(q.get("name_ar") or q["code"], 110)), html.escape(clean(q.get("name_ar") or q["code"], 80)))
            for q in rel) + "</div>"
    body = ('<img class="hero" src="%s" alt="%s" width="800" height="800" style="filter:grayscale(.6);opacity:.85">'
            '<div class="in"><h1>%s</h1><span class="na">غير متوفر حالياً</span>%s'
            '<div class="contact"><span class="lb">تواصل معنا ليوصلك أول ما يتوفّر</span><div class="warow" style="flex-wrap:wrap">%s</div></div>'
            '<div class="more"><a class="go" href="%s">🛒 اكتشف منتجات أكثر</a></div></div>') % (
        html.escape(img), html.escape(name), html.escape(name), codes_html(code, None), "".join(wa), html.escape(STORE))
    return ('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s | %s</title><meta name="robots" content="noindex,follow"><link rel="icon" href="/icon-192.png"><style>%s</style></head><body>'
            '<header class="top"><a class="brand" href="%s" aria-label="%s"><img src="/pe-logo.webp?v=2" alt="%s" width="43" height="43"><span class="bl"><span class="l1">Petrapower</span><span class="l2">Energy</span></span></a><a class="all" href="%s">كل المنتجات</a></header>'
            '<main class="wrap"><article class="card">%s</article>%s</main><footer>%s · بيروت – لبنان · دمشق – سوريا</footer></body></html>') % (
        html.escape(name), BRAND, CSS, STORE, BRAND, BRAND, STORE, body, related, BRAND)


def old_links(rows, by_cat, contact_list, pdir):
    gone, arch = registry()
    live = {p["code"].upper() for p in rows}
    by_id = {p.get("id"): p for p in rows if p.get("id")}
    arch_by_id = {}
    n_arch = n_red = 0
    for code, a in arch.items():
        if not isinstance(a, dict) or not GOOD_CODE.fullmatch(code or "") or code.upper() in live:
            continue
        arch_by_id[a.get("id")] = code
        d = os.path.join(pdir, code)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(archived_page(code, a, by_cat, by_id, contact_list))
        n_arch += 1
    done = live | {c.upper() for c in arch_by_id.values()}
    for code, g in gone.items():
        if not isinstance(g, dict) or not GOOD_CODE.fullmatch(code or "") or code.upper() in done:
            continue
        tid = g.get("to") or g.get("id")
        tgt = by_id.get(tid)
        if tgt:
            to = SITE + "/p/" + tgt["code"] + "/" + (("?was=" + code) if g.get("to") else "")
            note = "هذا المنتج توقّف، وهيدا البديل." if g.get("to") else "هذا المنتج انتقل إلى صفحة جديدة."
        elif tid in arch_by_id:
            to, note = SITE + "/p/" + arch_by_id[tid] + "/", "هذا المنتج غير متوفر حالياً."
        else:
            to, note = STORE, "هذا المنتج توقّف. تفضّل شوف باقي منتجاتنا."
        d = os.path.join(pdir, code)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(redirect_page(to, note))
        done.add(code.upper())
        n_red += 1
    print("old links: %d archived pages, %d redirects" % (n_arch, n_red))



# ---------------------------------------------------------------- V291: category pages for Google (/c/<slug>/)
# One page per main section (القواطع, الكونتاكتورات...) and per sub-section, built from the same data as the home page.
# The store (/shop/) is untouched; home tiles, «عرض الكل» and the product-page category link now open these pages.
CAT_SLUGS = {
    "القواطع": "breakers", "الكونتاكتورات": "contactors", "الحمايات والتحكّم": "protection-control",
    "مفاتيح التحويل والعزل": "isolators-ats", "القياس والعدادات": "meters", "الفيوزات": "fuses",
    "الكوسات والأدوات": "lugs-tools",
    "قواطع صغيرة MCB – AC": "mcb-ac", "قواطع صغيرة MCB – DC": "mcb-dc", "قواطع صناعية MCCB – DC": "mccb-dc",
    "قواطع ذكية Smart MCB – AC / DC": "smart-mcb", "كونتاكتور مودولار (Contactor)": "modular-contactors",
    "كونتاكتورات تحكّم · صناعي": "industrial-contactors", "حساسات ضوئية (فوتوسيل)": "photocell",
    "بروتكشن 3 فاز · سنجل فاز – حماية فولتاج": "voltage-protectors",
    "ريليه حماية 3 فاز – مع نيوترال · بدون نيوترال": "phase-protection-relays", "تايمرات – ريليه وقت": "timers",
    "أيزوليتر DC (مفاتيح عزل)": "dc-isolators", "ATS تلقائي / يدوي": "ats",
    "أجهزة القياس والفحص – أفوميتر · كلامب ميتر": "testers-multimeters",
    "عدادات تابلو – فولتميتر · أمبيرميتر · ملتيميتر": "panel-meters", "بورد فيوز 1000V_DC": "dc-fuse-boards",
    "بورد فيوز AC": "ac-fuse-boards", "فيوزات DC": "dc-fuses",
    "كوسات وأطراف كابلات – أنبوبي بلاستيك · نحاس · ألمنيوم": "cable-lugs",
    "كبّاسات وأدوات تركيب – MC4 · كوسات أنبوبي · مشكّل": "crimping-tools",
}
SHIP = "التوصيل لكل لبنان وسوريا."
CAT_INFO = {  # main section -> (Latin tag line, intro written with the words customers search for)
    "القواطع": ("MCB · MCCB · Smart MCB",
               "قواطع كهربائية (دجنتير) أصلية من GEYA لحماية التابلوهات المنزلية والتجارية وأنظمة الطاقة الشمسية: قواطع AC للكهربا العادية، وقواطع DC للألواح الشمسية، مفرد · مجوز · ثلاثي · رباعي، من 6A لـ 63A، وقواطع صناعية MCCB وقواطع ذكية WiFi."),
    "الكونتاكتورات": ("Modular · Control · Industrial Contactors",
                      "كونتاكتورات (كونتكتير) أصلية: كونتاكتور مودولار على السكة للتابلوهات المنزلية وأنظمة الطاقة الشمسية، وكونتاكتورات تحكّم وصناعية للمحركات والمضخات، بتلامسات NO و NC."),
    "الحمايات والتحكّم": ("Voltage Protector · Phase Relay · Timer · Photocell",
                          "حمايات فولتاج (بروتكشن، ساعة حماية فولتاج، أوفرلود) سنجل فاز و3 فاز، وريليه حماية فازات مع نيوترال وبدون نيوترال، وتايمرات (ريليه وقت)، وحساسات ضوئية (فوتوسيل) لحماية الأجهزة والتحكّم بالإنارة."),
    "مفاتيح التحويل والعزل": ("DC Isolator · ATS",
                              "مفاتيح عزل DC (أيزوليتر) للألواح الشمسية، ومفاتيح تحويل ATS تلقائية ويدوية بين الكهربا والمولّد والطاقة الشمسية."),
    "القياس والعدادات": ("Multimeter · Clamp Meter · Panel Meters",
                         "أجهزة قياس وفحص (أفوميتر، كلامب ميتر)، وعدادات تابلو على السكة (ساعة فولت، ساعة أمبير، ملتيميتر) سنجل فاز و3 فاز."),
    "الفيوزات": ("DC Fuse · Fuse Holder 1000V DC",
                 "فيوزات DC وبورد فيوز (قاعدة فيوز) 1000V DC لأنظمة الطاقة الشمسية، وبورد فيوز AC للتابلوهات."),
    "الكوسات والأدوات": ("Cable Lugs · Ferrules · Crimping Tools",
                         "كوسات وأطراف كابلات (أنبوبي بلاستيك، نحاس، ألمنيوم)، وكبّاسات وأدوات تركيب (كبّاس MC4، كبّاس كوسات أنبوبي) للتابلوهات والطاقة الشمسية."),
}
CAT_URL = {}  # category / main-section name -> page URL (only names that got a page)

CAT_CSS = """.bc{font-size:13px;color:#7a6a45;margin:12px 2px 2px}.bc a{color:#9a7b2c}
h1.cp{font-size:22px;line-height:1.5;margin:4px 2px 2px;font-weight:800}.tg{direction:ltr;text-align:right;font-weight:700;color:#9a7b2c;margin:0 2px 6px;font-size:14px}
.intro{font-size:14px;color:#444;margin:0 2px 12px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px}.chips a{background:#fff;border:1.5px solid #d9c38a;border-radius:20px;padding:5px 12px;font-size:13px;font-weight:700}.chips a.on{background:#c9a23a;color:#fff;border-color:#c9a23a}
.pc i.ask{color:#7a6a45;font-style:normal;font-weight:700}"""


def cat_slug(name):
    import hashlib
    return CAT_SLUGS.get(name) or ("c" + hashlib.md5(name.encode("utf-8")).hexdigest()[:8])


def cat_card(p):
    name = clean(p.get("name_ar") or p["code"], 140)
    a, _, b = name.partition(" – ")
    m = money(p.get("price"))
    return '<a class="pc" href="/p/%s/"><img src="%s" alt="%s" width="150" height="150" loading="lazy"><b>%s</b><small dir="ltr">%s</small>%s</a>' % (
        html.escape(p["code"]), html.escape(thumb_or_full(imgs_of(p)[0])), html.escape(name), html.escape(a),
        html.escape(b or p["code"]), ('<i>%s $</i>' % m) if m else '<i class="ask">اطلب السعر</i>')


def build_categories(pub, contact_list):
    """writes /c/<slug>/ pages; returns their URLs for the sitemap"""
    elec = [p for p in pub if not is_ac(p) and imgs_of(p)]
    cats = {}
    for p in elec:
        c = p.get("category_name") or ""
        if c:
            cats.setdefault(c, []).append(p)
    pages, used = [], set()   # (name, products, parent name or None, sibling names)
    for gname, gcats in groups():
        subs = [c for c in gcats if c in cats]
        used.update(subs)
        if not subs:
            continue
        if len(subs) == 1:
            pages.append((gname, cats[subs[0]], None, [], subs[0]))
        else:
            pages.append((gname, [p for c in subs for p in cats[c]], None, subs, None))
            for c in subs:
                pages.append((c, cats[c], gname, subs, None))
    for c, ps in cats.items():
        if c not in used:
            pages.append((c, ps, None, [], None))
    CAT_URL.clear()
    for name, _, _, _, alias in pages:
        CAT_URL[name] = SITE + "/c/" + cat_slug(name) + "/"
        if alias:
            CAT_URL[alias] = CAT_URL[name]
    lb = phone_for(contact_list, "961", "+961 76 685 783")
    sy = phone_for(contact_list, "963", "+963 957 320 372")
    lbn, syn = re.sub(r"\D", "", lb), re.sub(r"\D", "", sy)
    cdir = os.path.join(ROOT, "c")
    shutil.rmtree(cdir, ignore_errors=True)
    urls = []
    for name, ps, parent, sibs, alias in pages:
        ps = sorted(ps, key=lambda p: p.get("code") or "")
        url = CAT_URL[name]
        top = parent or name
        tag, intro = CAT_INFO.get(top, ("", ""))
        if parent:
            intro = "%s من %s: %s، بأسعار واضحة وطلب مباشر عبر واتساب." % (name, BRAND, arabic_count(len(ps)))
        elif not intro:
            intro = "%s من %s: %s، بأسعار واضحة وطلب مباشر عبر واتساب." % (name, BRAND, arabic_count(len(ps)))
        intro = intro + " " + SHIP
        crumbs = [("الرئيسية", SITE + "/")] + ([(parent, CAT_URL[parent])] if parent else []) + [(name, url)]
        bc = " › ".join(('<a href="%s">%s</a>' % (html.escape(u), html.escape(n))) if u != url else html.escape(n) for n, u in crumbs)
        chips = ""
        if sibs:
            allu = CAT_URL[top]
            chips = '<div class="chips">%s%s</div>' % (
                '<a%s href="%s">الكل (%d)</a>' % (' class="on"' if not parent else "", html.escape(allu), sum(len(cats[c]) for c in sibs)),
                "".join('<a%s href="%s">%s</a>' % (' class="on"' if c == name else "", html.escape(CAT_URL[c]), html.escape(c)) for c in sibs))
        title = "%s%s – %s" % (name, (" " + tag) if tag and not parent else "", BRAND)
        desc = clean(intro, 160)
        msg = urllib.parse.quote("مرحبا، بدي استفسر عن %s\n%s" % (name, url))
        ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]},
              {"@context": "https://schema.org", "@type": "CollectionPage", "name": name, "url": url, "description": desc,
               "inLanguage": "ar", "isPartOf": {"@type": "WebSite", "name": BRAND, "url": SITE + "/"},
               "mainEntity": {"@type": "ItemList", "numberOfItems": len(ps), "itemListElement": [
                   {"@type": "ListItem", "position": i + 1, "url": SITE + "/p/" + p["code"] + "/"} for i, p in enumerate(ps)]}}]
        ldj = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
        page = """<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#000000">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{brand}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{ogimg}">
<meta property="og:url" content="{url}">
<link rel="canonical" href="{url}">
<link rel="icon" href="/icon-192.png">
<link rel="preload" href="/fonts/noto-sans-arabic-arabic-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<script type="application/ld+json">{ld}</script>
<style>{font}{css}{ccss}</style>
</head><body>
<header class="top"><a class="brand" href="/" aria-label="{brand}"><img src="/pe-logo.webp?v=2" alt="{brand}" width="43" height="43"><span class="bl"><span class="l1">Petrapower</span><span class="l2">Energy</span></span></a><a class="all" href="{store}">🛒 كل المنتجات</a></header>
<main class="wrap">
<div class="bc">{bc}</div>
<h1 class="cp">{h1}</h1>{tag}
<p class="intro">{intro}</p>
{chips}<div class="p3">{grid}</div>
<div class="more"><a class="go" href="{store}">🛒 اكتشف منتجات أكثر</a></div>
</main>
<footer><b>{brand}</b><div class="fw"><div class="fb"><a href="https://wa.me/{lbn}?text={msg}" aria-label="واتساب – بيروت">{wasvg} بيروت – لبنان</a><a class="tl" href="tel:+{lbn}">فرعنا في لبنان</a></div><div class="fb"><a href="https://wa.me/{syn}?text={msg}" aria-label="واتساب – دمشق">{wasvg} دمشق – القزاز – سوريا</a><a class="tl" href="tel:+{syn}">فرعنا في سوريا</a></div></div>{mail}<a href="{store}">petrapowerstore.com</a></footer>
<script defer src="/v.js?1" data-pp400></script>
</body></html>
""".format(title=html.escape(title), desc=html.escape(desc), brand=BRAND, ogimg=OG_IMG, url=html.escape(url), ld=ldj,
               font=FONT_CSS, css=HOME_CSS, ccss=CAT_CSS, store=html.escape(STORE), bc=bc, h1=html.escape(name),
               tag=('<div class="tg">%s</div>' % html.escape(tag)) if tag and not parent else "", intro=html.escape(intro),
               chips=chips, grid="".join(cat_card(p) for p in ps), lbn=lbn, syn=syn, lb=html.escape(lb), sy=html.escape(sy),
               msg=msg, wasvg=WA_SVG, mail=MAIL_LINK)
        d = os.path.join(cdir, cat_slug(name))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(page)
        urls.append((url, max((p.get("updated_at") or "")[:10] for p in ps) or None))
    return urls


def main():
    rows = [p for p in products() if re.fullmatch(r"[A-Za-z0-9_-]{2,40}", (p.get("code") or "").strip())]
    for p in rows:
        p["code"] = p["code"].strip()
    contact_list = contacts()
    reviews()
    pub = [p for p in rows if complete(p)]
    print("google: %d complete products, %d unfinished (noindex): %s" % (len(pub), len(rows) - len(pub),
          ", ".join(p["code"] for p in rows if not complete(p))))
    by_cat = {}
    for p in pub:
        by_cat.setdefault(p.get("category_name") or "", []).append(p)
    cat_urls = build_categories(pub, contact_list)  # V291 (fills CAT_URL used by product pages + home)
    pdir = os.path.join(ROOT, "p")
    shutil.rmtree(pdir, ignore_errors=True)
    urls = [(SITE + "/", None)] + cat_urls  # V402: / is the store now, /shop/ points to it (canonical)
    for p in rows:
        d = os.path.join(pdir, p["code"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(build_page(p, by_cat, contact_list))
        if complete(p):
            urls.append((SITE + "/p/" + p["code"] + "/", (p.get("updated_at") or "")[:10] or None, imgs_of(p)))
    old_links(rows, by_cat, contact_list, pdir)  # V247: hidden + deleted / moved codes never 404
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for u, lm, *im in urls:
        pics = "".join("<image:image><image:loc>%s</image:loc></image:image>" % html.escape(x) for x in (im[0] if im else []))
        sm.append("<url><loc>%s</loc>%s%s</url>" % (html.escape(u), ("<lastmod>%s</lastmod>" % lm) if lm else "", pics))
    sm.append("</urlset>")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(sm) + "\n")
    build_home(pub, contact_list)
    print("built", len(rows), "product pages + home + sitemap")


if __name__ == "__main__":
    main()
