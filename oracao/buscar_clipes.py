#!/usr/bin/env python3
"""ORACAO DA NOITE (piloto isolado): ingere a voz e busca clipes REAIS de paisagem.
Sem gasto, nada aprovado, nada publicado. Saida: pasta OUT com voz.mp3, voz_info.txt,
candidatos.json e amostras (jpg de 4 quadros) por candidato."""
import time, json, os, re, subprocess, sys, urllib.parse, urllib.request, html
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
UA = {"User-Agent": "VNC-oracao-piloto/1.0 (https://github.com/BORELLITO/historia-no-chao-render)"}
cfg = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)

def get(url, binary=False, timeout=60):
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)
    d = r.read(); return d if binary else d.decode("utf-8", "replace")

def run(a): return subprocess.run(a, capture_output=True, text=True)

# 1) voz
if cfg.get("voz_url"):
    open(f"{out}/voz.mp3", "wb").write(get(cfg["voz_url"], True))
    e = run([FF, "-i", f"{out}/voz.mp3", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    dur = re.findall(r"Duration: (\d+):(\d+):([\d.]+)", e)
    d = int(dur[0][0])*3600+int(dur[0][1])*60+float(dur[0][2]) if dur else -1
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    open(f"{out}/voz_info.txt", "w").write(f"duracao_s={d}\nLUFS_integrado={lufs[-1] if lufs else '?'}\n")
    print("VOZ", d, lufs[-1:] )

# 2) Wikimedia Commons: videos, licenca conferida
OK_LIC = re.compile(r"^(cc0|public domain|pd|cc[- ]by(?!-sa)|cc-by-4\.0|cc-by-3\.0|cc-by-2\.0)", re.I)
cands = []
for q in cfg.get("queries", []):
    api = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6"
           f"&gsrlimit=15&gsrsearch={urllib.parse.quote('filetype:video ' + q)}"
           "&prop=imageinfo&iiprop=url|size|mime|extmetadata|mediatype")
    try:
        pages = json.loads(get(api)).get("query", {}).get("pages", {})
    except Exception as ex:
        print("ERRO busca", q, ex); continue
    for p in pages.values():
        ii = (p.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "")
        dur = ii.get("duration") or 0
        if not OK_LIC.match(lic.strip()): continue
        if ii.get("width", 0) < 1280 or not (6 <= dur <= 120): continue
        if ii.get("size", 0) > 120_000_000: continue
        cands.append({"fonte": "commons", "q": q, "titulo": p["title"], "url": ii["url"], "pagina": ii.get("descriptionurl"),
                      "w": ii["width"], "h": ii["height"], "dur": dur, "licenca": lic,
                      "autor": re.sub("<[^>]+>", "", md.get("Artist", {}).get("value", ""))[:80],
                      "mb": round(ii["size"]/1e6, 1)})
seen = set(); uniq = []
for c in cands:
    if c["url"] not in seen: seen.add(c["url"]); uniq.append(c)
cands = uniq[: cfg.get("max", 24)]

# 3) Mixkit (licenca propria gratuita): so lista, tentativa
for tag in cfg.get("mixkit", []):
    try:
        t = get(f"https://mixkit.co/free-stock-video/{tag}/")
        for m in list(dict.fromkeys(re.findall(r'https://assets\.mixkit\.co/[^"\' ]+?\.mp4', t)))[:8]:
            cands.append({"fonte": "mixkit", "q": tag, "url": m, "licenca": "Mixkit Free Video License (conferir pagina)", "pagina": f"https://mixkit.co/free-stock-video/{tag}/"})
    except Exception as ex:
        print("MIXKIT falhou", tag, ex)

# 3b) Mixkit por id (escolhidos no repo privado: livres, sem reuso): acha a melhor resolucao que existe (1080 > 720 > 360) e amostra
for vid in cfg.get("mixkit_ids", []):
    for res in ("1080", "720", "360"):
        u = f"https://assets.mixkit.co/videos/{vid}/{vid}-{res}.mp4"
        try:
            urllib.request.urlopen(urllib.request.Request(u, headers={**UA, "Range": "bytes=0-1"}), timeout=30).read(2)
            cands.append({"fonte": "mixkit", "q": f"id {vid}", "id": vid, "res": res, "url": u, "licenca": "Mixkit Free Video License (conferir pagina)", "pagina": f"https://mixkit.co/free-stock-video/{vid}/"}); break
        except Exception:
            continue

# 3c) AUTO: escolhe ids Mixkit livres do banco medido (repo privado), sem reuso, e CONFERE a licenca por pagina (descarta Restricted)
auto = cfg.get("mixkit_auto")
if auto:
    try:
        bank = json.loads(get("https://raw.githubusercontent.com/BORELLITO/verbo-no-chao-privado/main/data/vnc_banco_medido.json", False))
        reg = json.loads(get("https://raw.githubusercontent.com/BORELLITO/verbo-no-chao-privado/main/contracts/vnc_clip_registry_v1.json", False))
        usados = set()
        for _d in reg.get("episodes", {}).values():
            for _c in list(_d.get("used", [])) + [x for _l in _d.get("discarded_versions", {}).values() for x in _l]:
                if str(_c.get("source")).lower() == "mixkit": usados.add(str(_c.get("id")))
        usados |= set(map(str, json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "usados_orando.json")))))
        excl = set(map(str, auto.get("excluir", [])))
        pick = []
        for tag in auto["tags"]:
            for vid in bank["mixkit"].get(tag, {}).get("ids", []):
                if vid not in usados and vid not in excl and vid not in pick: pick.append(vid)
        pick = pick[: auto.get("n", 40)]
        def _g(u):
            for k in range(5):
                try: return get(u, False)
                except Exception as e:
                    if "429" in str(e) or "503" in str(e): time.sleep(4 + 6 * k); continue
                    return ""
            return ""
        slugs = {}
        origem = {v: tg for tg in auto["tags"] for v in bank["mixkit"].get(tg, {}).get("ids", [])}
        for tag in dict.fromkeys(origem[v] for v in pick):
            for pg in (1, 2, 3):
                h = _g(f"https://mixkit.co/free-stock-video/{tag}/" + (f"?page={pg}" if pg > 1 else ""))
                for m in re.finditer(r'/free-stock-video/([a-z0-9][a-z0-9\-]*?)-(\d{1,7})/', h): slugs.setdefault(m.group(2), m.group(1))
                time.sleep(1.5)
        for vid in pick:
            s = slugs.get(vid)
            if not s: continue
            l = _g(f"https://mixkit.co/free-stock-video/{s}-{vid}/").lower(); time.sleep(1.2)
            if not ("mixkit stock video free license" in l or "/license/#videofree" in l) or "restricted license" in l: continue
            for res in ("1080", "720"):
                u = f"https://assets.mixkit.co/videos/{vid}/{vid}-{res}.mp4"
                try:
                    urllib.request.urlopen(urllib.request.Request(u, headers={**UA, "Range": "bytes=0-1"}), timeout=30).read(2)
                    cands.append({"fonte": "mixkit", "q": f"auto {vid}", "id": vid, "res": res, "url": u, "slug": s, "licenca": f"Mixkit Stock Video Free License (pagina conferida: mixkit.co/free-stock-video/{s}-{vid}/)", "pagina": f"https://mixkit.co/free-stock-video/{s}-{vid}/"}); break
                except Exception: continue
        print("AUTO escolhidos", len(pick), "com licenca ok", sum(1 for c in cands if str(c.get("q","")).startswith("auto")))
    except Exception as ex:
        print("AUTO falhou", ex)

# 4) amostras: baixa e tira 4 quadros
for i, c in enumerate(cands):
    f = f"{out}/c{i:02d}.mp4"
    try:
        open(f, "wb").write(get(c["url"], True, 180))
        r = run([FF, "-y", "-i", f, "-vf", "fps=1/3,scale=320:-1,tile=4x1", "-frames:v", "1", f"{out}/c{i:02d}.jpg"])
        c["amostra"] = f"c{i:02d}.jpg" if os.path.exists(f"{out}/c{i:02d}.jpg") else None
    except Exception as ex:
        c["erro"] = str(ex)[:120]
    finally:
        if os.path.exists(f) and os.path.getsize(f) > 0: os.remove(f)   # so jpg vai para a branch
json.dump(cands, open(f"{out}/candidatos.json", "w"), ensure_ascii=False, indent=1)
print("CANDIDATOS", len(cands))
