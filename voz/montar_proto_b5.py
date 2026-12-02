"""HNC EP01 - PROTOTIPO do bloco 5 (T5, ~70,7 s): direcao revisada. 6 planos, identidade unica (todas as chapas em sepia), cortes em fronteira de frase,
fumaca entra na palavra 'fumaca' (8,42 s), corte seco na cidade. Saida: hnc/shots_proto_b5.json + hnc/manifest_proto_b5.json. ARTE PROVISORIA, nao aprovada."""
import json, glob, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "voz"))
from mapa_planos import global_words
OVS = 1.0; FPS = 60
al = json.load(open(R / "voz/alinhamento.json")); gw = [w for w in global_words(al) if w["tid"] == "T5"]
# (chapa, texto, mov a, mov b, fx extra, entrada)
OVK = ("dissolve", "flare", "mist")
PLANOS = [
 ("LO-PORTAO", "Ao anoitecer, os dois que partiram de Manre chegam a Sodoma. O texto agora os chama de anjos.", [0.391, 0.413, 0.8], [0.446, 0.413, 0.65], {"haze": 0.10}, "dissolve"),
 ("LO-PORTAO", "Ló, sentado à porta da cidade, se levanta, curva-se e os convida para a sua casa.", [0.446, 0.413, 0.65], [0.522, 0.435, 0.58], {"haze": 0.10}, "cut"),
 ("LO-PORTAO", "Eles recusam. Ló insiste, e eles aceitam. Por que tanta insistência? O relato não explica.", [0.522, 0.435, 0.58], [0.391, 0.413, 0.6], {"haze": 0.10}, "cut"),
 ("GALLE-MULTIDAO", "Antes de dormirem, a casa é cercada. Jovens e velhos, a cidade inteira. Queriam os visitantes. Queriam abusar deles.", [0.287, 0.463, 0.85], [0.5, 0.478, 0.65], {"haze": 0.10}, "dissolve"),
 ("LAIRESSE-ABRAAO", "Lembra da cena em Manre? Um homem idoso correu para acolher estranhos.", [0.50, 0.40, 0.85], [0.55, 0.32, 0.62], {"bloom": 0.40, "haze": 0.06}, "dissolve"),
 ("GALLE-MULTIDAO", "Em Sodoma, uma cidade inteira cercou uma casa para abusar deles.", [0.606, 0.463, 0.85], [0.287, 0.463, 0.62], {"haze": 0.10}, "cut"),
 ("GALLE-MULTIDAO", "Ló sai, fecha a porta atrás de si e pede que não façam esse mal.", [0.287, 0.463, 0.62], [0.766, 0.463, 0.58], {"haze": 0.10}, "cut"),
 ("GALLE-MULTIDAO", "A resposta é desprezo: este estrangeiro quer ser juiz? E ameaçam tratá-lo pior do que aos visitantes.", [0.766, 0.463, 0.58], [0.5, 0.478, 0.56], {"haze": 0.10}, "cut"),
 ("CEGOS-PORTA", "Avançam contra ele, tentando arrombar a porta. Os visitantes o puxam para dentro e fecham a porta.", [0.337, 0.481, 0.85], [0.717, 0.457, 0.62], {"haze": 0.08}, "dissolve"),
 ("CEGOS-PORTA", "E os homens do lado de fora ficam cegos. Cegos.", [0.609, 0.481, 0.65], [0.446, 0.59, 0.6], {"bloom": 0.5, "rays": 0.12}, "flare"),
 ("CEGOS-PORTA", "Eles já não enxergavam. E, segundo o relato, se cansaram procurando a entrada.", [0.391, 0.64, 0.65], [0.283, 0.64, 0.58], {"haze": 0.08}, "cut"),
]
GRADE = {"sat": 0.62, "warm": 1.0, "contrast": 1.14}
TONE = {"sh": [0.07, 0.10, 0.17], "hi": [1.0, 0.86, 0.62], "m": 0.42}  # sombras azul-petroleo profundo, luzes ambar: UMA assinatura para todas as chapas
k = 0; seg = []
for _, txt, *_ in PLANOS:
    toks = txt.split(); s = gw[k:k + len(toks)]
    assert [w["w"] for w in s] == toks, f"palavras nao conferem: {txt[:30]}"; seg.append(s); k += len(toks)
assert k == len(gw), (k, len(gw))
T0G = al["trechos"]["T5"]["inicio_global_s"]
fim_t1 = al["trechos"]["T5"]["inicio_global_s"] + al["trechos"]["T5"]["duracao_s"]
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
BOX = {"LO-PORTAO": [0.04, 0.04, 0.96, 0.96], "GALLE-MULTIDAO": [0.03, 0.03, 0.97, 0.70], "LAIRESSE-ABRAAO": [0.0, 0.0, 1.0, 1.0], "CEGOS-PORTA": [0.04, 0.03, 0.96, 0.84]}
usadas = sorted({s["src"] for s in shots}); P = {u: {"box": BOX[u], "sepia": False} for u in usadas}
cfg = {"fps": 30, "w": 1920, "h": 1080, "overlap_s": OVS, "preview_fps": 60, "caption_style": "v4", "karaoke": False, "cap_px": 120, "cap_chars": 42, "cap_bottom": 230, "plates": P, "shots": shots}
json.dump(cfg, open(R / "hnc/shots_proto_b5.json", "w"), ensure_ascii=False, indent=1)
tot = sum(s["dur"] for s in shots) - OVS * sum(1 for s in shots[1:] if s["in"] in OVK)
print("shots", len(shots), "dur_total_s", round(tot, 2), "fim_t1", round(fim_t1, 2), [round(s["dur"], 2) for s in shots])
