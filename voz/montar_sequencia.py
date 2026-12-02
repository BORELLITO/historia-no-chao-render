"""HNC - monta a SEQUENCIA COMPLETA da previa (blocos em ordem + cartao final com CTA). Nao publica nada.
Uso: python voz/montar_sequencia.py DIR_BLOCOS SAIDA.mp4 [musica.mp3 ss]   (DIR_BLOCOS com proto-b1.mp4 ... proto-b9.mp4)
Ordem: b1 b2 b3 b4a b4b b5 b6 b7 b8 b9 + cartao final (hnc/endcard.py, 14 s, audio: drone+vento sinteticos [+ trilha opcional], fade-out 3,5 s)."""
import subprocess, sys, os, tempfile
from pathlib import Path
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe(); R = Path(__file__).resolve().parent.parent
d = Path(sys.argv[1]); out = Path(sys.argv[2]).resolve(); mus = sys.argv[3] if len(sys.argv) > 3 else ""; ss = sys.argv[4] if len(sys.argv) > 4 else "0"
ORDER = ["proto-b1", "proto-b2", "proto-b3", "proto-b4a", "proto-b4b", "proto-b5", "proto-b6", "proto-b7", "proto-b8", "proto-b9"]
miss = [b for b in ORDER if not (d / f"{b}.mp4").exists()]
assert not miss, f"blocos ausentes: {miss}"
tmp = Path(tempfile.mkdtemp()); ec = tmp / "ec.mp4"; ecav = tmp / "ec_av.mp4"
subprocess.run([sys.executable, "-I", str(R / "hnc/endcard.py"), str(ec), "preview"], check=True, cwd=R)
DUR = 14.0
f = [f"anoisesrc=color=brown:r=44100:a=0.5:d={DUR},highpass=f=70,lowpass=f=700,tremolo=f=0.17:d=0.35,aformat=channel_layouts=stereo,volume=0.12[w]",
     f"sine=f=55:r=44100:d={DUR},aformat=channel_layouts=stereo,volume=0.05[d1]", f"sine=f=82.4:r=44100:d={DUR},aformat=channel_layouts=stereo,volume=0.03[d2]"]
ins = ["-i", str(ec)]
if mus and os.path.exists(mus):
    ins += ["-stream_loop", "-1", "-ss", ss, "-i", mus]
    f.append(f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:{DUR},asetpts=PTS-STARTPTS,loudnorm=I=-22:TP=-3:LRA=7[m]")
    f.append("[w][d1][d2][m]amix=inputs=4:normalize=0[a]")
else:
    f.append("[w][d1][d2]amix=inputs=3:normalize=0[a]")
f.append(f"[a]afade=t=in:d=0.8,afade=t=out:st={DUR - 3.5}:d=3.5,alimiter=limit=0.9[o]")
subprocess.run([FF, "-y", "-loglevel", "error"] + ins + ["-filter_complex", ";".join(f), "-map", "0:v", "-map", "[o]", "-r", "60", "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-t", str(DUR), str(ecav)], check=True)
lst = tmp / "l.txt"; lst.write_text("".join(f"file '{(d / (b + '.mp4')).resolve()}'\n" for b in ORDER) + f"file '{ecav}'\n")
subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
print("sequencia ok", out, round(out.stat().st_size / 1e6, 1), "MB")
