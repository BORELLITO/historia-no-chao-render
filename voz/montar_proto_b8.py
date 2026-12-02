"""HNC EP01 - PROTOTIPO do bloco 8 (T8, 24 s): direcao revisada. 6 planos, identidade unica (todas as chapas em sepia), cortes em fronteira de frase,
fumaca entra na palavra 'fumaca' (8,42 s), corte seco na cidade. Saida: hnc/shots_proto_b8.json + hnc/manifest_proto_b8.json. ARTE PROVISORIA, nao aprovada."""
import json, glob, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "voz"))
from mapa_planos import global_words
OVS = 1.0; FPS = 60
al = json.load(open(R / "voz/alinhamento.json")); gw = [w for w in global_words(al) if w["tid"] == "T8"]
# (chapa, texto, mov a, mov b, fx extra, entrada)
OVK = ("dissolve", "flare", "mist")
PLANOS = [
 ("MARSABA", "O Gênesis conta esse relato como um acontecimento, com nomes e lugares.", [.30,.28,.80], [.36,.28,.66], {"haze": 0.08}, "dissolve"),
 ("MARSABA", "O texto fala do vale de Sidim, cheio de poços de betume,", [.36,.28,.66], [.58,.40,.62], {"haze": 0.08}, "cut"),
 ("MARSABA", "junto ao mar Salgado, que a tradição identifica com o Mar Morto.", [.58,.40,.62], [.78,.30,.58], {"haze": 0.08}, "cut"),
 ("USDUM-PILAR", "Arqueólogos propõem lugares diferentes, ao sul ou ao nordeste do mar,", [.50,.50,.95], [.60,.45,.68], {"haze": 0.08}, "dissolve"),
 ("USDUM-PILAR", "e nenhuma proposta é consenso.", [.60,.45,.68], [.45,.40,.60], {"haze": 0.08}, "cut"),
 ("AMANHECER-SODOMA", "Prefiro te dizer isso a vender uma certeza.", [.50,.40,.95], [.60,.42,.62], {"haze": 0.10, "bloom": 0.5}, "dissolve"),
]
GRADE = {"sat": 0.62, "warm": 1.0, "contrast": 1.14}
TONE = {"sh": [0.07, 0.10, 0.17], "hi": [1.0, 0.86, 0.62], "m": 0.42}  # sombras azul-petroleo profundo, luzes ambar: UMA assinatura para todas as chapas
k = 0; seg = []
for _, txt, *_ in PLANOS:
    toks = txt.split(); s = gw[k:k + len(toks)]
    assert [w["w"] for w in s] == toks, f"palavras nao conferem: {txt[:30]}"; seg.append(s); k += len(toks)
assert k == len(gw), (k, len(gw))
T0G = al["trechos"]["T8"]["inicio_global_s"]
fim_t1 = al["trechos"]["T8"]["inicio_global_s"] + al["trechos"]["T8"]["duracao_s"]
shots = []
for i, ((src, txt, a, b, fx, ent), s) in enumerate(zip(PLANOS, seg)):
    ini = s[0]["ini"] if i else T0G; nxt = seg[i + 1][0]["ini"] if i + 1 < len(seg) else fim_t1
    f0 = round(ini * FPS); f1 = round(nxt * FPS); ov = int(OVS * FPS) if ent in OVK else 0
    dur = ((f1 - f0) + (int(OVS * FPS) if (i + 1 < len(seg) and False) else 0))
    # sobreposicao: o plano seguinte (dissolve) comeca OVS antes; este plano precisa durar ate nxt + OVS do proximo
    nxt_ov = int(OVS * FPS) if (i + 1 < len(PLANOS) and PLANOS[i + 1][5] in OVK) else 0
    own_ov = int(OVS * FPS) if (i > 0 and ent in OVK) else 0
    dur = ((f1 - f0) + own_ov) / FPS; t0 = f0 / FPS - own_ov / FPS
    kara = [[round(w["ini"] - t0, 3), round(w["fim"] - t0, 3)] for w in s]
    f = {"parallax": 120, "bloom": 0.45, "haze": 0.05, "grade": GRADE, "tone": TONE}; f.update(fx)
    shots.append({"dur": dur + 0.001, "cap": txt, "kara": kara, "cap_pos": "bottom", "in": ent, "src": src, "a": a, "b": b, "fx": f})
BOX = {"MARSABA": [0,0,1,1], "USDUM-PILAR": [0.02,0.03,0.49,0.97], "AMANHECER-SODOMA": [0.02,0.12,0.49,0.92]}
usadas = sorted({s["src"] for s in shots}); P = {u: {"box": BOX[u], "sepia": False} for u in usadas}
cfg = {"fps": 30, "w": 1920, "h": 1080, "overlap_s": OVS, "preview_fps": 60, "caption_style": "v4", "karaoke": False, "cap_px": 120, "cap_chars": 42, "cap_bottom": 230, "plates": P, "shots": shots}
json.dump(cfg, open(R / "hnc/shots_proto_b8.json", "w"), ensure_ascii=False, indent=1)
tot = sum(s["dur"] for s in shots) - OVS * sum(1 for s in shots[1:] if s["in"] in OVK)
print("shots", len(shots), "dur_total_s", round(tot, 2), "fim_t1", round(fim_t1, 2), [round(s["dur"], 2) for s in shots])
