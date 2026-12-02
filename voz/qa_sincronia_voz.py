"""Sincronia voz x alinhamento (base das legendas): compara o INICIO de cada palavra que segue uma pausa com o inicio real da energia da voz.
Uso: python voz/qa_sincronia_voz.py [limite_ms=120]. Mede por maquina (nao e escuta)."""
import json, subprocess, sys, numpy as np, imageio_ffmpeg
from pathlib import Path
R = Path(__file__).resolve().parent.parent; FF = imageio_ffmpeg.get_ffmpeg_exe(); LIM = float(sys.argv[1]) / 1000 if len(sys.argv) > 1 else 0.12
al = json.load(open(R / "voz/alinhamento.json")); SR = 16000; HOP = 160
tot = []; bad = []
for k, v in al["trechos"].items():
    raw = subprocess.run([FF, "-loglevel", "error", "-i", str(R / f"voz/orig/{k}.mp3"), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; n = len(x) // HOP
    env = 20 * np.log10(np.sqrt((x[:n * HOP].reshape(n, HOP) ** 2).mean(1)) + 1e-6); thr = max(np.percentile(env, 20) + 12, env.max() - 38)
    ws = v["palavras"]; offs = []
    for i, w in enumerate(ws):
        gap = (w["ini"] - ws[i - 1]["fim"]) if i else 1.0
        if gap < 0.25: continue
        a, b = int(max(0, w["ini"] - 0.30) * 100), int(min(len(env) / 100, w["ini"] + 0.30) * 100)
        seg = env[a:b]
        if seg[:5].max() > thr: continue  # fala ja em curso na janela: pausa nao silenciosa, medida invalida
        ok = np.where(seg > thr)[0]
        if not len(ok): continue
        on = (a + ok[0]) / 100; offs.append((round(on - w["ini"], 3), w["w"], round(w["ini"], 2)))
    d = [o[0] for o in offs]; tot += d
    for o in offs:
        if abs(o[0]) > LIM: bad.append((k, o))
    print(k, "palavras apos pausa:", len(d), "mediana ms:", round(1000 * float(np.median(d)), 0) if d else "-", "p95 abs ms:", round(1000 * float(np.percentile(np.abs(d), 95)), 0) if d else "-")
print("TOTAL", len(tot), "mediana ms", round(1000 * float(np.median(tot)), 0), "fora do limite", len(bad), f"(>{int(LIM * 1000)} ms)")
for b in bad[:25]: print(" ", b)
