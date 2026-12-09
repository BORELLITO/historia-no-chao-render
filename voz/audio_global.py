"""Audio GLOBAL do video longo (V2.0 secs 70/71/81): UMA mixagem continua para o video inteiro, depois fatiada por bloco.
A musica NAO reinicia na fronteira de bloco: cada bloco usa a fatia [t0, t1] do mesmo mix.
Uso: python voz/audio_global.py voz.wav musica_dir saida_global.wav [--blocos b1=0-53.9,b2=53.9-96.2 ...] [--lufs -16]
Musica: lista de .ogg/.wav em musica_dir (ordem alfabetica), encadeadas com acrossfade e em loop se curtas."""
import subprocess, sys, argparse
from pathlib import Path


def dur(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def lufs(f):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(f), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    import re
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return float(m[-1]) if m else None


def parse_blocos(txt):
    """'b1=0-53.9,b2=53.9-96.2' -> [(nome, t0, t1)], valida contiguidade e ordem."""
    out = []
    for p in txt.split(","):
        n, r = p.split("="); a, b = r.split("-"); out.append((n, float(a), float(b)))
    for (n, a, b) in out:
        assert b > a, f"bloco {n} invalido"
    for x, y in zip(out, out[1:]):
        assert abs(x[2] - y[1]) < 0.05, f"lacuna/sobreposicao entre {x[0]} e {y[0]}"
    return out


def mixar_global(voz, musica_dir, saida, alvo_lufs=-16.0):
    d = dur(voz)
    fs = sorted(p for p in Path(musica_dir).iterdir() if p.suffix.lower() in (".ogg", ".wav", ".mp3"))
    ins = ["-i", str(voz)]
    ch = f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,loudnorm=I=-18:TP=-2,apad=whole_dur={d},atrim=0:{d},asplit[v1][v2]"
    if fs:
        for f in fs: ins += ["-i", str(f)]
        n = len(fs)
        ch += ";" + ";".join(f"[{k + 1}:a]aformat=sample_rates=44100:channel_layouts=stereo[m{k}]" for k in range(n))
        cur = "[m0]"
        for k in range(1, n): ch += f";{cur}[m{k}]acrossfade=d=4[x{k}]"; cur = f"[x{k}]"
        ch += f";{cur}aloop=loop=-1:size=2e9,atrim=0:{d},asetpts=PTS-STARTPTS,afade=t=in:d=3,afade=t=out:st={d - 6}:d=6,loudnorm=I=-30:TP=-4:LRA=7[mus]"
        ch += f";[mus][v1]sidechaincompress=threshold=0.02:ratio=5:attack=60:release=900[md];[v2][md]amix=inputs=2:normalize=0,apad=whole_dur={d},atrim=0:{d}[mx]"
    else:
        ch += ";[v1]anullsink;[v2]anull[mx]"
    ch += f";[mx]loudnorm=I={alvo_lufs}:TP=-1.5:LRA=9,alimiter=limit=0.9[o]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + ins + ["-filter_complex", ch, "-map", "[o]", "-ar", "44100", str(saida)], check=True)
    return d


def fatiar(global_wav, blocos, pasta):
    pasta = Path(pasta); pasta.mkdir(parents=True, exist_ok=True); outs = []
    for n, a, b in blocos:
        o = pasta / f"audio_{n}.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a}", "-t", f"{b - a}", "-i", str(global_wav), "-c:a", "pcm_s16le", str(o)], check=True)
        outs.append(o)
    return outs


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("voz"); ap.add_argument("musica_dir"); ap.add_argument("saida")
    ap.add_argument("--blocos"); ap.add_argument("--lufs", type=float, default=-16.0)
    a = ap.parse_args()
    d = mixar_global(a.voz, a.musica_dir, a.saida, a.lufs)
    print(f"audio global ok {a.saida} dur={d:.1f}s LUFS={lufs(a.saida)}")
    if a.blocos:
        bl = parse_blocos(a.blocos); fatiar(a.saida, bl, Path(a.saida).parent / "blocos_audio"); print("blocos:", [b[0] for b in bl])
