"""HNC EP01 - baixa CANDIDATAS de arte (curadoria), confere licenca/resolucao pela API oficial de cada acervo e gera folhas de contato numeradas.
Fontes: Cleveland Open Access API (CC0), Met Collection API (isPublicDomain), Wikimedia Commons API (LicenseShortName), Wellcome IIIF (PDM).
Nada e aprovado aqui: so material para QA visual. Uso: python voz/candidatas.py voz/candidatas.json /tmp/cand"""
import json, sys, time, urllib.request, urllib.parse, os, io, hashlib
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
UA = "VerboNoChaoHNC/0.2 (+https://github.com/BORELLITO/verbo-no-chao-privado; curadoria pontual)"
def get(u, b=False):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60) as r: d = r.read(80_000_000)
    return d if b else json.loads(d)
def resolve(c):
    f = c["fonte"]
    if f == "cleveland":
        d = get(f"https://openaccess-api.clevelandart.org/api/artworks/{c['ref']}")["data"]
        im = d["images"].get("print") or d["images"].get("web")
        return im["url"], d.get("share_license_status"), f"{im.get('width')}x{im.get('height')}", d.get("title")
    if f == "met":
        d = get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{c['ref']}")
        return d.get("primaryImage"), ("PD" if d.get("isPublicDomain") else "NAO-PD"), "?", d.get("title")
    if f == "commons":
        q = urllib.parse.urlencode({"action": "query", "titles": "File:" + c["ref"], "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 3000, "format": "json"})
        pg = list(get("https://commons.wikimedia.org/w/api.php?" + q)["query"]["pages"].values())[0]
        ii = pg["imageinfo"][0]; md = ii.get("extmetadata", {})
        lic = (md.get("LicenseShortName", {}).get("value", "?") + " | " + md.get("License", {}).get("value", "?"))
        return ii.get("thumburl") or ii["url"], lic, f"{ii['width']}x{ii['height']}", pg.get("title")
    if f == "busca":
        q = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrsearch": c["ref"] + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 12,
                                    "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 3000, "format": "json"})
        pgs = sorted(get("https://commons.wikimedia.org/w/api.php?" + q).get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
        pgs = [p for p in pgs if p.get("imageinfo") and p["imageinfo"][0]["width"] * p["imageinfo"][0]["height"] >= c.get("min_px", 2400 * 1500)]
        if not pgs: raise RuntimeError("busca sem resultado grande")
        pg = pgs[c.get("pos", 0)] if len(pgs) > c.get("pos", 0) else pgs[0]; ii = pg["imageinfo"][0]; md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "?") + " | " + md.get("License", {}).get("value", "?")
        return ii.get("thumburl") or ii["url"], lic, f"{ii['width']}x{ii['height']}", pg.get("title")
    if f == "nga":
        # NGA Open Data (CC0): published_images.csv liga o id do objeto (ref) ao IIIF da imagem publicada
        global _NGA
        if "_NGA" not in globals():
            import csv
            raw = get("https://raw.githubusercontent.com/NationalGalleryOfArt/opendata/main/data/published_images.csv", True).decode("utf-8", "replace")
            _NGA = {}
            for r in csv.DictReader(io.StringIO(raw)):
                if r.get("viewtype") == "primary": _NGA[r["depictstmsobjectid"]] = r
        r = _NGA.get(str(c["ref"]))
        if not r: return None, "NGA sem imagem publicada (nao open access)", "?", str(c["ref"])
        return r["iiifurl"] + "/full/!3000,3000/0/default.jpg", "CC0 (NGA Open Access)", f"{r.get('width')}x{r.get('height')}", r.get("assistivetext") or str(c["ref"])
    if f == "wellcome":
        return f"https://iiif.wellcomecollection.org/image/{c['ref']}/full/full/0/default.jpg", "PDM (API Wellcome)", "?", c["ref"]
    if f == "url":
        return c["ref"], c.get("lic", "?"), "?", c.get("titulo")
def main(lista, out):
    os.makedirs(out, exist_ok=True); C = json.load(open(lista))
    if isinstance(C, dict): C = json.load(open(C.get("lista", "voz/candidatas.json")))
    led = []; thumbs = []
    for n, c in enumerate(C, 1):
        row = {"n": n, **c}
        try:
            url, lic, res, tit = resolve(c); row.update(url=url, licenca=lic, resolucao_api=res, titulo_api=tit)
            if not url: raise RuntimeError("sem imagem")
            d = get(url, True); im = Image.open(io.BytesIO(d)).convert("RGB"); row.update(px=f"{im.width}x{im.height}", sha256=hashlib.sha256(d).hexdigest()[:16])
            im.thumbnail((2400, 2400)); im.save(f"{out}/C{n:02d}.jpg", quality=88)
            t = im.copy(); t.thumbnail((480, 300)); thumbs.append((n, t, c["cena"], c["titulo"][:38], lic[:30]))
        except Exception as e: row["erro"] = repr(e)[:200]
        led.append(row); print(json.dumps(row, ensure_ascii=False)[:300], flush=True); time.sleep(3)
    json.dump(led, open(f"{out}/ledger_candidatas.json", "w"), ensure_ascii=False, indent=1)
    ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15); fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    for p in range(0, len(thumbs), 12):
        sh = Image.new("RGB", (4 * 490, 3 * 350), (20, 20, 20)); dr = ImageDraw.Draw(sh)
        for k, (n, t, cena, tit, lic) in enumerate(thumbs[p:p + 12]):
            x, y = (k % 4) * 490 + 5, (k // 4) * 350 + 5; sh.paste(t, (x + (480 - t.width) // 2, y))
            dr.text((x, y + 304), f"C{n:02d} cena {cena}  {tit}", font=ft, fill=(255, 230, 160)); dr.text((x, y + 324), lic, font=fs, fill=(200, 200, 200))
        sh.save(f"{out}/FOLHA_{p // 12 + 1}.jpg", quality=85)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
