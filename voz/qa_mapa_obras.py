#!/usr/bin/env python3
"""QA do mapa de obras de um episodio LONGO (V2.0 secoes 10, 39, 64, 73; docs/10 e docs/11 do repo privado).
Custo zero, sem rede. Uso: python voz/qa_mapa_obras.py hnc/ep02_obras.json [--duracoes 1=53.9,2=42.3,...] [--max-seg 25]
Bloqueia (exit 6): id duplicado, status invalido, obra UTILIZAVEL sem cena/versiculo/licenca/tipo,
mesma chapa (grupo) UTILIZAVEL duas vezes, licenca incerta ('?') em obra UTILIZAVEL, CC BY sem marcar credito.
Avisa: cena sem obra, cena com mais de --max-seg s por obra, obra FLAG_NUDEZ pendente de decisao do dono."""
import argparse, collections, json, sys

STATUS = {"UTILIZAVEL", "FLAG_NUDEZ", "RESERVA", "RESERVA_FORA_DO_ROTEIRO", "RESERVA_PRECISA_OK_DONO",
          "RESERVA_FOTO_EXCEDENTE", "RESERVA_BAIXA_RESOLUCAO", "DESCARTE_OU_RESERVA", "DESCARTADA", "RESERVA_LICENCA_A_CONFIRMAR"}

def analisar(obras, duracoes=None, max_seg=25.0):
    erros, avisos = [], []
    ids = collections.Counter(o.get("id") for o in obras)
    for i, n in ids.items():
        if n > 1: erros.append(f"ID DUPLICADO: {i}")
    uso = collections.defaultdict(list)
    for o in obras:
        if o.get("status") not in STATUS:
            erros.append(f"STATUS INVALIDO em {o.get('id')}: {o.get('status')}")
        if o.get("status") != "UTILIZAVEL":
            if o.get("status") == "FLAG_NUDEZ":
                avisos.append(f"NUDEZ PENDENTE (decisao do dono): {o['id']}")
            continue
        for k in ("cena", "versiculo", "licenca", "tipo", "grupo"):
            if not o.get(k): erros.append(f"{o['id']}: falta {k}")
        if "?" in str(o.get("licenca", "")): erros.append(f"{o['id']}: licenca incerta ({o['licenca']}); confirmar antes de usar")
        if "BY" in str(o.get("licenca", "")) and "credito" not in str(o.get("obs", "")).lower():
            erros.append(f"{o['id']}: licenca {o['licenca']} exige credito; escrever 'credito' em obs e na descricao")
        uso[o.get("grupo")].append(o["id"])
    for g, l in uso.items():
        if len(l) > 1: erros.append(f"IMAGEM REPETIDA (mesma chapa {g}): {', '.join(l)}")
    por_cena = collections.Counter(o["cena"] for o in obras if o.get("status") == "UTILIZAVEL" and o.get("cena"))
    if duracoes:
        for c, d in sorted(duracoes.items()):
            n = por_cena.get(c, 0)
            if n == 0: avisos.append(f"CENA {c} SEM OBRA ({d:.0f} s)")
            elif d / n > max_seg: avisos.append(f"CENA {c}: {d / n:.1f} s por obra (> {max_seg:.0f})")
    return erros, avisos, dict(sorted(por_cena.items()))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mapa"); ap.add_argument("--duracoes", default=""); ap.add_argument("--max-seg", type=float, default=25.0)
    a = ap.parse_args()
    dur = {int(k): float(v) for k, v in (p.split("=") for p in a.duracoes.split(",") if p)}
    erros, avisos, cena = analisar(json.load(open(a.mapa, encoding="utf-8")), dur, a.max_seg)
    print("obras UTILIZAVEIS por cena:", cena, "total", sum(cena.values()))
    for x in avisos: print("AVISO", x)
    for x in erros: print("ERRO", x)
    print("QA_MAPA_OK" if not erros else f"QA_MAPA_FALHA {len(erros)}")
    sys.exit(0 if not erros else 6)

if __name__ == "__main__": main()
