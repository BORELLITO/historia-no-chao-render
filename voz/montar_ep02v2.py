"""HNC EP02 v2 (documentario) - monta hnc/shots_ep02v2_c<N>.json a partir de voz/ep02v2_direcao.json + voz/ep02/alinhamento.json.
Plano = obra (placa) OU cartao tipografico (card). Cada plano pode ter: texts (at=palavra da narracao | t0/t1 relativos ao inicio da fala do plano), credit (de placas[obra].cred), counter.
Regras: 1 obra = 1 vez no video inteiro; cortes em fronteira de frase. Uso: python voz/montar_ep02v2.py N [DIR_IMAGENS]"""
import json, sys, re
from pathlib import Path
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, str(Path(__file__).resolve().parent))
R = Path(__file__).resolve().parent.parent
OVS = 1.0; OVK = ("dissolve", "flare", "mist")
GRADE = {"sat": 0.62, "warm": 1.0, "contrast": 1.14}
TONE = {"sh": [0.07, 0.10, 0.17], "hi": [1.0, 0.86, 0.62], "m": 0.42}
al = json.load(open(R / "voz/ep02/alinhamento.json")); D = json.load(open(R / "voz/ep02v2_direcao.json"))
IMG = Path(sys.argv[2]) if len(sys.argv) > 2 else R / "hnc/quarentena"
clamp = lambda v, a, b: max(a, min(b, v))
norm = lambda w: re.sub(r"[^\wÀ-ÿ]", "", w.lower())

def janela(P, c, wf):
    ar = P["w"] / P["h"]; hn = min(1.0, wf * ar * 9 / 16); wn = min(1.0, wf)
    if hn >= 1.0: wn = min(1.0, hn / (ar * 9 / 16))
    return [round(clamp(c[0], wn / 2, 1 - wn / 2), 4), round(clamp(c[1], hn / 2, 1 - hn / 2), 4), round(wf, 3)]

def movimento(P, pl, meta, k):
    foco = meta.get("foco", [0.5, 0.5]); kind = pl.get("mov") or meta.get("mov") or ("push", "pan", "pull")[k % 3]
    w0, w1 = pl.get("wf") or meta.get("wf") or [0.96, 0.70]; ar = P["w"] / P["h"]; tall = ar < 1.1
    c0 = [0.5 + (foco[0] - 0.5) * 0.35, 0.5 + (foco[1] - 0.5) * 0.35]
    if kind == "push": a = janela(P, c0, w0); b = janela(P, foco, w1)
    elif kind == "pull": a = janela(P, foco, w1); b = janela(P, c0, w0)
    elif kind in ("pan", "pan_lr", "pan_rl"):
        if tall:
            up = foco[1] < 0.5; a = janela(P, [foco[0], 0.0 if up else 1.0], max(w1, 0.85)); b = janela(P, [foco[0], 1.0 if up else 0.0], max(w1, 0.85))
        else:
            lr = kind != "pan_rl" and (foco[0] <= 0.5 or kind == "pan_lr"); wf = pl.get("wf", [0, 0.78])[1] if pl.get("wf") else 0.78
            a = janela(P, [0.0 if lr else 1.0, foco[1]], wf); b = janela(P, [1.0 if lr else 0.0, foco[1]], wf)
    elif kind == "hold": a = janela(P, foco, 0.9); b = janela(P, foco, 0.84)
    else: raise SystemExit("mov?" + kind)
    if pl.get("a"): a = pl["a"]
    if pl.get("b"): b = pl["b"]
    return a, b

