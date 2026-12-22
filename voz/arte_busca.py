"""Busca de obras de dominio publico/CC0 para os Shorts (leitura): Cleveland Open Access (CC0), Art Institute of Chicago (CC0) e Wikimedia Commons (so PD/CC0).
Uso: python voz/arte_busca.py run/arte_q.json OUTDIR   -> folhas de contato (uma por consulta) + cand.json com fonte, titulo, autor, licenca, url do arquivo grande."""
import json, sys, time, io, re, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
UA = "VerboNoChaoShorts/0.1 (+https://github.com/BORELLITO/historia-no-chao-render; busca pontual de obras livres)"
Q = json.load(open(sys.argv[1])); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
def get(u, binary=False, tries=3):
    for k in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=30).read()
            return r if binary else json.loads(r)
        except Exception as e:
            print("erro", u[:90], repr(e)[:80]); time.sleep(4)
    return None
def cleveland(q, n):
    j = get("https://openaccess-api.clevelandart.org/api/artworks/?" + urllib.parse.urlencode({"q": q, "has_image": 1, "cc0": 1, "limit": n}))
    for a in (j or {}).get("data", []):
        im = (a.get("images") or {}).get("web") or {}
        if not im.get("url"): continue
        big = ((a.get("images") or {}).get("print") or im)
        yield {"src": "cleveland", "id": str(a.get("accession_number")), "title": a.get("title"), "artist": ", ".join(c.get("description", "") for c in (a.get("creators") or []))[:60], "date": a.get("creation_date"), "lic": "CC0", "thumb": im["url"], "full": big.get("url") or im["url"], "w": big.get("width") or im.get("width"), "h": big.get("height") or im.get("height")}
def aic(q, n):
    j = get("https://api.artic.edu/api/v1/artworks/search?" + urllib.parse.urlencode({"q": q, "query[term][is_public_domain]": "true", "fields": "id,title,artist_display,date_display,image_id,thumbnail,medium_display", "limit": n}))
    for a in (j or {}).get("data", []):
        if not a.get("image_id"): continue
        th = a.get("thumbnail") or {}
        yield {"src": "aic", "id": str(a["id"]), "title": a.get("title"), "artist": (a.get("artist_display") or "").split("\n")[0][:60], "date": a.get("date_display"), "lic": "CC0 (public domain)", "thumb": f"https://www.artic.edu/iiif/2/{a['image_id']}/full/400,/0/default.jpg", "full": f"https://www.artic.edu/iiif/2/{a['image_id']}/full/1686,/0/default.jpg", "w": th.get("width"), "h": th.get("height")}
def commons(q, n):
    for _k in range(7):
        j = get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrsearch": q, "gsrlimit": n, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 400, "iiextmetadatafilter": "LicenseShortName|Artist"}))
        if not (j and "error" in j): break
        print("DEBUG commons erro, retry", _k, str(j)[:100], flush=True); time.sleep(12 * (_k + 1))
    time.sleep(3)
    pgs = ((j or {}).get("query", {}).get("pages", {})); print("DEBUG commons", repr(q), "paginas", len(pgs), "resp_keys", list((j or {}).keys()), str(j)[:200] if not pgs else "", flush=True)
    from collections import Counter
    print("DEBUG lic", dict(Counter((((p.get("imageinfo") or [{}])[0].get("extmetadata") or {}).get("LicenseShortName") or {}).get("value", "?") + "|" + str((p.get("imageinfo") or [{}])[0].get("mime")) for p in pgs.values())), flush=True)
    for p in sorted(pgs.values(), key=lambda x: x.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]; lic = ii.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "")
        ll = lic.lower()
        if not (ll.startswith("cc0") or ll.startswith("public domain") or ll.startswith("pd") or ll.startswith("cc-zero") or "public domain" in ll) or not str(ii.get("mime", "")).startswith("image/jpeg"): continue
        yield {"src": "commons", "id": p["title"].replace("File:", ""), "title": p["title"].replace("File:", "")[:80], "artist": re.sub("<[^>]+>", "", ii.get("extmetadata", {}).get("Artist", {}).get("value", ""))[:40], "date": "", "lic": lic, "thumb": ii.get("thumburl"), "full": ii.get("url"), "w": ii.get("width"), "h": ii.get("height")}
def wellcome(q, n):
    j = get("https://api.wellcomecollection.org/catalogue/v2/images?" + urllib.parse.urlencode({"query": q, "pageSize": n, "locations.license": "pdm,cc-0"}))
    for r in (j or {}).get("results", []):
        loc = next((l for l in (r.get("locations") or []) if "iiif" in str(l.get("url", ""))), None)
        if not loc: continue
        lid = (loc.get("license") or {}).get("id", ""); base = loc["url"].replace("/info.json", "")
        if lid not in ("pdm", "cc-0"): continue
        src = r.get("source") or {}
        yield {"src": "wellcome", "id": r["id"], "title": src.get("title"), "artist": "", "date": "", "lic": "CC0" if lid == "cc-0" else "Public Domain Mark", "thumb": base + "/full/!400,400/0/default.jpg", "full": base + "/full/!2400,2400/0/default.jpg", "w": None, "h": None}
F = {"cleveland": cleveland, "aic": aic, "commons": commons, "wellcome": wellcome}
try: FT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
except Exception: FT = ImageFont.load_default()
allc = {}; T0 = time.time()
for qi, q in enumerate(Q["queries"]):
    if time.time() - T0 > 1500: print("orcamento de tempo esgotado em", q["q"]); break
    tag = q["tag"]; cands = []
    for s in q.get("sources", Q.get("sources", ["cleveland", "aic"])):
        try: cands += list(F[s](q["q"], q.get("n", 10)))
        except Exception as e: print("falha", s, q["q"], repr(e)[:80])
        time.sleep(0.6)
    cands = [c for c in cands if c.get("thumb")][:q.get("max", 24)]
    tiles = []
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex: bs = list(ex.map(lambda c: get(c["thumb"], True, 2), cands))
    for k, (c, b) in enumerate(zip(cands, bs)):
        if not b: continue
        try: im = Image.open(io.BytesIO(b)).convert("RGB")
        except Exception: continue
        c["k"] = f"{tag}-{k:02d}"; im.thumbnail((300, 300)); t = Image.new("RGB", (310, 345), (24, 22, 20)); t.paste(im, ((310 - im.width) // 2, 4))
        d = ImageDraw.Draw(t); d.text((6, 306), f"{c['k']} {c['src'][:3]} {c.get('w')}x{c.get('h')}", fill=(240, 200, 120), font=FT); d.text((6, 324), (c["title"] or "")[:40], fill=(230, 230, 230), font=FT); tiles.append(t)
    allc[tag] = cands
    if tiles:
        cols = 5; rows = (len(tiles) + cols - 1) // cols; sh = Image.new("RGB", (cols * 310, rows * 345), (12, 12, 12))
        for i, t in enumerate(tiles): sh.paste(t, ((i % cols) * 310, (i // cols) * 345))
        sh.save(OUT / f"{tag}.jpg", quality=78)
    print("consulta", q["q"], "->", len(tiles), round(time.time() - T0), "s", flush=True)
json.dump(allc, open(OUT / "cand.json", "w"), ensure_ascii=False, indent=1)
