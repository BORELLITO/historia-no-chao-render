"""Para cada obra de run/relevo.json: baixa, amplia 4x se pequena (Real-ESRGAN) e estima profundidade (Depth Anything V2 Small, Apache-2.0). Saida /tmp/out."""
import json, subprocess, urllib.request, cv2, numpy as np, torch
from PIL import Image
torch.set_num_threads(4); J = json.load(open("run/relevo.json"))["obras"]
from spandrel import ModelLoader
m = ModelLoader(device="cpu").load_from_file("/tmp/m.pth").model.eval()
def amplia(a):
    H, W = a.shape[:2]; r = np.zeros((H * 4, W * 4, 3), np.float32); B, S = 192, 16; p = cv2.copyMakeBorder(a, S, S, S, S, cv2.BORDER_REFLECT)
    with torch.no_grad():
        for y in range(0, H, B):
            for x in range(0, W, B):
                h, w = min(B, H - y), min(B, W - x); t = torch.from_numpy(p[y:y + h + 2 * S, x:x + w + 2 * S, ::-1].copy()).permute(2, 0, 1)[None].float() / 255
                z = m(t)[0].permute(1, 2, 0).numpy()[..., ::-1]; r[y * 4:(y + h) * 4, x * 4:(x + w) * 4] = z[S * 4:(S + h) * 4, S * 4:(S + w) * 4]
    b = cv2.resize(a, (W * 4, H * 4), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255; return np.clip((r * .8 + b * .2) * 255, 0, 255).astype(np.uint8)
from transformers import pipeline
d = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf")
for o in J:
    b = subprocess.check_output(["git", "show", o["ramo"]]) if o.get("ramo") else urllib.request.urlopen(urllib.request.Request(o["url"], headers={"User-Agent": "VerboNoChaoHNC/0.3 (+https://github.com/BORELLITO/historia-no-chao-render; curadoria pontual)"}), timeout=120).read()
    a = cv2.imdecode(np.frombuffer(b, np.uint8), 1); o["original"] = f"{a.shape[1]}x{a.shape[0]}"; a = amplia(a) if o["amplia"] else a
    k = min(1, 4600 / max(a.shape[:2])); a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else a; cv2.imwrite(f"/tmp/out/{o['nome']}.jpg", a, [1, 95])
    q = 1400 / max(a.shape[:2]); s = cv2.resize(a, None, fx=q, fy=q, interpolation=cv2.INTER_AREA); z = np.array(d(Image.fromarray(s[..., ::-1]))["predicted_depth"]).squeeze().astype(np.float32); z = (z - z.min()) / (z.max() - z.min()); z = cv2.resize(z, (s.shape[1], s.shape[0]), interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(f"/tmp/out/{o['nome']}_z.png", (np.clip(z, 0, 1) * 65535).astype(np.uint16)); print(o["nome"], a.shape, flush=True)
json.dump(J, open("/tmp/out/ledger.json", "w"), ensure_ascii=False, indent=1)
