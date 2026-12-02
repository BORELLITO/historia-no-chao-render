"""Teste das legendas v3: 2 linhas, 42 car., cobertura de todas as palavras, ordem, duracao, velocidade de leitura."""
import json, glob, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / "hnc"))
import legendas as L
FPS = 60; OV = 60; OVK = ("dissolve", "flare", "mist")
tot = bad = 0; piores = []
for f in sorted(glob.glob(str(R / "hnc/shots_proto_b*.json"))):
    d = json.load(open(f)); pos = 0; words = []; times = []
    for si, s in enumerate(d["shots"]):
        ov = OV if (si > 0 and s.get("in", "dissolve") in OVK) else 0; pos -= ov; t0 = pos / FPS; pos += int(s["dur"] * FPS)
        tk = s["cap"].split(); assert len(tk) == len(s["kara"]), (f, si)
        words += tk; times += [[t0 + a, t0 + b] for a, b in s["kara"]]
    ev = L.janelas(L.divide_eventos(words, times))
    seen = []
    for e in ev:
        seen += list(range(e["i0"], e["i1"] + 1)); assert len(e["linhas"]) <= 2 and all(len(" ".join(l)) <= 42 for l in e["linhas"])
        chars = sum(len(" ".join(l)) for l in e["linhas"]); d_ = e["b"] - e["a"]; cps = chars / max(0.1, e["t1"] - e["t0"]); tot += 1
        if cps > 21 or d_ < 0.85 or d_ > 7.0: bad += 1; piores.append((f[-9:-5], round(e["a"], 1), round(cps, 1), round(d_, 2), " / ".join(" ".join(l) for l in e["linhas"])))
    assert seen == list(range(len(words))), f
    print(f[-9:-5], "eventos", len(ev), "max linhas", max(len(e["linhas"]) for e in ev))
print("total eventos", tot, "fora do padrao", bad)
for p in piores[:25]: print(p)
