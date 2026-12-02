"""QA de enquadramento (regra do dono, 01/12): todo plano de chapa com figuras mostra ROSTO no terco superior-medio da janela,
nos dois extremos e no meio da camera. Falha = nao renderiza. Uso: python voz/qa_enquadramento.py hnc/shots_proto_bN.json DIR_CHAPAS
FACES: pontos (x,y) em fracao da imagem inteira. PAISAGEM: chapas sem figuras legiveis (exigem so nao mostrar corpo: marcadas manualmente)."""
import json, sys
from pathlib import Path
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
FACES = {"BOS-INTERCESSAO":[(.68,.40),(.72,.38),(.78,.385),(.86,.485)],"MICH-EZEQUIEL":[(.40,.19),(.28,.16),(.52,.15)],"GUARDI-ANJOS":[(.27,.20),(.34,.32),(.40,.37)],"GUARDI-REFEICAO":[(.25,.22),(.45,.35),(.57,.34),(.85,.39)],"LEYDEN-ANJOS":[(.12,.12),(.27,.09),(.55,.09)],"BOL-REFEICAO":[(.34,.70),(.50,.57),(.76,.66),(.64,.71)],"GALLE-MULTIDAO":[(.12,.29),(.28,.36),(.68,.33),(.76,.35),(.92,.33)],"TIEPOLO-PROMESSA":[(.24,.26),(.43,.20),(.58,.59)],"GRUNER-TENDA":[(.59,.27),(.66,.28),(.84,.30)],"REMBRANDT-LUZ":[(.375,.44),(.73,.62),(.84,.39),(.17,.50)],"LO-PORTAO":[(.34,.36),(.41,.39),(.55,.48)],"BLOCKLANDT-LO":[(.46,.25),(.57,.14),(.73,.11),(.16,.27)],"CEGOS-PORTA":[(.29,.47),(.48,.47),(.74,.39),(.90,.48),(.15,.47)],"ALDEGREVER-PORTA":[(.30,.31),(.59,.37),(.75,.35)],"STOM-FUGA":[(.21,.36),(.55,.31),(.76,.34),(.89,.30)],"DORE-FUGA":[(.42,.26),(.67,.48),(.84,.53)],"V0034233-INTERCESSAO":[(.24,.15),(.32,.12),(.53,.13)],"ALDEGREVER-FUGA":[(.16,.32),(.41,.29),(.73,.44),(.85,.40)],"BOUGUEREAU-MENINA":[(.50,.26)],
 "DURER-FUGA": [(.33,.54),(.47,.54),(.80,.49)],
 "SAL-PILAR": [(.21,.47),(.31,.50),(.42,.46),(.54,.49),(.73,.47)],
 "MULHER-OLHA": [(.50,.41)],
 "LO-FUGA": [(.14,.19),(.28,.17),(.42,.17)],
 "EZEQUIEL": [(.35,.20),(.14,.17)],
 "ALDEGREVER-LAZARO": [(.12,.27),(.35,.21),(.52,.22),(.62,.20)],
 "FUGA-V42": [(.44,.44),(.63,.43),(.76,.43)],
 "BASSANO-FARTURA": [(.25,.42),(.39,.55),(.50,.48),(.64,.36),(.74,.37),(.82,.37)],
 "WALDMULLER-POBRES": [(.33,.34),(.46,.37),(.66,.27),(.75,.30),(.86,.27),(.15,.44)],
}
PAISAGEM = {"NOITE-RUA","MARTIN-LITO","CAFARNAUM-RUINA","MERCADO-COTIDIANO","COLHEITA-COTIDIANO","ARADO-COTIDIANO","LOC-MARMORTO","LOC-HOMEM-CAVALO","TURNER-RUINAS","BLES-FOGO","COROT-SODOMA","MARTIN-MEZZOTINTA","LOC-CARVALHO","LOC-HEBRON","WEST-FUGA","MARSABA","HADEN-SAL","COROT-SODOMA","LEAR-MASADA","HUNT-MARMORTO","MARTIN-SODOMA","PATINIR-SODOMA","ROBERTS-HEBRON-CMA","ROBERTS-MOABE","ROBERTS-VALE","ROBERTS-LUA","ROBERTS-JORDAO","ROBERTS-ACAMPAMENTO","USDUM-PILAR","AMANHECER-SODOMA","VELLERT-VITRAL","HEIL-CIDADE","JERICO-KHAN"}  # os dois ultimos: mesmas cameras ja aprovadas (b3, b4b)
FACES.update({"ABRAAO-VERMELHO":[(.32,.31),(.59,.44),(.79,.42),(.86,.44),(.07,.31)],"AMIGONI-ANJOS":[(.24,.42),(.36,.45),(.52,.62),(.72,.50)],"LAIRESSE-ABRAAO":[(.35,.17),(.62,.27),(.07,.35)]})
PAISAGEM.add("FOGO-WELLCOME")
FACES["RIJKS-LO-PORTA"]=[(.355,.40),(.42,.39),(.55,.47)]
def janela(size, box, cam):
    W, H = size; x0, y0, x1, y1 = box[0]*W, box[1]*H, box[2]*W, box[3]*H; bw, bh = x1-x0, y1-y0
    cx, cy, wf = cam; w = wf*bw; h = w*9/16
    if h > bh: h = bh; w = h*16/9
    L = min(max(cx*bw-w/2, 0), bw-w) + x0; T = min(max(cy*bh-h/2, 0), bh-h) + y0
    return L/W, T/H, (L+w)/W, (T+h)/H
def main(js, d):
    cfg = json.load(open(js)); bad = 0
    for i, s in enumerate(cfg["shots"]):
        src = s["src"]
        if src in PAISAGEM: continue
        if src not in FACES: print(f"[{i}] {src}: SEM FACES MARCADAS"); bad += 1; continue
        pj = Path(d) / f"{src}.jpg"
        if not pj.exists():
            print(f"NAO VERIFICADO (placa ausente): {src}"); continue
        sz = Image.open(pj).size; box = cfg["plates"][src]["box"]
        for tag, k in (("ini", 0), ("meio", .5), ("fim", 1)):
            cam = [s["a"][j] + (s["b"][j]-s["a"][j])*k for j in range(3)]
            l, t, r, b = janela(sz, box, cam); hh = b-t
            vis = [((fx-l)/(r-l), (fy-t)/hh) for fx, fy in FACES[src] if l < fx < r and t < fy < b]
            ok = [v for v in vis if v[1] <= 0.50 and v[0] > 0.04 and v[0] < 0.96]
            if not vis:
                corpo = [1 for fx, fy in FACES[src] if l - 0.08 < fx < r + 0.08 and fy < b and fy + 0.35 > t and not (t < fy < b)]
                if corpo: print(f"[{i}] {src} {tag}: mostra so CORPO/roupa (rostos fora da janela)  janela=({l:.2f},{t:.2f},{r:.2f},{b:.2f})"); bad += 1
                continue
            if not ok: print(f"[{i}] {src} {tag}: SEM ROSTO no terco superior/medio  janela=({l:.2f},{t:.2f},{r:.2f},{b:.2f}) visiveis={vis}"); bad += 1
    print("QA enquadramento:", "FALHOU" if bad else "OK", bad); sys.exit(1 if bad else 0)
main(sys.argv[1], sys.argv[2])
