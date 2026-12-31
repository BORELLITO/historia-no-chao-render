"""Amplia obras pequenas (dominio publico) com Real-ESRGAN x4 em blocos com sobra. Le run/nitidez.json."""
import json, subprocess, cv2, numpy as np, torch
from spandrel import ModelLoader
m = ModelLoader(device="cpu").load_from_file("/tmp/m.pth").model.eval(); torch.set_num_threads(4)
for o in json.load(open("run/nitidez.json"))["obras"]:
    b = subprocess.check_output(["git", "show", "FETCH_HEAD:" + o["arq"]]); a = cv2.imdecode(np.frombuffer(b, np.uint8), 1)
    if o.get("corte"): x, y, w, h = o["corte"]; a = a[y:y + h, x:x + w]
    if o.get("reduz"): a = cv2.resize(a, None, fx=o["reduz"], fy=o["reduz"], interpolation=cv2.INTER_AREA)
    H, W = a.shape[:2]; r = np.zeros((H * 4, W * 4, 3), np.float32); B, S = 192, 16; p = cv2.copyMakeBorder(a, S, S, S, S, cv2.BORDER_REFLECT)
    with torch.no_grad():
        for y in range(0, H, B):
            for x in range(0, W, B):
                h, w = min(B, H - y), min(B, W - x); t = torch.from_numpy(p[y:y + h + 2 * S, x:x + w + 2 * S, ::-1].copy()).permute(2, 0, 1)[None].float() / 255
                z = m(t)[0].permute(1, 2, 0).numpy()[..., ::-1]; r[y * 4:(y + h) * 4, x * 4:(x + w) * 4] = z[S * 4:(S + h) * 4, S * 4:(S + w) * 4]
    cv2.imwrite(f"/tmp/out/{o['nome']}.jpg", np.clip(r * 255, 0, 255).astype(np.uint8), [1, 95]); print(o["nome"], r.shape, flush=True)
