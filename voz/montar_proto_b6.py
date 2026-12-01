"""HNC EP01 - PROTOTIPO do bloco 6 (T6, ~76,4 s): direcao revisada. 6 planos, identidade unica (todas as chapas em sepia), cortes em fronteira de frase,
fumaca entra na palavra 'fumaca' (8,42 s), corte seco na cidade. Saida: hnc/shots_proto_b6.json + hnc/manifest_proto_b6.json. ARTE PROVISORIA, nao aprovada."""
import json, glob, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "voz"))
from mapa_planos import global_words
OVS = 1.0; FPS = 60
al = json.load(open(R / "voz/alinhamento.json")); gw = [w for w in global_words(al) if w["tid"] == "T6"]
# (chapa, texto, mov a, mov b, fx extra, entrada)
OVK = ("dissolve", "flare", "mist")
PLANOS = [
 ("NOITE-RUA", "Ainda de noite, Ló sai e avisa os genros. Eles acham que é brincadeira.", [.35, .10, .90], [.55, .20, .75], {"haze": 0.10}, "dissolve"),
 ("NOITE-RUA", "Imagine avisar alguém da sua família... e ouvir uma risada.", [.55, .20, .75], [.75, .28, .62], {"haze": 0.10}, "cut"),
 ("DURER-FUGA", "Ao amanhecer, os anjos apressam Ló: levanta, leva a tua mulher e as tuas duas filhas, saiam da cidade.", [.45, .78, .90], [.55, .76, .74], {"rays": 0.14, "haze": 0.08}, "dissolve"),
 ("DURER-FUGA", "E Ló ainda hesita. A Bíblia não esconde isso.", [.55, .76, .74], [.60, .74, .62], {"rays": 0.14, "haze": 0.08}, "cut"),
 ("LO-FUGA", "Então os anjos o seguram pela mão, e também a mulher e as filhas, e os levam para fora,", [.40, .40, .90], [.49, .37, .71], {"haze": 0.08}, "dissolve"),
 ("LO-FUGA", "porque, diz o texto, o Senhor teve misericórdia dele.", [.49, .37, .71], [.55, .35, .58], {"haze": 0.08}, "cut"),
 ("MULHER-OLHA", "Um deles diz: fuja pela sua vida. Não olhe para trás.", [.50, .30, .90], [.62, .36, .58], {"haze": 0.08}, "dissolve"),
 ("DURER-FUGA", "Ló pede para ir a uma cidade pequena, ali perto. E a resposta que ele recebe é surpreendente:", [.60, .45, .80], [.556, .389, .679], {"haze": 0.08}, "dissolve"),
 ("DURER-FUGA", "apresse-se, porque nada posso fazer enquanto você não chegar lá.", [.556, .389, .679], [.52, .34, .58], {"haze": 0.08}, "cut"),
 ("DURER-FUGA", "A destruição esperou por ele. O sol já nascia quando Ló entrou em Zoar.", [.52, .34, .58], [.50, .30, .60], {"bloom": 0.5, "rays": 0.18}, "cut"),
 ("MARTIN-LITO", "Então o Senhor fez chover enxofre e fogo do céu.", [.50, .45, .95], [.55, .32, .60], {"bloom": 0.6, "embers": 0.5}, "flare"),
 ("SAL-PILAR", "E a mulher de Ló olhou para trás. E virou uma estátua de sal.", [.50, .28, .92], [.82, .62, .60], {"haze": 0.08}, "cut"),
 ("HADEN-SAL", "Muitos séculos depois, ao falar do dia em que o Filho do Homem se manifestar,", [.62, .72, .80], [.649, .752, .705], {"haze": 0.12}, "dissolve"),
 ("HADEN-SAL", "e de não voltar atrás por causa de bens, Jesus disse:", [.649, .752, .705], [.678, .784, .62], {"haze": 0.12}, "cut"),
 ("HADEN-SAL", "lembrem-se da mulher de Ló.", [.678, .784, .62], [.70, .80, .58], {"haze": 0.12}, "cut"),
 ("MULHER-OLHA", "Gênesis não explica por que ela olhou. Só conta o olhar.", [.60, .36, .70], [.64, .36, .55], {"bloom": 0.3, "haze": 0.08}, "dissolve"),
]
GRADE = {"sat": 0.62, "warm": 1.0, "contrast": 1.14}
TONE = {"sh": [0.07, 0.10, 0.17], "hi": [1.0, 0.86, 0.62], "m": 0.42}  # sombras azul-petroleo profundo, luzes ambar: UMA assinatura para todas as chapas
k = 0; seg = []
for _, txt, *_ in PLANOS:
    toks = txt.split(); s = gw[k:k + len(toks)]
    assert [w["w"] for w in s] == toks, f"palavras nao conferem: {txt[:30]}"; seg.append(s); k += len(toks)
assert k == len(gw), (k, len(gw))
T0G = al["trechos"]["T6"]["inicio_global_s"]
fim_t1 = al["trechos"]["T6"]["inicio_global_s"] + al["trechos"]["T6"]["duracao_s"]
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
BOX = {"NOITE-RUA": [0.04, 0.03, 0.96, 0.84], "DURER-FUGA": [0.0, 0.0, 1.0, 1.0], "LO-FUGA": [0.0, 0.02, 0.66, 0.90], "MULHER-OLHA": [0.05, 0.03, 0.95, 0.88],
       "MARTIN-LITO": [0.03, 0.03, 0.97, 0.90], "SAL-PILAR": [0.03, 0.03, 0.97, 0.86], "HADEN-SAL": [0.03, 0.03, 0.97, 0.97]}
usadas = sorted({s["src"] for s in shots}); P = {u: {"box": BOX[u], "sepia": False} for u in usadas}
cfg = {"fps": 30, "w": 1920, "h": 1080, "overlap_s": OVS, "preview_fps": 60, "caption_style": "v2", "karaoke": True, "cap_px": 60, "cap_chars": 42, "cap_bottom": 150, "plates": P, "shots": shots}
json.dump(cfg, open(R / "hnc/shots_proto_b6.json", "w"), ensure_ascii=False, indent=1)
tot = sum(s["dur"] for s in shots) - OVS * sum(1 for s in shots[1:] if s["in"] in OVK)
print("shots", len(shots), "dur_total_s", round(tot, 2), "fim_t1", round(fim_t1, 2), [round(s["dur"], 2) for s in shots])
