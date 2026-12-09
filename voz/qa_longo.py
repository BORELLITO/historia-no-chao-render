#!/usr/bin/env python3
"""QA do video longo (norma V2.0, docs/10 do repo privado). Custo zero, sem rede.
Uso: python voz/qa_longo.py [--grupos hnc/grupos_chapa.json] [--ledger a.json ...] [--mapa mapa.json] shots1.json shots2.json ...
Checagens:
 1. IMAGEM UNICA: cada chapa (src) em UM plano so no video; chapas do mesmo grupo
    (mesma obra em impressoes/recortes diferentes) contam como a mesma imagem.
 2. DIREITOS: toda chapa usada precisa estar em algum ledger (licenca registrada).
 3. MAPA (opcional): todo plano mapeado a versiculo {src: {"ref": "1 Samuel 17:4"}}.
Saida: exit 0 = OK; exit 6 = falha bloqueadora (nao renderizar)."""
import argparse, json, sys, collections

def carregar_shots(path):
    d = json.load(open(path, encoding="utf-8"))
    return d["shots"] if isinstance(d, dict) else d

def analisar(arquivos_shots, grupos=None, ledgers=(), mapa=None):
    grupos = grupos or {}
    usos = collections.defaultdict(list)
    for f in arquivos_shots:
        for i, s in enumerate(carregar_shots(f)):
            src = s.get("src")
            if not src:
                continue
            usos[grupos.get(src, src)].append((f, i, src))
    erros, avisos = [], []
    for g, lst in usos.items():
        if len(lst) > 1:
            erros.append(f"IMAGEM REPETIDA {g}: " + "; ".join(f"{f.split('/')[-1]}#{i}({s})" for f, i, s in lst))
    if ledgers:
        conhecidos = set()
        for lf in ledgers:
            d = json.load(open(lf, encoding="utf-8"))
            for e in (d if isinstance(d, list) else d.get("obras", d.get("items", []))):
                if isinstance(e, dict):
                    conhecidos.add(e.get("id") or e.get("key"))
        for g, lst in usos.items():
            for f, i, s in lst:
                if s not in conhecidos:
                    erros.append(f"SEM LEDGER DE DIREITOS: {s} ({f.split('/')[-1]}#{i})")
    if mapa is not None:
        for g, lst in usos.items():
            for f, i, s in lst:
                if not (mapa.get(s) or {}).get("ref"):
                    erros.append(f"SEM VERSICULO NO MAPA: {s}")
    return erros, avisos, sum(len(v) for v in usos.values())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shots", nargs="+")
    ap.add_argument("--grupos")
    ap.add_argument("--ledger", action="append", default=[])
    ap.add_argument("--mapa")
    a = ap.parse_args()
    grupos = json.load(open(a.grupos, encoding="utf-8")) if a.grupos else {}
    mapa = json.load(open(a.mapa, encoding="utf-8")) if a.mapa else None
    erros, avisos, n = analisar(a.shots, grupos, a.ledger, mapa)
    print(f"planos com chapa: {n}")
    for e in erros: print("ERRO", e)
    for w in avisos: print("AVISO", w)
    print("QA_LONGO_OK" if not erros else f"QA_LONGO_FALHA {len(erros)}")
    sys.exit(0 if not erros else 6)

if __name__ == "__main__":
    main()
