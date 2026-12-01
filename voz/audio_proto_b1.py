"""HNC EP01 - audio do PROTOTIPO do bloco 1: voz original T1 + vento + drone + Bach (CC0) a partir de 'fornalha' (11,26 s), com ducking.
Vento e drone sao SINTETIZADOS aqui (ffmpeg), sem licenca de terceiros. Uso: python voz/audio_proto_b1.py saida.wav hnc/quarentena DUR"""
import subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
saida, qdir, DUR = sys.argv[1], Path(sys.argv[2]), float(sys.argv[3]); MUS = sys.argv[4] if len(sys.argv) > 4 else str(Path(sys.argv[2]) / "MUS-P8.ogg")
voz = str(R / "voz/orig/T1.mp3"); bach = Path(MUS)
dip = "clip((t-19.4)/0.9,0,1)*clip((24.6-t)/0.9,0,1)"  # silencio desenhado: "sentiu ... viu"
f = [
 f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,loudnorm=I=-18:TP=-2,apad=whole_dur={DUR},atrim=0:{DUR},asplit[v1][v2]",
 f"anoisesrc=color=brown:r=44100:a=0.5:d={DUR},highpass=f=70,lowpass=f=700,tremolo=f=0.17:d=0.35,aformat=channel_layouts=stereo,"
 f"volume='(0.22-0.17*{dip})*clip(t/2.5,0,1)':eval=frame[wind]",
 f"sine=f=55:r=44100:d={DUR},aformat=channel_layouts=stereo,volume=0.05[d1]",
 f"sine=f=82.4:r=44100:d={DUR},aformat=channel_layouts=stereo,volume=0.03[d2]",
 f"[d1][d2]amix=inputs=2:normalize=0,volume='clip((t-11.26)/4,0,1)*(1-0.7*{dip})':eval=frame[drone]",
]
ins = ["-i", voz]
if bach.exists():
    ins += ["-ss", "0", "-i", str(bach)]
    f.append(f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,aloop=loop=-1:size=2e9,atrim=0:{DUR},asetpts=PTS-STARTPTS,loudnorm=I=-24:TP=-3:LRA=7,"
             f"volume='0.55+0.45*clip((t-9)/4,0,1)':eval=frame,afade=t=in:d=2,afade=t=out:st={DUR - 4}:d=4[mus]")
    f.append("[mus][v1]sidechaincompress=threshold=0.03:ratio=3:attack=80:release=1200[md]")
    f.append("[v2][md][wind][drone]amix=inputs=4:normalize=0,alimiter=limit=0.9[o]")
else:
    print("SEM BACH: sem trilha (arquivo ausente)")
    f.append("[v1]anullsink;[v2][wind][drone]amix=inputs=3:normalize=0,alimiter=limit=0.9[o]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + ins + ["-filter_complex", ";".join(f), "-map", "[o]", "-ar", "44100", saida], check=True)
r = subprocess.run(["ffmpeg", "-nostats", "-i", saida, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
i = r.rfind("I:"); print("audio ok", saida, r[i:i + 14].strip() if i >= 0 else "")
