"""Busca no Met Open Access (CC0) por artefatos: imprime id|titulo|cultura|periodo|dept|WxH(aprox)|url. Somente leitura."""
import json, sys, time, urllib.parse, urllib.request
UA = "VerboNoChaoHNC/0.3 (+https://github.com/BORELLITO/historia-no-chao-render; descoberta pontual)"
def get(u):
    for k in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=40))
        except Exception as e: print("erro", repr(e)[:100]); time.sleep(6)
    return {}
for q in json.load(open(sys.argv[1])):
    print("\n### ", q["q"]); time.sleep(1.5)
    r = get("https://collectionapi.metmuseum.org/public/collection/v1/search?" + urllib.parse.urlencode({"q": q["q"], "hasImages": "true", "isPublicDomain": "true"}))
    ids = (r.get("objectIDs") or [])[: q.get("n", 8)]
    for i in ids:
        time.sleep(0.8); d = get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{i}")
        if not d or not d.get("isPublicDomain"): continue
        print(f"MET{i}|{d.get('title')}|{d.get('culture')}|{d.get('period') or d.get('objectDate')}|{d.get('department')}|{d.get('medium')}|{d.get('primaryImage')}")
