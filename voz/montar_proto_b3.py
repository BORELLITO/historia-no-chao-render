"""HNC EP01 - PROTOTIPO do bloco 3 (T3, ~44,6 s): direcao revisada. 6 planos, identidade unica (todas as chapas em sepia), cortes em fronteira de frase,
fumaca entra na palavra 'fumaca' (8,42 s), corte seco na cidade. Saida: hnc/shots_proto_b3.json + hnc/manifest_proto_b3.json. ARTE PROVISORIA, nao aprovada."""
import json, glob, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "voz"))
from mapa_planos import global_words
OVS = 1.0; FPS = 60
al = json.load(open(R / "voz/alinhamento.json")); gw = [w for w in global_words(al) if w["tid"] == "T3"]
# (chapa, texto, mov a, mov b, fx extra, entrada)
OVK = ("dissolve", "flare", "mist")
PLANOS = [
 ("ROBERTS-VALE", "No calor do dia, em Manre, o Senhor aparece a Abraão.", [.30, .42, .95], [.56, .50, .60], {"haze": 0.12, "rays": 0.10}, "dissolve"),
 ("LEYDEN-ANJOS", "E o que Abraão vê são três homens, de pé, diante dele. Abraão, já idoso, corre ao encontro deles. Curva-se até o chão.", [0.396, 0.208, 0.85], [0.417, 0.146, 0.6], {"bloom": 0.35}, "flare"),
 ("BOL-REFEICAO", "Pede que fiquem. Manda assar pão, escolhe um novilho, serve coalhada e leite, e fica de pé ao lado deles, enquanto comem. Para estranhos.", [0.5, 0.64, 0.62], [0.55, 0.63, 0.57], {"bloom": 0.45, "haze": 0.06}, "dissolve"),
 ("GALLE-MULTIDAO", "Compare isso com o que vem depois.", [0.394, 0.365, 0.85], [0.628, 0.365, 0.62], {"haze": 0.10}, "cut"),
 ("TIEPOLO-PROMESSA", "Um deles diz a Abraão que, em um ano, Sara terá um filho.", [0.391, 0.266, 0.85], [0.446, 0.287, 0.6], {"rays": 0.14, "bloom": 0.4}, "dissolve"),
 ("GRUNER-TENDA", "Sara, que ouvia da entrada da tenda, ri consigo mesma.", [0.6, 0.222, 0.85], [0.72, 0.222, 0.58], {"haze": 0.06}, "dissolve"),
 ("ROBERTS-LUA", "Então os homens se levantam, olham na direção de Sodoma, e o Senhor decide não esconder de Abraão o que vai fazer.", [.25, .45, .95], [.66, .56, .58], {"haze": 0.12, "bloom": 0.35}, "mist"),
]
GRADE = {"sat": 0.62, "warm": 1.0, "contrast": 1.14}
TONE = {"sh": [0.07, 0.10, 0.17], "hi": [1.0, 0.86, 0.62], "m": 0.42}  # sombras azul-petroleo profundo, luzes ambar: UMA assinatura para todas as chapas
k = 0; seg = []
for _, txt, *_ in PLANOS:
    toks = txt.split(); s = gw[k:k + len(toks)]
    assert [w["w"] for w in s] == toks, f"palavras nao conferem: {txt[:30]}"; seg.append(s); k += len(toks)
assert k == len(gw), (k, len(gw))
T0G = al["trechos"]["T3"]["inicio_global_s"]
fim_t1 = al["trechos"]["T3"]["inicio_global_s"] + al["trechos"]["T3"]["duracao_s"]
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
BOX = {"ROBERTS-VALE": [0.0, 0.0, 1.0, 1.0], "LEYDEN-ANJOS": [0.02, 0.02, 0.98, 0.98], "BOL-REFEICAO": [0.0, 0.0, 1.0, 1.0], "GALLE-MULTIDAO": [0.03, 0.03, 0.97, 0.88],
       "TIEPOLO-PROMESSA": [0.04, 0.03, 0.96, 0.97], "GRUNER-TENDA": [0.0, 0.12, 1.0, 0.93], "ROBERTS-LUA": [0.0, 0.0, 1.0, 1.0]}
usadas = sorted({s["src"] for s in shots}); P = {u: {"box": BOX[u], "sepia": False} for u in usadas}
cfg = {"fps": 30, "w": 1920, "h": 1080, "overlap_s": OVS, "preview_fps": 60, "caption_style": "v4", "karaoke": False, "cap_px": 120, "cap_chars": 42, "cap_bottom": 230, "plates": P, "shots": shots}
json.dump(cfg, open(R / "hnc/shots_proto_b3.json", "w"), ensure_ascii=False, indent=1)
tot = sum(s["dur"] for s in shots) - OVS * sum(1 for s in shots[1:] if s["in"] in OVK)
print("shots", len(shots), "dur_total_s", round(tot, 2), "fim_t1", round(fim_t1, 2), [round(s["dur"], 2) for s in shots])
