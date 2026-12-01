"""HNC EP01 - PROTOTIPO do bloco 1 (T1, ~29,7 s): direcao revisada. 6 planos, identidade unica (todas as chapas em sepia), cortes em fronteira de frase,
fumaca entra na palavra 'fumaca' (8,42 s), corte seco na cidade. Saida: hnc/shots_proto_b1.json + hnc/manifest_proto_b1.json. ARTE PROVISORIA, nao aprovada."""
import json, glob, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "voz"))
from mapa_planos import global_words
OVS = 1.0; FPS = 60
al = json.load(open(R / "voz/alinhamento.json")); gw = [w for w in global_words(al) if w["tid"] == "T1"]
# (chapa, texto, mov a, mov b, fx extra, entrada)
PLANOS = [
 ("LEAR-MASADA", "Ele acordou cedo. Foi até o lugar onde, na véspera, tinha estado diante do Senhor.", [.52, .50, .96], [.40, .36, .56], {"rays": 0.25, "haze": 0.08}, "dissolve"),
 ("HUNT-MARMORTO", "Olhou para o vale. E viu a fumaça subindo da terra, como a fumaça de uma fornalha.", [.18, .50, .78], [.72, .46, .56], {"smoke": {"t0": 2.16, "k": 0.85, "x": 0.55}, "haze": 0.10}, "dissolve"),
 ("VELLERT-VITRAL", "O nome dele era Abraão.", [.45, .66, .85], [.45, .24, .55], {"bloom": 0.6, "parallax": 30}, "dissolve"),
 ("MARTIN-SODOMA", "A cidade que ardia lá embaixo era Sodoma.", [.50, .52, .56], [.50, .50, 1.0], {"embers": 0.8, "fire": True, "bloom": 0.7}, "dissolve"),
 ("PATINIR-SODOMA", "O texto não registra o que ele sentiu. Só registra o que ele viu.", [.45, .18, .95], [.38, .62, .55], {"embers": 0.3, "fire": True}, "dissolve"),
 ("ROBERTS-HEBRON-CMA", "Para entender, precisamos voltar para a véspera. E para um número em que Abraão parou.", [.55, .22, .95], [.42, .70, .58], {"rays": 0.15}, "dissolve"),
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
    f = {"parallax": 90, "bloom": 0.45, "haze": 0.05, "grade": GRADE, "tone": TONE}; f.update(fx)
    shots.append({"dur": dur + 0.001, "cap": txt, "kara": kara, "cap_pos": "bottom", "in": ent, "src": src, "a": a, "b": b, "fx": f})
BOX = {"LEAR-MASADA": [0.0, 0.0, 1.0, 1.0], "HUNT-MARMORTO": [0.0, 0.0, 1.0, 0.44], "VELLERT-VITRAL": [0.15, 0.0, 0.85, 0.70],
       "MARTIN-SODOMA": [0.0, 0.0, 1.0, 1.0], "PATINIR-SODOMA": [0.0, 0.0, 0.70, 0.62], "ROBERTS-HEBRON-CMA": "auto"}
usadas = sorted({s["src"] for s in shots}); P = {u: {"box": BOX[u], "sepia": False} for u in usadas}
cfg = {"fps": 30, "w": 1920, "h": 1080, "overlap_s": OVS, "preview_fps": 60, "caption_style": "v2", "karaoke": True, "cap_px": 60, "cap_chars": 42, "cap_bottom": 150, "plates": P, "shots": shots}
json.dump(cfg, open(R / "hnc/shots_proto_b1.json", "w"), ensure_ascii=False, indent=1)
tot = sum(s["dur"] for s in shots) - OVS * sum(1 for s in shots if s["in"] == "dissolve")
print("shots", len(shots), "dur_total_s", round(tot, 2), "fim_t1", round(fim_t1, 2), [round(s["dur"], 2) for s in shots])
