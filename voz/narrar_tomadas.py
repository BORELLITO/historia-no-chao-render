"""Voz aberta gratuita (Chatterbox) em VARIAS tomadas por linha, conferidas por Whisper, para escolher a melhor interpretacao.
uso: narrar_tomadas.py ROTEIRO.json REF.wav SAIDA EXAGERO CFG ROTULO"""
import sys, json, time, re, unicodedata, difflib
from pathlib import Path
import numpy as np, torch, soundfile as sf
arq, ref, out, ex, cfg, rot = sys.argv[1:]; out = Path(out); out.mkdir(exist_ok=True); D = json.load(open(arq, encoding="utf8"))
_l = torch.load; torch.load = lambda *a, **k: _l(*a, **{**k, "map_location": torch.device("cpu")})
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
from faster_whisper import WhisperModel
m = ChatterboxMultilingualTTS.from_pretrained(device="cpu"); wh = WhisperModel("medium", device="cpu", compute_type="int8")
norm = lambda s: re.findall(r"[a-z]+", "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn"))
rel = []
for i, fr in enumerate(D["linhas"], 1):
    for t in range(D["tomadas"]):
        torch.manual_seed(4100 + 97 * t + i); t0 = time.time()
        try: x = m.generate(fr, language_id="pt", audio_prompt_path=ref, exaggeration=float(ex), cfg_weight=float(cfg)).squeeze().cpu().numpy().astype("float32")
        except Exception as e: rel.append({"linha": i, "tomada": f"{rot}{t}", "erro": repr(e)[:200]}); continue
        n = f"L{i}_{rot}{t}.wav"; sf.write(str(out / n), x, m.sr); y = np.interp(np.arange(0, len(x) / m.sr, 1 / 16000), np.arange(len(x)) / m.sr, x).astype("float32")
        seg = list(wh.transcribe(y, language="pt", word_timestamps=True, vad_filter=False, condition_on_previous_text=False)[0]); tx = " ".join(s.text for s in seg).strip()
        rel.append({"linha": i, "tomada": f"{rot}{t}", "arq": n, "seg": round(len(x) / m.sr, 2), "nota": round(difflib.SequenceMatcher(None, norm(fr), norm(tx), autojunk=False).ratio(), 3), "ouvido": tx,
                    "palavras": [[w.word.strip(), round(w.start, 2), round(w.end, 2), round(w.probability, 2)] for s in seg for w in s.words], "gerou_s": round(time.time() - t0)})
        print(rel[-1]["linha"], rel[-1]["tomada"], rel[-1]["seg"], rel[-1]["nota"], tx, flush=True)
        json.dump(rel, open(out / f"rel_{rot}.json", "w", encoding="utf8"), ensure_ascii=False)
