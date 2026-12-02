"""HNC - legendas em eventos (estilo longa-metragem/streaming): no maximo 2 linhas, 42 caracteres por linha,
quebra em pontuacao/antes de conjuncao ou preposicao, piramide com a linha de baixo maior, duracao minima ~0,9 s.
Funcoes puras (sem render): usadas por engine_d.py e testadas por voz/teste_legendas.py."""
import re

MAXC = 42
NOFIM = {"a", "o", "as", "os", "um", "uma", "uns", "umas", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "por", "pelo", "pela",
         "para", "com", "sem", "ao", "aos", "e", "ou", "que", "se", "me", "te", "lhe", "não", "nem", "mas", "seu", "sua", "seus", "suas", "meu", "minha"}
COMECA_BEM = {"e", "ou", "mas", "que", "porque", "quando", "como", "para", "por", "com", "sem", "em", "no", "na", "de", "do", "da", "até", "se", "pois"}
FIM_FRASE = re.compile(r"[.!?…]$")
FIM_CLAUSULA = re.compile(r"[,;:]$")


def quebra_2_linhas(words, maxc=MAXC):
    """Melhor quebra de uma lista de palavras em 1 ou 2 linhas (<=maxc). Retorna (linhas[list[list[str]]]) ou None se nao cabe."""
    txt = " ".join(words)
    if len(txt) <= maxc:
        return [list(words)]
    best = None
    for k in range(1, len(words)):
        l1 = " ".join(words[:k]); l2 = " ".join(words[k:])
        if len(l1) > maxc or len(l2) > maxc:
            continue
        cost = abs(len(l2) - (len(l1) + 6))  # piramide: linha de baixo um pouco maior
        if len(l1) > len(l2): cost += 10
        pw = words[k - 1].lower().strip(",.;:!?…"); nw = words[k].lower().strip(",.;:!?…")
        if FIM_CLAUSULA.search(words[k - 1]) or FIM_FRASE.search(words[k - 1]): cost -= 8
        elif pw in NOFIM: cost += 9
        if nw in COMECA_BEM: cost -= 3
        if k <= 1 or len(words) - k <= 1: cost += 12  # evita 1 palavra sozinha
        if best is None or cost < best[0]: best = (cost, k)
    if best is None:
        return None
    k = best[1]
    return [list(words[:k]), list(words[k:])]


def divide_eventos(words, times, min_dur=0.9, max_dur=7.0):
    """words: lista de tokens; times: [[ini,fim],...] em segundos (qualquer referencia). Retorna eventos
    [{"i0","i1","linhas","t0","t1"}] cobrindo todas as palavras, cada um com <=2 linhas."""
    n = len(words); chunks = []; cur = []
    def fecha():
        nonlocal cur
        if cur: chunks.append(cur); cur = []
    for i, w in enumerate(words):
        cand = cur + [i]
        ok = quebra_2_linhas([words[j] for j in cand]) is not None
        if cur and not ok:
            fecha(); cand = [i]
        cur = cand
        txt = " ".join(words[j] for j in cur)
        if FIM_FRASE.search(w) and len(txt) >= 6: fecha()
        elif FIM_CLAUSULA.search(w) and len(txt) >= 30: fecha()
    fecha()
    # junta eventos muito curtos com o vizinho se couber
    def dur(c): return times[c[-1]][1] - times[c[0]][0]
    mudou = True
    while mudou:
        mudou = False
        for k, c in enumerate(chunks):
            if dur(c) >= min_dur or len(chunks) == 1: continue
            for nb in (k + 1, k - 1):
                if 0 <= nb < len(chunks):
                    m = (c + chunks[nb]) if nb > k else (chunks[nb] + c)
                    if quebra_2_linhas([words[j] for j in m]) is not None and dur(m) <= max_dur:
                        lo = min(k, nb); chunks[lo:lo + 2] = [m]; mudou = True; break
            if mudou: break
    ev = []
    for c in chunks:
        ls = quebra_2_linhas([words[j] for j in c]); ev.append({"i0": c[0], "i1": c[-1], "linhas": ls, "t0": times[c[0]][0], "t1": times[c[-1]][1]})
    return ev


def janelas(ev, lead=0.15, tail=0.40, gap=0.05, min_dur=0.9, lim0=None, lim1=None):
    """Define quando cada evento aparece: [t0-lead, t1+tail], sem sobrepor o proximo e com duracao minima."""
    for k, e in enumerate(ev):
        a = e["t0"] - lead; b = e["t1"] + tail
        if k + 1 < len(ev): b = min(b, ev[k + 1]["t0"] - lead - gap)
        if b - a < min_dur: b = a + min_dur
        if k + 1 < len(ev): b = min(b, ev[k + 1]["t0"] - lead - gap) if (ev[k + 1]["t0"] - lead - gap) - a >= 0.5 else b
        e["a"], e["b"] = a, b
    return ev


def limpa_fim(t):
    """Fim da legenda: sem ponto final nem , : ; (mantem ? e !)."""
    t = t.rstrip()
    while t and t[-1] in ".,;:\u2026": t = t[:-1].rstrip()
    return t

def limpa_texto(t):
    """Sem reticencias nem travessao decorativo."""
    return t.replace("\u2026", "").replace("...", "").replace(" \u2014 ", ", ").replace("\u2014", ", ").replace(" - ", ", ")
