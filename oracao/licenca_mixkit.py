import json, re, sys, time, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
def get(u):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode("utf8", "ignore")
        except Exception as e:
            time.sleep(2 + 2 * i)
    return ""
cfg = json.load(open(sys.argv[1])); out = {}
slugs = {}
for tag in cfg["tags"]:
    for page in (1, 2, 3):
        h = get(f"https://mixkit.co/free-stock-video/{tag}/" + (f"?page={page}" if page > 1 else ""))
        for m in re.finditer(r'/free-stock-video/([a-z0-9][a-z0-9\-]*?)-(\d{1,7})/', h):
            slugs.setdefault(m.group(2), m.group(1))
        time.sleep(1)
for vid in cfg["ids"]:
    s = slugs.get(vid)
    if not s:
        out[vid] = {"ok": False, "motivo": "slug nao achado"}; continue
    u = f"https://mixkit.co/free-stock-video/{s}-{vid}/"; h = get(u); l = h.lower()
    free = "mixkit stock video free license" in l or "/license/#videofree" in l
    restr = "restricted license" in l
    out[vid] = {"ok": bool(free and not restr), "free": free, "restricted": restr, "slug": s, "pagina": u}
    time.sleep(1)
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(json.dumps(out, indent=1))