def cena(n):
    tid = f"C{n}"; T = al["trechos"][tid]; pal = T["palavras"]; dur_cena = T["duracao_s"]; planos = D["cenas"][str(n)]
    fr = []; k = 0
    for f in T["frases"]:
        m = len(f["texto"].split()); fr.append((k, k + m)); k += m
    assert k == len(pal), (k, len(pal))
    cortes = []; prev = 0
    for pl in planos:
        ate = pl.get("ate") or len(fr); assert ate > prev, f"cena {n}: 'ate' nao cresce"; cortes.append((fr[prev][0], fr[ate - 1][1])); prev = ate
    assert prev == len(fr), f"cena {n}: planos cobrem ate a frase {prev} de {len(fr)}"
    shots = []; P = {}
    for i, (pl, (w0, w1)) in enumerate(zip(planos, cortes)):
        s = pal[w0:w1]; ini = 0.0 if i == 0 else s[0]["ini"]
        nxt = dur_cena if i + 1 == len(planos) else pal[cortes[i + 1][0]]["ini"]
        ent = pl.get("in", "dissolve") if i else "dissolve"
        own_ov = OVS if (i > 0 and ent in OVK) else 0.0
        t0 = ini - own_ov; dur = (nxt - ini) + own_ov
        txt = " ".join(x["w"] for x in s); kara = [[round(x["ini"] - t0, 3), round(x["fim"] - t0, 3)] for x in s]
        sh = {"dur": round(dur, 3) + 0.001, "cap": txt, "kara": kara, "cap_pos": "bottom", "in": ent}
        def tw(spec):  # tempos relativos -> tempo no plano
            sp = dict(spec)
            if "at" in sp:
                ws = [x for x in s if norm(x["w"]) == norm(sp["at"])]; assert ws, f"cena {n} plano {i+1}: palavra '{sp['at']}' nao esta no plano"
                a0 = ws[min(sp.get("nth", 1), len(ws)) - 1]["ini"] - t0 + sp.get("off", 0.0)
            else: a0 = own_ov + sp.get("t0", 0.5)
            sp["t0"] = round(a0, 3); sp["t1"] = round(a0 + sp["dur"], 3) if "dur" in sp else round(own_ov + sp["t1"], 3) if "t1" in sp else round(sh["dur"] - 0.6, 3)
            for kk in ("at", "nth", "off", "dur"): sp.pop(kk, None)
            return sp
        if pl.get("card"):
            c = pl["card"]; sh.update({"kind": "card", "items": c.get("items", []), "rule": c.get("rule"), "bg": c.get("bg", {})})
            sh["items"] = [{**it, "t0": it.get("t0", 0.4) + (own_ov if "t0" in it else 0)} for it in sh["items"]]
            if sh["rule"]: sh["rule"] = {**sh["rule"], "t0": sh["rule"].get("t0", 0.6) + own_ov}
            for it, o in zip(sh["items"], c.get("items", [])):
                if "at" in o: it["t0"] = tw(o)["t0"]; it.pop("at", None)
        else:
            ob = pl["obra"]; meta = D["placas"][ob]; assert (IMG / f"{ob}.jpg").exists(), f"imagem ausente {ob}"
            im = Image.open(IMG / f"{ob}.jpg"); b = meta["box"]; Pm = {"w": (b[2] - b[0]) * im.width, "h": (b[3] - b[1]) * im.height}
            P[ob] = {"box": b, "sepia": bool(meta.get("sepia", False))}
            a, bb = movimento(Pm, pl, meta, i)
            fx = {"parallax": 90, "bloom": 0.45, "haze": 0.05, "grade": GRADE, "tone": TONE}; fx.update(meta.get("fx", {})); fx.update(pl.get("fx", {}))
            sh.update({"src": ob, "a": a, "b": bb, "fx": fx})
            if meta.get("cred") and pl.get("credit", True): sh["credit"] = meta["cred"]; sh["credit_t0"] = round(own_ov + 0.6, 2); sh["credit_d"] = pl.get("credit_d", 5.0)
        for kk in ("amb", "sfx"):
            if pl.get(kk): sh[kk] = pl[kk]
        if pl.get("texts"): sh["texts"] = [tw(x) for x in pl["texts"]]
        if pl.get("counter"): sh["counter"] = tw(pl["counter"])
        shots.append(sh)
    cfg = {"fps": 30, "w": 1920, "h": 1080, "overlap_s": OVS, "preview_fps": 60, "caption_style": "v4", "karaoke": False, "cap_px": 120, "cap_chars": 42, "cap_bottom": 230, "plates": P, "shots": shots}
    tot = sum(s["dur"] for s in shots) - OVS * sum(1 for s in shots[1:] if s["in"] in OVK)
    return cfg, tot, dur_cena

def main():
    ns = [int(sys.argv[1])] if len(sys.argv) > 1 and sys.argv[1].isdigit() else sorted(int(k) for k in D["cenas"])
    todas = [p["obra"] for c in D["cenas"].values() for p in c if p.get("obra")]; rep = {o for o in todas if todas.count(o) > 1}
    assert not rep, f"obras repetidas: {rep}"
    for n in ns:
        cfg, tot, dc = cena(n); json.dump(cfg, open(R / f"hnc/shots_ep02v2_c{n}.json", "w"), ensure_ascii=False, indent=1)
        print(f"cena {n}: planos {len(cfg['shots'])} dur_total {tot:.2f}s (audio {dc}s) planos_s {[round(s['dur'], 1) for s in cfg['shots']]}")
if __name__ == "__main__": main()
