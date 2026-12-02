"""HNC EP01 - MONTAGEM FINAL (nao publica). Usa os blocos renderizados em 1920x1080 (video_mudo.mp4 + stem.wav sem trilha por bloco), o cartao final e UMA trilha continua:
Drawing the Sky -> Red Lights Adhafera -> Rest Now (Mixkit License, baixadas pelo CI), com fade-in no inicio, crossfades entre faixas, ducking sob a voz e fade-out no fim.
Uso: python voz/montar_final.py DIR_BLOCOS DIR_SAIDA   (DIR_BLOCOS/blk-b1/video_mudo.mp4 e stem.wav ...)"""
import subprocess, sys, json, tempfile
from pathlib import Path
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe(); R = Path(__file__).resolve().parent.parent
D = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True); tmp = Path(tempfile.mkdtemp())
ORDER = ["b1", "b2", "b3", "b4a", "b4b", "b5", "b6", "b7", "b8", "b9"]
Q = R / "hnc/quarentena"; TRACKS = [("drawing-the-sky", 0), ("red-lights-adhafera", 0), ("rest-now", 0)]
def run(a): subprocess.run([FF, "-y", "-loglevel", "error"] + a, check=True)
def dur(p):
    e = subprocess.run([FF, "-i", str(p)], capture_output=True, text=True).stderr
    import re; m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e); return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
for b in ORDER: assert (D / f"blk-{b}/video_mudo.mp4").exists() and (D / f"blk-{b}/stem.wav").exists(), f"bloco ausente {b}"
for s, _ in TRACKS: assert (Q / f"MUS-MK-{s}.mp3").exists(), f"trilha ausente {s}"
# cartao final 1920x1080/30 fps (video) + audio sintetico (vento+drone, fade-out 3,5 s) SEM trilha
ec = tmp / "ec_raw.mp4"; subprocess.run([sys.executable, "-I", str(R / "hnc/endcard.py"), str(ec), "final"], check=True, cwd=R)
EC = 14.0
run(["-i", str(ec), "-an", "-vf", "fps=30,scale=1920:1080,format=yuv420p", "-c:v", "libx264", "-crf", "20", "-preset", "fast", str(tmp / "ec.mp4")])
f = [f"anoisesrc=color=brown:r=44100:a=0.5:d={EC},highpass=f=70,lowpass=f=700,tremolo=f=0.17:d=0.35,aformat=channel_layouts=stereo,volume=0.12[w]",
     f"sine=f=55:r=44100:d={EC},aformat=channel_layouts=stereo,volume=0.05[d1]", f"sine=f=82.4:r=44100:d={EC},aformat=channel_layouts=stereo,volume=0.03[d2]",
     f"[w][d1][d2]amix=inputs=3:normalize=0,afade=t=in:d=0.8,afade=t=out:st={EC - 3.5}:d=3.5[o]"]
