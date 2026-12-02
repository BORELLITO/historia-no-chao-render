"""HNC - candidatas de TRILHA (Mixkit License). Baixa cada slug (voz/musica_mixkit.py), mede duracao e loudness e gera trecho de 75 s (mp3 96k) para ouvir.
Uso: python voz/musica_candidatas.py run/musica.json /tmp/mus   (json: {"slugs": ["rest-now", ...]})"""
import json, subprocess, sys, os, re
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe(); cfg = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
subprocess.run([sys.executable, "voz/musica_mixkit.py"] + cfg["slugs"], check=False)
led = json.load(open("/tmp/ledger_musica.json")); res = []
for e in led:
    r = dict(e)
    fn = e.get("arquivo")
    if fn and os.path.exists(fn):
        info = subprocess.run([FF, "-i", fn], capture_output=True, text=True).stderr
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info); r["duracao_s"] = round(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)), 1) if m else None
        ln = subprocess.run([FF, "-nostats", "-i", fn, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        i = ln.rfind("I:"); r["lufs"] = ln[i:i + 12].strip() if i >= 0 else None
        ss = max(0, min(30, (r["duracao_s"] or 100) / 4))
        subprocess.run([FF, "-y", "-loglevel", "error", "-ss", str(ss), "-t", "75", "-i", fn, "-ac", "2", "-b:a", "96k", f"{out}/{e['slug']}_75s.mp3"])
        r["trecho"] = f"{e['slug']}_75s.mp3 (a partir de {ss:.0f} s)"
    res.append(r)
json.dump(res, open(f"{out}/ledger_musica_candidatas.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(res, ensure_ascii=False, indent=1))
