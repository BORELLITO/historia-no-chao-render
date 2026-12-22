"""HNC EP02 v2 - stem de UMA cena com DESENHO DE SOM sintetizado (sem trilha; a trilha entra na montagem):
narracao (Chatterbox aprovada) + vento + drone + efeitos guiados pelo shots json (boom+swell nos cartoes, whoosh nos flares, brisa nas nevoas, ambiente 'crowd' por plano).
Uso: python voz/audio_ep02v2.py N shots.json saida.wav DUR"""
import subprocess, sys, json
from pathlib import Path
R = Path(__file__).resolve().parent.parent
n, shp, saida, DUR = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]); voz = str(R / f"voz/ep02/C{n}.flac")
S = json.load(open(shp))["shots"]; OV = json.load(open(shp))["overlap_s"]
starts = []; pos = 0.0
for i, s in enumerate(S):
    if i and s.get("in", "dissolve") in ("dissolve", "flare", "mist"): pos -= OV
    starts.append(pos); pos += s["dur"]
cues = []  # (tipo, t, dur)
for i, s in enumerate(S):
    t = starts[i]
    if s.get("kind") == "card": cues += [("swell", t, 1.6), ("boom", t + 0.5, 0)]
    elif s.get("in") == "flare": cues.append(("whoosh", t, 0))
    elif s.get("in") == "mist": cues.append(("breeze", t, 0))
    if s.get("amb") == "crowd": cues.append(("crowd", t + 0.3, s["dur"] - 1.0))
    for e in s.get("sfx", []): cues.append((e["k"], t + e["t"], e.get("d", 0)))
f = [f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,loudnorm=I=-18:TP=-2,apad=whole_dur={DUR},atrim=0:{DUR}[v]",
     f"anoisesrc=color=brown:r=44100:a=0.5:d={DUR},highpass=f=70,lowpass=f=700,tremolo=f=0.17:d=0.35,aformat=channel_layouts=stereo,volume='0.17*clip(t/2.5,0,1)':eval=frame[wind]",
     f"sine=f=55:r=44100:d={DUR},aformat=channel_layouts=stereo,volume=0.045[d1]", f"sine=f=82.4:r=44100:d={DUR},aformat=channel_layouts=stereo,volume=0.028[d2]"]
mix = ["[v]", "[wind]", "[d1]", "[d2]"]
def add(name, src, delay):
    f.append(f"{src},aformat=sample_rates=44100:channel_layouts=stereo,adelay={int(max(0, delay) * 1000)}|{int(max(0, delay) * 1000)}[{name}]"); mix.append(f"[{name}]")
for k, (tp, t, d) in enumerate(cues):
    nm = f"c{k}"
    if tp == "boom":
        add(nm, "sine=f=46:r=44100:d=2.4,afade=t=out:st=0.1:d=2.3,volume=0.42", t)
    elif tp == "swell":
        add(nm, f"anoisesrc=color=pink:r=44100:d={d},highpass=f=350,lowpass=f=3200,afade=t=in:d={d},afade=t=out:st={d - 0.15}:d=0.15,volume=0.11", t - d + 0.5 if False else max(0, t - d + 0.5))
    elif tp == "whoosh":
        add(nm, "anoisesrc=color=white:r=44100:d=1.4,bandpass=f=1400:width_type=h:w=1100,afade=t=in:d=0.5,afade=t=out:st=0.5:d=0.9,volume=0.07", t - 0.1)
    elif tp == "breeze":
        add(nm, "anoisesrc=color=pink:r=44100:d=2.2,bandpass=f=700:width_type=h:w=900,afade=t=in:d=1.0,afade=t=out:st=1.0:d=1.2,volume=0.06", t - 0.2)
    elif tp == "crowd":
        add(nm, f"anoisesrc=color=pink:r=44100:d={d},bandpass=f=520:width_type=h:w=700,tremolo=f=3.1:d=0.35,afade=t=in:d=1.5,afade=t=out:st={max(0.1, d - 1.5)}:d=1.5,volume=0.055", t)
    elif tp == "clank":
        add(nm, "sine=f=1850:r=44100:d=0.5,afade=t=out:st=0:d=0.45,volume=0.05", t)
    elif tp == "stone":
        add(nm, "sine=f=70:r=44100:d=0.7,afade=t=out:st=0:d=0.65,volume=0.5", t)
    elif tp == "sling":
        add(nm, "anoisesrc=color=white:r=44100:d=1.2,bandpass=f=1800:width_type=h:w=1400,afade=t=in:d=0.9,afade=t=out:st=0.9:d=0.3,volume=0.10", t)
f.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0,atrim=0:{DUR},alimiter=limit=0.9[o]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", voz, "-filter_complex", ";".join(f), "-map", "[o]", "-ar", "44100", saida], check=True)
r = subprocess.run(["ffmpeg", "-nostats", "-i", saida, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
i = r.rfind("I:"); print("audio ok", saida, "cues", [(c[0], round(c[1], 1)) for c in cues], r[i:i + 14].strip() if i >= 0 else "")
