"""Busca trilhas do Mixkit (Mixkit License: gratis, uso comercial, sem atribuicao) para o prototipo. Le a pagina, confere o marcador de licenca,
acha o mp3 e baixa para hnc/quarentena/MUS-MK-<slug>.mp3. 25 s entre arquivos; para no 403/429. Uso: python voz/musica_mixkit.py slug1 slug2 ..."""
import re, sys, time, urllib.request, urllib.error, hashlib, json, os
UA = "VerboNoChaoHNC/0.1 (+https://github.com/BORELLITO/verbo-no-chao-privado; uso pontual, 4 arquivos)"
def get(u, b=False):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=45) as r: d = r.read(40_000_000)
    return d if b else d.decode("utf-8", "replace")
os.makedirs("hnc/quarentena", exist_ok=True); led = []
for arg in sys.argv[1:]:
    slug, _, mid = arg.partition('=')
    try:
        pg = get(f"https://mixkit.co/free-stock-music/{slug}/")
        ok = "mixkit license" in pg.lower()
        m = re.findall(r'https://assets\.mixkit\.co/[^"\' <>]+?\.mp3', pg)
        if mid: m = [u for u in m if u.endswith(f"/{mid}.mp3")]  # a pagina lista tambem faixas relacionadas: so a do id pedido
        led.append({"slug": slug, "licenca_ok": ok, "mp3": m[:2]})
        if ok and m:
            d = get(m[0], True); fn = f"hnc/quarentena/MUS-MK-{slug}.mp3"; open(fn, "wb").write(d)
            led[-1].update(arquivo=fn, bytes=len(d), sha256=hashlib.sha256(d).hexdigest())
    except urllib.error.HTTPError as e:
        led.append({"slug": slug, "erro": f"HTTP {e.code}"}); 
        if e.code in (403, 429): break
    except Exception as e: led.append({"slug": slug, "erro": repr(e)[:150]})
    time.sleep(25)
json.dump(led, open("/tmp/ledger_musica.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(led, ensure_ascii=False, indent=1))
