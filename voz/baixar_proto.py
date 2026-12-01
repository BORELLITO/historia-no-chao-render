"""Baixa as obras do prototipo para hnc/quarentena/<ID>.jpg usando a mesma conferencia de licenca de voz/candidatas.py. Uso: python voz/baixar_proto.py voz/proto_b1_obras.json"""
import json, sys, io, time
sys.path.insert(0, "voz")
from candidatas import resolve, get
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
led = []
for c in json.load(open(sys.argv[1])):
    try:
        url, lic, res, tit = resolve(c); d = get(url, True); im = Image.open(io.BytesIO(d)).convert("RGB")
        if max(im.size) > 4200: r = 4200 / max(im.size); im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
        im.save(f"hnc/quarentena/{c['id']}.jpg", quality=92); led.append({"id": c["id"], "licenca": lic, "px": f"{im.width}x{im.height}", "url": url})
    except Exception as e: led.append({"id": c["id"], "erro": repr(e)[:200]})
    print(json.dumps(led[-1], ensure_ascii=False), flush=True); time.sleep(3)
json.dump(led, open("hnc/ledger_obras.json", "w"), ensure_ascii=False, indent=1)
