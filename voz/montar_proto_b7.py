"""HNC EP01 - PROTOTIPO do bloco 7 (T6, ~76,4 s): direcao revisada. 6 planos, identidade unica (todas as chapas em sepia), cortes em fronteira de frase,
fumaca entra na palavra 'fumaca' (8,42 s), corte seco na cidade. Saida: hnc/shots_proto_b7.json + hnc/manifest_proto_b7.json. ARTE PROVISORIA, nao aprovada."""
import json, glob, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "voz"))
from mapa_planos import global_words
OVS = 1.0; FPS = 60
al = json.load(open(R / "voz/alinhamento.json")); gw = [w for w in global_words(al) if w["tid"] == "T7"]
# (chapa, texto, mov a, mov b, fx extra, entrada)
OVK = ("dissolve", "flare", "mist")
PLANOS = [
 ("LOC-MARMORTO", "E agora a pergunta que a história deixa: por quê?", [.30,.40,.90], [.55,.45,.65], {"haze": 0.10}, "dissolve"),
 ("LOC-HOMEM-CAVALO", "O pecado de Sodoma costuma ser resumido de um jeito só.", [.15,.72,.85], [.25,.76,.62], {"haze": 0.08}, "mist"),
 ("LOC-HOMEM-CAVALO", "A Bíblia, em mais de um livro, aponta mais de um aspecto.", [.25,.76,.62], [.20,.76,.58], {"haze": 0.08}, "cut"),
 ("EZEQUIEL", "Séculos depois, o profeta Ezequiel escreve, em nome de Deus:", [.52,.28,.95], [.58,.28,.70], {"rays": 0.12}, "flare"),
 ("BASSANO-FARTURA", "a culpa de Sodoma foi soberba, fartura e tranquilidade,", [.30,.45,.90], [.45,.50,.62], {"haze": 0.06}, "dissolve"),
 ("WALDMULLER-POBRES", "sem estender a mão ao pobre e ao necessitado.", [.50,.40,.90], [.55,.30,.62], {"haze": 0.06}, "dissolve"),
 ("TURNER-RUINAS", "E acrescenta que foram arrogantes e cometeram abominações diante do Senhor.", [.50,.50,.95], [.35,.45,.62], {"haze": 0.06, "bloom": 0.4}, "dissolve"),
 ("BLES-FOGO", "Judas diz que Sodoma, Gomorra e as cidades vizinhas se entregaram à imoralidade sexual,", [.40,.30,.90], [.55,.28,.62], {"bloom": 0.5, "haze": 0.10}, "dissolve"),
 ("BLES-FOGO", "foram atrás de outra carne, e foram postas como exemplo do castigo.", [.55,.28,.62], [.62,.25,.58], {"bloom": 0.5, "embers": 0.4}, "cut"),
 ("COROT-SODOMA", "E Jesus fala de Sodoma ao falar de outras cidades:", [.60,.30,.90], [.55,.30,.62], {"haze": 0.08}, "dissolve"),
 ("COROT-SODOMA", "no Dia do Juízo, haverá menos rigor para Sodoma", [.55,.30,.62], [.50,.35,.58], {"haze": 0.08}, "cut"),
 ("CAFARNAUM-RUINA", "do que para cidades onde ele fez milagres e que não se arrependeram, como Cafarnaum.", [.35,.50,.95], [.62,.50,.62], {"haze": 0.06}, "mist"),
 ("MERCADO-COTIDIANO", "Em outro momento, ele descreve gente vivendo o cotidiano,", [.20,.60,.90], [.50,.60,.62], {"haze": 0.06}, "dissolve"),
 ("MERCADO-COTIDIANO", "comendo, bebendo, comprando, vendendo,", [.50,.60,.62], [.85,.60,.58], {"haze": 0.06}, "cut"),
 ("COLHEITA-COTIDIANO", "plantando e construindo, até o dia em que Ló saiu de Sodoma e choveu fogo.", [.50,.50,.90], [.55,.55,.62], {"haze": 0.06}, "dissolve"),
 ("ARADO-COTIDIANO", "Na fala de Jesus, nenhuma dessas coisas é chamada de pecado:", [.50,.50,.90], [.65,.45,.62], {"haze": 0.06}, "dissolve"),
 ("ARADO-COTIDIANO", "o ponto é que a vida seguia normal", [.65,.45,.62], [.70,.45,.58], {"haze": 0.06}, "cut"),
 ("MARTIN-MEZZOTINTA", "até o dia em que o fogo chegou.", [.50,.45,.95], [.55,.35,.60], {"bloom": 0.6, "embers": 0.5}, "flare"),
 ("LOC-CARVALHO", "Não existe uma resposta de uma frase.", [.50,.35,.90], [.50,.28,.62], {"haze": 0.08}, "dissolve"),
 ("ALDEGREVER-LAZARO", "A Bíblia fala de orgulho e fartura sem amparar o pobre,", [.35,.30,.90], [.55,.28,.62], {"haze": 0.06}, "dissolve"),
 ("FUGA-V42", "de violência contra o estrangeiro,", [.50,.48,.90], [.55,.50,.62], {"haze": 0.06}, "cut"),
 ("LOC-HEBRON", "de abominações diante de Deus e da imoralidade sexual de que Judas fala.", [.30,.45,.90], [.60,.45,.62], {"haze": 0.08}, "mist"),
 ("WEST-FUGA", "Não reduz Sodoma a um só pecado.", [.45,.35,.95], [.55,.33,.60], {"haze": 0.08}, "dissolve"),
]
GRADE = {"sat": 0.62, "warm": 1.0, "contrast": 1.14}
TONE = {"sh": [0.07, 0.10, 0.17], "hi": [1.0, 0.86, 0.62], "m": 0.42}  # sombras azul-petroleo profundo, luzes ambar: UMA assinatura para todas as chapas
k = 0; seg = []
for _, txt, *_ in PLANOS:
    toks = txt.split(); s = gw[k:k + len(toks)]
    assert [w["w"] for w in s] == toks, f"palavras nao conferem: {txt[:30]}"; seg.append(s); k += len(toks)
