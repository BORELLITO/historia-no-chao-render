"""EP02 - alinha o texto falado de cada cena (voz/ep02/texto_trechos.json) ao audio (voz/ep02/C<n>.flac), palavra a palavra.
Grava voz/ep02/alinhamento.json (mesmo formato do EP01). Reusa alinhar/frases/transcrever de voz/align.py."""
import json, sys, subprocess
from pathlib import Path
sys.path.insert(0, "voz")
import align as A
voz = Path("voz/ep02"); tx = json.loads((voz / "texto_trechos.json").read_text(encoding="utf8"))
res = {"fonte_texto": tx["fonte"], "trechos": {}}; t_global = 0.0; tot = tot_casou = 0
for tid in tx["ordem"]:
    n = tid[1:]; f = voz / f"C{n}.flac"
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout)
    words = tx["trechos"][tid].split(); asr = A.transcrever(f); al = A.alinhar(words, asr)
    pal = [{"w": w, "ini": round(a, 3), "fim": round(b, 3), "casou": c} for w, (a, b, c) in zip(words, al)]
    casou = sum(1 for p in pal if p["casou"])
    res["trechos"][tid] = {"duracao_s": round(dur, 2), "inicio_global_s": round(t_global, 2), "palavras": pal, "frases": A.frases(pal), "cobertura": round(casou / len(pal), 3), "palavras_asr": len(asr)}
    print(f"EP02_ALIGN {tid} palavras {len(pal)} casadas {casou} cobertura {casou/len(pal):.2%} dur {dur:.1f}s inicio_global {t_global:.1f}s", flush=True)
    tot += len(pal); tot_casou += casou; t_global += dur
res["cobertura_total"] = round(tot_casou / tot, 3); res["duracao_total_s"] = round(t_global, 2)
(voz / "alinhamento.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf8")
print(f"EP02_ALIGN_TOTAL palavras {tot} cobertura {tot_casou/tot:.2%} duracao {t_global:.1f}s")
sys.exit(0 if tot_casou / tot >= 0.9 else 6)
