"""HNC EP01 - PROTOTIPO do bloco 1 (T1, ~29,7 s): direcao revisada. 6 planos, identidade unica (todas as chapas em sepia), cortes em fronteira de frase,
fumaca entra na palavra 'fumaca' (8,42 s), corte seco na cidade. Saida: hnc/shots_proto_b2.json + hnc/manifest_proto_b2.json. ARTE PROVISORIA, nao aprovada."""
import json, glob, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "voz"))
from mapa_planos import global_words
OVS = 1.0; FPS = 60
al = json.load(open(R / "voz/alinhamento.json")); gw = [w for w in global_words(al) if w["tid"] == "T2"]
# (chapa, texto, mov a, mov b, fx extra, entrada)
OVK = ("dissolve", "flare", "mist")
PLANOS = [
 ("COROT-SODOMA", "Muita gente conhece o final: fogo, enxofre,", [.22, .40, .80], [.78, .34, .62], {"haze": 0.10, "embers": 0.25}, "dissolve"),
 ("HADEN-SAL", "uma mulher virando sal.", [0.5, 0.394, 0.85], [0.585, 0.351, 0.62], {"haze": 0.12}, "flare"),
 ("GUARDI-ANJOS", "Mas o começo costuma ficar de fora.", [0.32, 0.24, 0.62], [0.3, 0.22, 0.56], {"rays": 0.15}, "dissolve"),
 ("MICH-EZEQUIEL", "E o que a própria Bíblia diz, em outro livro, sobre a culpa de Sodoma, também fica de fora.", [0.317, 0.256, 0.85], [0.317, 0.244, 0.58], {"bloom": 0.5}, "mist"),
 ("BOS-INTERCESSAO", "No caminho, você vai ver um homem interceder diante de Deus,", [0.691, 0.513, 0.6], [0.777, 0.539, 0.55], {"haze": 0.08}, "dissolve"),
 ("ALDEGREVER-PORTA", "e uma porta que não abria.", [0.448, 0.354, 0.75], [0.552, 0.375, 0.58], {}, "cut"),
 ("ROBERTS-MOABE", "E, no fim, uma resposta que raramente cabe numa frase só.", [.55, .30, .95], [.50, .64, .60], {"rays": 0.12, "haze": 0.08}, "mist"),
 ("GUARDI-REFEICAO", "Tudo começa com uma refeição.", [0.45, 0.3, 0.85], [0.5, 0.32, 0.6], {"bloom": 0.4}, "dissolve"),
]
GRADE = {"sat": 0.62, "warm": 1.0, "contrast": 1.14}
TONE = {"sh": [0.07, 0.10, 0.17], "hi": [1.0, 0.86, 0.62], "m": 0.42}  # sombras azul-petroleo profundo, luzes ambar: UMA assinatura para todas as chapas
k = 0; seg = []
for _, txt, *_ in PLANOS:
    toks = txt.split(); s = gw[k:k + len(toks)]
    assert [w["w"] for w in s] == toks, f"palavras nao conferem: {txt[:30]}"; seg.append(s); k += len(toks)
assert k == len(gw), (k, len(gw))
T0G = al["trechos"]["T2"]["inicio_global_s"]
fim_t1 = al["trechos"]["T2"]["inicio_global_s"] + al["trechos"]["T2"]["duracao_s"]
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
    f = {"parallax": 90, "bloom": 0.45, "haze": 0.05, "grade": GRADE, "tone": TONE}; f.update(fx)
    shots.append({"dur": dur + 0.001, "cap": txt, "kara": kara, "cap_pos": "bottom", "in": ent, "src": src, "a": a, "b": b, "fx": f})
BOX = {"COROT-SODOMA": [0.0, 0.0, 1.0, 0.40], "HADEN-SAL": [0.03, 0.03, 0.97, 0.97], "GUARDI-ANJOS": [0.0, 0.0, 1.0, 1.0], "MICH-EZEQUIEL": [0.22, 0.0, 0.85, 0.82],
       "BOS-INTERCESSAO": [0.03, 0.04, 0.97, 0.80], "ALDEGREVER-PORTA": [0.02, 0.02, 0.98, 0.98], "ROBERTS-MOABE": [0.0, 0.0, 1.0, 1.0], "GUARDI-REFEICAO": [0.0, 0.0, 1.0, 1.0]}
usadas = sorted({s["src"] for s in shots}); P = {u: {"box": BOX[u], "sepia": False} for u in usadas}
cfg = {"fps": 30, "w": 1920, "h": 1080, "overlap_s": OVS, "preview_fps": 60, "caption_style": "v4", "karaoke": False, "cap_px": 120, "cap_chars": 42, "cap_bottom": 230, "plates": P, "shots": shots}
json.dump(cfg, open(R / "hnc/shots_proto_b2.json", "w"), ensure_ascii=False, indent=1)
tot = sum(s["dur"] for s in shots) - OVS * sum(1 for s in shots[1:] if s["in"] in OVK)
print("shots", len(shots), "dur_total_s", round(tot, 2), "fim_t1", round(fim_t1, 2), [round(s["dur"], 2) for s in shots])