assert k == len(gw), (k, len(gw))
T0G = al["trechos"]["T7"]["inicio_global_s"]
fim_t1 = al["trechos"]["T7"]["inicio_global_s"] + al["trechos"]["T7"]["duracao_s"]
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
BOX = {"EZEQUIEL": [0.03,0.03,0.97,0.95], "BASSANO-FARTURA": [0,0,1,1], "WALDMULLER-POBRES": [0.05,0.03,0.95,0.97], "CAFARNAUM-RUINA": [0.05,0.66,0.95,0.98],
       "MERCADO-COTIDIANO": [0,0.05,1,0.98], "COLHEITA-COTIDIANO": [0,0,1,1], "ARADO-COTIDIANO": [0,0,1,1],
       "LOC-MARMORTO": [0.04,0.05,0.96,0.95], "LOC-HOMEM-CAVALO": [0.04,0.04,0.96,0.92], "TURNER-RUINAS": [0,0,1,1], "BLES-FOGO": [0,0,1,1], "COROT-SODOMA": [0.03,0.03,0.97,0.97],
       "MARTIN-MEZZOTINTA": [0.06,0.06,0.94,0.80], "LOC-CARVALHO": [0.05,0.04,0.95,0.94], "ALDEGREVER-LAZARO": [0.0,0.0,0.98,0.60], "FUGA-V42": [0.05,0.03,0.95,0.93],
       "LOC-HEBRON": [0.05,0.05,0.95,0.88], "WEST-FUGA": [0,0,1,1]}
usadas = sorted({s["src"] for s in shots}); P = {u: {"box": BOX[u], "sepia": False} for u in usadas}
cfg = {"fps": 30, "w": 1920, "h": 1080, "overlap_s": OVS, "preview_fps": 60, "caption_style": "v4", "karaoke": False, "cap_px": 120, "cap_chars": 42, "cap_bottom": 230, "plates": P, "shots": shots}
json.dump(cfg, open(R / "hnc/shots_proto_b7.json", "w"), ensure_ascii=False, indent=1)
tot = sum(s["dur"] for s in shots) - OVS * sum(1 for s in shots[1:] if s["in"] in OVK)
print("shots", len(shots), "dur_total_s", round(tot, 2), "fim_t1", round(fim_t1, 2), [round(s["dur"], 2) for s in shots])
