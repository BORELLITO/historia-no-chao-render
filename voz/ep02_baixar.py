"""EP02: baixa as obras (fontes em voz/ep02_fontes.json), salva <ID>.jpg e gera folhas de contato COM ID.
Uso: python voz/ep02_baixar.py OUT [ID1,ID2,...]   (sem lista = todas as specs + alternativas)"""
import json, sys, io, os, time, hashlib, urllib.parse
sys.path.insert(0, "voz")
from candidatas import resolve, get
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
out = sys.argv[1]; only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
os.makedirs(out, exist_ok=True)
F = json.load(open("voz/ep02_fontes.json")); jobs = []
for i, s in F["specs"].items(): jobs.append((i, s))
for i, lst in F["alternativas"].items():
    for k, s in enumerate(lst, 1): jobs.append((f"{i}__a{k}", s))
if only: jobs = [j for j in jobs if j[0] in only]
def commons_prefixo(ref):
    # fallback: ref truncado -> procura por prefixo
    pref = ref[:55]
    q = urllib.parse.urlencode({"action": "query", "list": "allpages", "apnamespace": 6, "apprefix": pref, "aplimit": 20, "format": "json"})
    r = get("https://commons.wikimedia.org/w/api.php?" + q)["query"]["allpages"]
    tail = ref.rsplit(".", 1)[0][-12:]
    c = [p["title"][5:] for p in r]
    return c[0] if len(c) == 1 else next((t for t in c if tail in t), c[0] if c else None)
led = []; th = []
for n, (i, s) in enumerate(jobs, 1):
    row = {"id": i, **s}
    try:
        try: url, lic, res, tit = resolve(s)
        except Exception as e:
            if s["fonte"] != "commons": raise
            alt = commons_prefixo(s["ref"]); row["ref_corrigido"] = alt
            url, lic, res, tit = resolve({**s, "ref": alt})
        if not url: raise RuntimeError("sem imagem")
        d = get(url, True); im = Image.open(io.BytesIO(d)).convert("RGB")
        if max(im.size) > 4200: r = 4200 / max(im.size); im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
        im.save(f"{out}/{i}.jpg", quality=92)
        row.update(url=url, licenca=lic, px=f"{im.width}x{im.height}", titulo_api=tit, sha256=hashlib.sha256(d).hexdigest()[:16])
        t = im.copy(); t.thumbnail((480, 300)); th.append((i, t, f"{im.width}x{im.height}", (lic or "")[:34]))
    except Exception as e: row["erro"] = repr(e)[:220]
    led.append(row); print(json.dumps({k: v for k, v in row.items() if k != "url"}, ensure_ascii=False)[:330], flush=True); time.sleep(2)
json.dump(led, open(f"{out}/ledger_ep02_obras.json", "w"), ensure_ascii=False, indent=1)
ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14); fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
for p in range(0, len(th), 12):
    sh = Image.new("RGB", (4 * 490, 3 * 350), (20, 20, 20)); dr = ImageDraw.Draw(sh)
    for k, (i, t, px, lic) in enumerate(th[p:p + 12]):
        x, y = (k % 4) * 490 + 5, (k // 4) * 350 + 5; sh.paste(t, (x + (480 - t.width) // 2, y))
        dr.text((x, y + 304), i[:44], font=ft, fill=(255, 230, 160)); dr.text((x, y + 324), f"{px}  {lic}", font=fs, fill=(200, 200, 200))
    sh.save(f"{out}/FOLHA_{p // 12 + 1}.jpg", quality=85)
print("ok", sum(1 for r in led if "erro" not in r), "de", len(led))
