"""HNC EP02 v2 - montagem: concatena as cenas pedidas (blk-c<N>/video_mudo.mp4 + stem.wav), trilha Mixkit continua com ducking, loudnorm; cartao final opcional.
Uso: python voz/montar_v2.py DIR_BLOCOS DIR_SAIDA 1,2 [endcard]   (NAO publica)"""
import subprocess, sys, json, tempfile, re
from pathlib import Path
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe(); R = Path(__file__).resolve().parent.parent
D = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True); tmp = Path(tempfile.mkdtemp())
ORDER = [f"c{i}" for i in sys.argv[3].split(",")]; ENDC = len(sys.argv) > 4 and sys.argv[4] == "endcard"; Q = R / "hnc/quarentena"
TRACKS = [t.split("=")[0] for t in json.load(open(R / "voz/ep02_musica.json"))["faixas"]]; XF = 6.0
def run(a): subprocess.run([FF, "-y", "-loglevel", "error"] + a, check=True)
def dur(p):
    e = subprocess.run([FF, "-i", str(p)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e); return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
for b in ORDER: assert (D / f"blk-{b}/video_mudo.mp4").exists() and (D / f"blk-{b}/stem.wav").exists(), f"bloco ausente {b}"
tf = [Q / f"MUS-MK-{s}.mp3" for s in (TRACKS if ENDC else TRACKS[:2])]
for t in tf: assert t.exists(), f"trilha ausente {t.name}"
vids = [(D / f"blk-{b}/video_mudo.mp4").resolve() for b in ORDER]; auds = [(D / f"blk-{b}/stem.wav").resolve() for b in ORDER]
if ENDC:
    ec = tmp / "ec_raw.mp4"; subprocess.run([sys.executable, "-I", str(R / "hnc/endcard.py"), str(ec), "final", "", "0", "Texto base: 1 Samuel 17", "HISTÓRIA NO CHÃO · Davi e Golias"], check=True, cwd=R)
    EC = 14.0; run(["-i", str(ec), "-an", "-vf", "fps=30,scale=1920:1080,format=yuv420p", "-c:v", "libx264", "-crf", "20", "-preset", "fast", str(tmp / "ec.mp4")])
    f = [f"anoisesrc=color=brown:r=44100:a=0.5:d={EC},highpass=f=70,lowpass=f=700,tremolo=f=0.17:d=0.35,aformat=channel_layouts=stereo,volume=0.12[w]",
         f"sine=f=55:r=44100:d={EC},aformat=channel_layouts=stereo,volume=0.05[d1]", f"sine=f=82.4:r=44100:d={EC},aformat=channel_layouts=stereo,volume=0.03[d2]",
         f"[w][d1][d2]amix=inputs=3:normalize=0,afade=t=in:d=0.8,afade=t=out:st={EC - 3.5}:d=3.5[o]"]
    run(["-filter_complex", ";".join(f), "-map", "[o]", "-ar", "44100", "-ac", "2", str(tmp / "ec_stem.wav")]); vids.append(tmp / "ec.mp4"); auds.append(tmp / "ec_stem.wav")
(tmp / "v.txt").write_text("".join(f"file '{v}'\n" for v in vids)); (tmp / "a.txt").write_text("".join(f"file '{a}'\n" for a in auds))
run(["-f", "concat", "-safe", "0", "-i", str(tmp / "v.txt"), "-c", "copy", str(tmp / "video.mp4")])
run(["-f", "concat", "-safe", "0", "-i", str(tmp / "a.txt"), "-ar", "44100", "-ac", "2", str(tmp / "narr.wav")])
TV, TA = dur(tmp / "video.mp4"), dur(tmp / "narr.wav"); T = TV; print("duracao video", round(TV, 2), "audio", round(TA, 2), "dif", round(TA - TV, 3), flush=True)
lens = [dur(t) for t in tf]; seq = list(range(len(tf))); tot = sum(lens) - XF * (len(tf) - 1)
while tot < T + 4: seq += list(range(len(tf))); tot = sum(lens[i] for i in seq) - XF * (len(seq) - 1)
inp = []; g = []
for k, i in enumerate(seq):
    inp += ["-i", str(tf[i])]; g.append(f"[{k}:a]aformat=sample_rates=44100:channel_layouts=stereo,asetpts=PTS-STARTPTS,loudnorm=I=-24:TP=-3:LRA=7,aresample=44100[m{k}]")
cur = "[m0]"
for k in range(1, len(seq)): g.append(f"{cur}[m{k}]acrossfade=d={XF}:c1=tri:c2=tri[x{k}]"); cur = f"[x{k}]"
g.append(f"{cur}atrim=0:{T},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=3,afade=t=out:st={T - 6}:d=6[mus]")
n_in = len(seq); inp += ["-i", str(tmp / "narr.wav")]
g += [f"[{n_in}:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:{T},apad=whole_dur={T},asplit[n1][n2]", "[mus][n1]sidechaincompress=threshold=0.03:ratio=3:attack=80:release=1200[md]",
      "[n2][md]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.89:level=0[mix]"]
run(inp + ["-filter_complex", ";".join(g), "-map", "[mix]", "-ar", "44100", "-ac", "2", str(tmp / "mix.wav")])
r = subprocess.run([FF, "-nostats", "-i", str(tmp / "mix.wav"), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
i = r.rfind("I:"); print("mix", r[i:i + 14].strip(), "| faixas:", [TRACKS[i] for i in seq], flush=True)
nome = "HNC_EP02_V2_FINAL" if ENDC else "HNC_EP02_V2_PILOTO"
run(["-i", str(tmp / "video.mp4"), "-i", str(tmp / "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{T}", "-movflags", "+faststart", str(OUT / f"{nome}_1080p.mp4")])
run(["-i", str(tmp / "video.mp4"), "-i", str(tmp / "mix.wav"), "-map", "0:v", "-map", "1:a", "-vf", "scale=1280:720", "-c:v", "libx264", "-crf", "27", "-maxrate", "1500k", "-bufsize", "3000k", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-t", f"{T}", "-movflags", "+faststart", str(OUT / f"{nome}_720p_leve.mp4")])
for p in sorted(OUT.glob("*.mp4")): print("saida", p.name, round(p.stat().st_size / 1e6, 1), "MB", round(dur(p), 2), "s")
