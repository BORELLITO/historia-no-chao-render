"""HNC EP02 - stem de UMA cena: narracao (voz/ep02/C<N>.flac, Chatterbox aprovada) + vento + drone SINTETIZADOS, SEM trilha (a trilha continua entra na montagem final).
Uso: python voz/audio_ep02.py N saida.wav DUR   (DUR = duracao real do video mudo da cena)"""
import subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
n, saida, DUR = sys.argv[1], sys.argv[2], float(sys.argv[3]); voz = str(R / f"voz/ep02/C{n}.flac")
f = [f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,loudnorm=I=-18:TP=-2,apad=whole_dur={DUR},atrim=0:{DUR}[v]",
     f"anoisesrc=color=brown:r=44100:a=0.5:d={DUR},highpass=f=70,lowpass=f=700,tremolo=f=0.17:d=0.35,aformat=channel_layouts=stereo,volume='0.20*clip(t/2.5,0,1)':eval=frame[wind]",
     f"sine=f=55:r=44100:d={DUR},aformat=channel_layouts=stereo,volume=0.05[d1]", f"sine=f=82.4:r=44100:d={DUR},aformat=channel_layouts=stereo,volume=0.03[d2]",
     "[d1][d2]amix=inputs=2:normalize=0[drone]", "[v][wind][drone]amix=inputs=3:normalize=0,alimiter=limit=0.9[o]"]
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", voz, "-filter_complex", ";".join(f), "-map", "[o]", "-ar", "44100", saida], check=True)
r = subprocess.run(["ffmpeg", "-nostats", "-i", saida, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
i = r.rfind("I:"); print("audio ok", saida, r[i:i + 14].strip() if i >= 0 else "")