run(["-filter_complex", ";".join(f), "-map", "[o]", "-ar", "44100", "-ac", "2", str(tmp / "ec_stem.wav")])
# video e narracao concatenados
vl = tmp / "v.txt"; vl.write_text("".join(f"file '{(D / f'blk-{b}/video_mudo.mp4').resolve()}'\n" for b in ORDER) + f"file '{tmp / 'ec.mp4'}'\n")
al = tmp / "a.txt"; al.write_text("".join(f"file '{(D / f'blk-{b}/stem.wav').resolve()}'\n" for b in ORDER) + f"file '{tmp / 'ec_stem.wav'}'\n")
run(["-f", "concat", "-safe", "0", "-i", str(vl), "-c", "copy", str(tmp / "video.mp4")])
run(["-f", "concat", "-safe", "0", "-i", str(al), "-ar", "44100", "-ac", "2", str(tmp / "narr.wav")])
TV, TA = dur(tmp / "video.mp4"), dur(tmp / "narr.wav"); T = TV
print("duracao video", round(TV, 2), "narracao+efeitos", round(TA, 2), "diferenca", round(TA - TV, 3), flush=True)
# trilha continua: faixa1 [0,196] ; faixa2 entra em 188 (crossfade 8 s) ate 472 ; faixa3 entra em T-26 (crossfade 6 s)
XF1, XF2 = 8.0, 6.0; L1 = 196.0; t3 = T - 26.0; L2 = (t3 + XF2) - (L1 - XF1)
assert L2 < 296, L2
def tr(i, s, L, tag): return (f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:{L},asetpts=PTS-STARTPTS,loudnorm=I=-24:TP=-3:LRA=7,aresample=44100[{tag}]")
g = [tr(0, 0, L1, "m1"), tr(1, 0, L2, "m2"), tr(2, 0, 40, "m3"),
     f"[m1][m2]acrossfade=d={XF1}:c1=tri:c2=tri[x1]", f"[x1][m3]acrossfade=d={XF2}:c1=tri:c2=tri[x2]",
     f"[x2]atrim=0:{T},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=3,afade=t=out:st={T - 5}:d=5[mus]",
     f"[0:a]anullsink" if False else "",
     ]
g = [x for x in g if x]
nar = f"[3:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:{T},apad=whole_dur={T},asplit[n1][n2]"
g += [nar, "[mus][n1]sidechaincompress=threshold=0.03:ratio=3:attack=80:release=1200[md]", "[n2][md]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.89:level=0[mix]"]
inp = []
for s, _ in TRACKS: inp += ["-i", str(Q / f"MUS-MK-{s}.mp3")]
inp += ["-i", str(tmp / "narr.wav")]
run(inp + ["-filter_complex", ";".join(g), "-map", "[mix]", "-ar", "44100", "-ac", "2", str(tmp / "mix.wav")])
r = subprocess.run([FF, "-nostats", "-i", str(tmp / "mix.wav"), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
i = r.rfind("I:"); print("mix", r[i:i + 14].strip(), "| TP", r[r.rfind("Peak:"):r.rfind("Peak:") + 16].strip(), flush=True)
# envelope da trilha (QA objetivo dos fades): RMS da faixa 'mus' sozinha em janelas
run(inp + ["-filter_complex", ";".join(g[:-3]), "-map", "[mus]", "-ar", "22050", "-ac", "1", str(tmp / "mus_only.wav")])
import numpy as np
x = np.frombuffer(subprocess.run([FF, "-loglevel", "error", "-i", str(tmp / "mus_only.wav"), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
sr = 22050; env = {}
for lab, a, b in [("0-1 s", 0, 1), ("1-2 s", 1, 2), ("2-3 s", 2, 3), ("3-6 s", 3, 6), ("meio 100-103", 100, 103), ("cruz1 188-196", 188, 196), ("cruz2", t3, t3 + XF2), ("fim -6..-5", T - 6, T - 5), ("fim -3..-2", T - 3, T - 2), ("fim -1..0", T - 1, T)]:
    seg = x[int(a * sr):int(b * sr)]; env[lab] = round(float(np.sqrt((seg ** 2).mean())) if len(seg) else -1, 4)
print("ENVELOPE_TRILHA_RMS", json.dumps(env, ensure_ascii=False), flush=True)
# mux final: video copiado (1080p) e versao leve 720p para assistir
run(["-i", str(tmp / "video.mp4"), "-i", str(tmp / "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{T}", "-movflags", "+faststart", str(OUT / "HNC_EP01_FINAL_1080p.mp4")])
run(["-i", str(tmp / "video.mp4"), "-i", str(tmp / "mix.wav"), "-map", "0:v", "-map", "1:a", "-vf", "scale=1280:720", "-c:v", "libx264", "-crf", "28", "-maxrate", "1200k", "-bufsize", "2400k", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-t", f"{T}", "-movflags", "+faststart", str(OUT / "HNC_EP01_FINAL_720p_leve.mp4")])
for p in sorted(OUT.glob("*.mp4")): print("saida", p.name, round(p.stat().st_size / 1e6, 1), "MB", round(dur(p), 2), "s")
