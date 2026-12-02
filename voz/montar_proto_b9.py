"""HNC EP01 - PROTOTIPO do bloco 9 (T9, 42,7 s): direcao revisada. 6 planos, identidade unica (todas as chapas em sepia), cortes em fronteira de frase,
fumaca entra na palavra 'fumaca' (8,42 s), corte seco na cidade. Saida: hnc/shots_proto_b9.json + hnc/manifest_proto_b9.json. ARTE PROVISORIA, nao aprovada."""
import json, glob, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "voz"))
from mapa_planos import global_words
OVS = 1.0; FPS = 60
al = json.load(open(R / "voz/alinhamento.json")); gw = [w for w in global_words(al) if w["tid"] == "T9"]
# (chapa, texto, mov a, mov b, fx extra, entrada)
OVK = ("dissolve", "flare", "mist")
PLANOS = [
 ("VELLERT-VITRAL", "Volte à primeira cena. Abraão, de madrugada, olhando a fumaça subir.", [.45,.34,.80], [.45,.34,.65], {"bloom": 0.6, "parallax": 30}, "dissolve"),
 ("VELLERT-VITRAL", "Ele tinha pedido por cinquenta. Por dez.", [.45,.34,.65], [.45,.24,.55], {"bloom": 0.6, "parallax": 30}, "cut"),
 ("HEIL-CIDADE", "A cidade não foi poupada.", [.65,.45,.90], [.78,.42,.62], {"bloom": 0.5, "embers": 0.3}, "dissolve"),
 ("HEIL-CIDADE", "O texto diz que, quando Deus destruiu aquelas cidades,", [.78,.42,.62], [.70,.40,.70], {"bloom": 0.5, "embers": 0.3}, "cut"),
 ("STOM-FUGA", "lembrou-se de Abraão e tirou Ló do meio da destruição.", [.50,.40,.90], [.60,.42,.62], {"haze": 0.06}, "dissolve"),
 ("DORE-FUGA", "Sodoma lembra que existe justiça.", [.50,.38,.90], [.56,.36,.60], {"haze": 0.08, "bloom": 0.4}, "dissolve"),
 ("V0034233-INTERCESSAO", "E lembra também que existe alguém que se aproxima, número por número,", [.40,.20,.85], [.42,.18,.60], {"haze": 0.06}, "dissolve"),
 ("ALDEGREVER-FUGA", "pela vida de quem nem era da sua cidade.", [.45,.33,.90], [.55,.36,.60], {"haze": 0.06}, "dissolve"),
 ("BOUGUEREAU-MENINA", "Agora uma pergunta, e ela é para você:", [.50,.30,.85], [.50,.30,.72], {"haze": 0.04}, "dissolve"),
 ("BOUGUEREAU-MENINA", "quando foi a última vez que você se aproximou para interceder por alguém?", [.50,.30,.72], [.50,.29,.58], {"haze": 0.04}, "cut"),
 ("JERICO-KHAN", "Se quiser, conte nos comentários.", [.40,.40,.90], [.55,.45,.70], {"haze": 0.06}, "dissolve"),
 ("JERICO-KHAN", "Inscreva-se no canal para o próximo episódio.", [.55,.45,.70], [.50,.40,.85], {"haze": 0.06}, "cut"),
]
PLANOS = [(a_,b_,[min(max(c_[0],c_[2]/2),1-c_[2]/2),c_[1],c_[2]],[min(max(d_[0],d_[2]/2),1-d_[2]/2),d_[1],d_[2]],e_,f_) for a_,b_,c_,d_,e_,f_ in PLANOS]  # janela sempre dentro da chapa (sem borda espelhada)
GRADE = {"sat": 0.62, "warm": 1.0, "contrast": 1.14}
TONE = {"sh": [0.07, 0.10, 0.17], "hi": [1.0, 0.86, 0.62], "m": 0.42}  # sombras azul-petroleo profundo, luzes ambar: UMA assinatura para todas as chapas
k = 0; seg = []
for _, txt, *_ in PLANOS:
    toks = txt.split(); s = gw[k:k + len(toks)]
    assert [w["w"] for w in s] == toks, f"palavras nao conferem: {txt[:30]}"; seg.append(s); k += len(toks)
assert k == len(gw), (k, len(gw))
T0G = al["trechos"]["T9"]["inicio_global_s"]
fim_t1 = al["trechos"]["T9"]["inicio_global_s"] + al["trechos"]["T9"]["duracao_s"]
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
BOX = {"VELLERT-VITRAL": [0.15,0,0.85,0.70], "HEIL-CIDADE": [0,0,1,1], "STOM-FUGA": [0.02,0.02,0.98,0.98], "DORE-FUGA": [0.02,0.02,0.98,0.96],
       "V0034233-INTERCESSAO": [0.04,0.02,0.96,0.96], "ALDEGREVER-FUGA": [0.04,0.03,0.96,0.97], "BOUGUEREAU-MENINA": [0.02,0.02,0.98,0.98], "JERICO-KHAN": [0.02,0.02,0.98,0.90]}
usadas = sorted({s["src"] for s in shots}); P = {u: {"box": BOX[u], "sepia": False} for u in usadas}
cfg = {"fps": 30, "w": 1920, "h": 1080, "overlap_s": OVS, "preview_fps": 60, "caption_style": "v4", "karaoke": False, "cap_px": 120, "cap_chars": 42, "cap_bottom": 230, "plates": P, "shots": shots}
json.dump(cfg, open(R / "hnc/shots_proto_b9.json", "w"), ensure_ascii=False, indent=1)
tot = sum(s["dur"] for s in shots) - OVS * sum(1 for s in shots[1:] if s["in"] in OVK)
print("shots", len(shots), "dur_total_s", round(tot, 2), "fim_t1", round(fim_t1, 2), [round(s["dur"], 2) for s in shots])
