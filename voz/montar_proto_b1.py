"""HNC EP01 - PROTOTIPO do bloco 1 (T1, ~29,7 s): direcao revisada. 6 planos, identidade unica (todas as chapas em sepia), cortes em fronteira de frase,
fumaca entra na palavra 'fumaca' (8,42 s), corte seco na cidade. Saida: hnc/shots_proto_b1.json + hnc/manifest_proto_b1.json. ARTE PROVISORIA, nao aprovada."""
import json, glob, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "voz"))
from mapa_planos import global_words
OVS = 0.5; FPS = 24
al = json.load(open(R / "voz/alinhamento.json")); gw = [w for w in global_words(al) if w["tid"] == "T1"]
# (chapa, texto, mov a, mov b, fx extra, entrada)
PLANOS = [
 ("RB-HEBRON", "Ele acordou cedo. Foi até o lugar onde, na véspera, tinha estado diante do Senhor.", [.40, .48, 1.0], [.46, .56, .72], {}, "cut"),
 ("WH-ESCAPE-BODE", "Olhou para o vale. E viu a fumaça subindo da terra, como a fumaça de uma fornalha.", [.50, .50, 1.0], [.50, .50, .80], {"smoke": {"t0": 2.16, "k": 0.55, "x": 0.5}, "haze": 0.10}, "dissolve"),
 ("DORE-011", "O nome dele era Abraão.", [.62, .55, .80], [.72, .55, .62], {}, "dissolve"),
 ("JM-SODOMA", "A cidade que ardia lá embaixo era Sodoma.", [.50, .50, .85], [.50, .50, .66], {"embers": 0.5, "fire": True}, "cut"),
 ("RB-MARMORTO-BM", "O texto não registra o que ele sentiu. Só registra o que ele viu.", [.35, .45, .75], [.50, .50, .60], {"haze": 0.04}, "dissolve"),
 ("RB-RIJKS-TERRASANTA", "Para entender, precisamos voltar para a véspera. E para um número em que Abraão parou.", [.50, .50, 1.0], [.50, .55, .70], {}, "dissolve"),
]
GRADE = {"sat": 0.62, "warm": 1.0, "contrast": 1.14}
TONE = {"sh": [0.07, 0.10, 0.17], "hi": [1.0, 0.86, 0.62], "m": 0.42}  # sombras azul-petroleo profundo, luzes ambar: UMA assinatura para todas as chapas
k = 0; seg = []
for _, txt, *_ in PLANOS:
    toks = txt.split(); s = gw[k:k + len(toks)]
    assert [w["w"] for w in s] == toks, f"palavras nao conferem: {txt[:30]}"; seg.append(s); k += len(toks)
assert k == len(gw), (k, len(gw))
fim_t1 = al["trechos"]["T1"]["inicio_global_s"] + al["trechos"]["T1"]["duracao_s"]
shots = []
for i, ((src, txt, a, b, fx, ent), s) in enumerate(zip(PLANOS, seg)):
    ini = s[0]["ini"] if i else 0.0; nxt = seg[i + 1][0]["ini"] if i + 1 < len(seg) else fim_t1
    f0 = round(ini * FPS); f1 = round(nxt * FPS); ov = int(OVS * FPS) if ent == "dissolve" else 0
    dur = ((f1 - f0) + (int(OVS * FPS) if (i + 1 < len(seg) and False) else 0))
    # sobreposicao: o plano seguinte (dissolve) comeca OVS antes; este plano precisa durar ate nxt + OVS do proximo
    nxt_ov = int(OVS * FPS) if (i + 1 < len(PLANOS) and PLANOS[i + 1][5] == "dissolve") else 0
    own_ov = int(OVS * FPS) if (i > 0 and ent == "dissolve") else 0
    dur = ((f1 - f0) + own_ov) / FPS; t0 = f0 / FPS - own_ov / FPS
    kara = [[round(w["ini"] - t0, 3), round(w["fim"] - t0, 3)] for w in s]
    f = {"parallax": 12, "bloom": 0.45, "haze": 0.05, "grade": GRADE, "tone": TONE}; f.update(fx)
    shots.append({"dur": dur + 0.001, "cap": txt, "kara": kara, "cap_pos": "bottom", "in": ent, "src": src, "a": a, "b": b, "fx": f})
plates = {}
for f in glob.glob(str(R / "hnc/shots_*.json")): plates.update(json.load(open(f)).get("plates", {}))
plates.update(json.load(open(R / "voz/storyboard_v8.json"))["novas"])
usadas = sorted({s["src"] for s in shots}); P = {u: dict(plates[u], sepia=(u in {"DORE-011", "RB-MARMORTO-BM", "RB-RIJKS-TERRASANTA"})) for u in usadas}
cfg = {"fps": 30, "w": 1920, "h": 1080, "overlap_s": OVS, "caption_style": "v2", "karaoke": True, "cap_px": 60, "cap_chars": 42, "cap_bottom": 150, "plates": P, "shots": shots}
json.dump(cfg, open(R / "hnc/shots_proto_b1.json", "w"), ensure_ascii=False, indent=1)
ids = set(usadas) | {"MUS-P8"}; assets = []
for mf in glob.glob(str(R / "hnc/manifest_*.json")):
    for a in json.load(open(mf))["assets"]:
        if a["id"] in ids and a["id"] not in {x["id"] for x in assets}: assets.append(a)
assert {a["id"] for a in assets} == ids, ids - {a["id"] for a in assets}
json.dump({"episode": "HNC01", "max_files": 8, "assets": assets}, open(R / "hnc/manifest_proto_b1.json", "w"), ensure_ascii=False, indent=1)
tot = sum(s["dur"] for s in shots) - OVS * sum(1 for s in shots if s["in"] == "dissolve")
print("shots", len(shots), "dur_total_s", round(tot, 2), "fim_t1", round(fim_t1, 2), [round(s["dur"], 2) for s in shots])
