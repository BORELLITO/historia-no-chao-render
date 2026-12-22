"""Busca no Cleveland Museum of Art Open Access (CC0) por artefatos: imprime id|titulo|cultura|data|tipo|WxH|url. Somente leitura."""
import json, sys, time, urllib.parse, urllib.request
UA = "VerboNoChaoHNC/0.3 (+https://github.com/BORELLITO/historia-no-chao-render; descoberta pontual)"
def get(u):
    for k in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=40))
        except Exception as e: print("erro", repr(e)[:100]); time.sleep(5)
    return {}
for q in json.load(open(sys.argv[1])):
    print("\n### ", q["q"]); time.sleep(1)
    r = get("https://openaccess-api.clevelandart.org/api/artworks/?" + urllib.parse.urlencode({"q": q["q"], "has_image": 1, "cc0": 1, "limit": q.get("n", 8)}))
    for d in r.get("data", []):
        im = (d.get("images") or {}).get("print") or {}
        print(f"CLE|{d.get('accession_number')}|{d.get('title')}|{d.get('culture')}|{d.get('creation_date')}|{d.get('type')}|{im.get('width')}x{im.get('height')}|{im.get('url')}")
