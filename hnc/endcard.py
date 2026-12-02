"""HNC - CARTAO FINAL (CTA com identidade) do video longo HISTORIA NO CHAO.
Fundo pergaminho (fecha a serie sepia), logo VERBO NO CHAO, CTA, referencia, e ZONAS LIVRES para os elementos de tela final do YouTube
(2 videos a direita + circulo de inscricao a esquerda), que sao colocados no Studio. Nada e publicado aqui.
Uso: python -I hnc/endcard.py saida.mp4 [preview|final] [musica.mp3] [ss_musica] [ref] [kicker]"""
import subprocess, sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg
HD = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1]; PREV = len(sys.argv) > 2 and sys.argv[2] == "preview"
MUS = sys.argv[3] if len(sys.argv) > 3 else ""; SS = sys.argv[4] if len(sys.argv) > 4 else "0"; REF = sys.argv[5] if len(sys.argv) > 5 else "Texto base: Gênesis 18 e 19"; KICK = sys.argv[6] if len(sys.argv) > 6 else "HISTÓRIA NO CHÃO · Sodoma e Gomorra"
W, H, FPS = (960, 540, 24) if PREV else (1920, 1080, 30); S = H / 1080; DUR = 14.0
FF = imageio_ffmpeg.get_ffmpeg_exe()
FB = os.path.join(HD, "fonts", "AtkinsonHyperlegibleNext-Bold.ttf")
def ft(px): return ImageFont.truetype(FB, max(8, int(px * S)))
NAVY = (43, 34, 96); GOLD = (140, 92, 8); CREAM = np.array([238, 228, 206], np.float32); INK = (52, 44, 38)
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vig = 1 - 0.20 * np.clip(np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) - 0.35, 0, 1)
bg = (CREAM[None, None, :] * vig[..., None]).astype(np.float32)
logo = Image.open(os.path.join(HD, "gfx", "vnc_logo.png")).convert("RGBA")
LS = int(560 * S); logo = logo.resize((LS, LS), Image.LANCZOS)
def text_layer(lines):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for txt, px, col, x, y in lines:
        d.text((int(x * S), int(y * S)), txt, font=ft(px), fill=col + (255,))
    return im
L_HEAD = text_layer([(KICK.upper() if False else KICK, 34, GOLD, 1000, 96), ("Gostou desta história?", 78, NAVY, 1000, 150)])
L_CTA = text_layer([("Inscreva-se no canal", 64, NAVY, 1000, 270), ("e ative o sininho para o", 44, INK, 1000, 360), ("próximo episódio.", 44, INK, 1000, 420)])
L_REF = text_layer([(REF, 36, GOLD, 1000, 520)])
bar = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(bar).rectangle([int(1000 * S), int(246 * S), int(1330 * S), int(252 * S)], fill=GOLD + (255,))
def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def comp(base, layer, a, dx=0, dy=0):
    if a <= 0: return base
    arr = np.asarray(layer).astype(np.float32) / 255
    if dx or dy: arr = np.roll(arr, (int(dy * S), int(dx * S)), axis=(0, 1))
    al = arr[..., 3:4] * a; return base * (1 - al) + arr[..., :3] * 255 * al
p = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "_v_" + os.path.basename(out)], stdin=subprocess.PIPE)
N = int(DUR * FPS)
for g in range(N):
    t = g / FPS; f = bg.copy() * 1.0
    f = comp(f, bar, ease((t - 1.9) / 0.6))
    # logo: entra com leve crescimento
    la = ease((t - 0.5) / 1.1); sc = 0.94 + 0.06 * ease((t - 0.5) / 1.6)
    lg = logo.resize((max(2, int(LS * sc)), max(2, int(LS * sc))), Image.LANCZOS); la_arr = np.asarray(lg).astype(np.float32) / 255
    x0 = int(150 * S + (LS - lg.width) / 2); y0 = int(120 * S + (LS - lg.height) / 2)
    reg = f[y0:y0 + lg.height, x0:x0 + lg.width]; al = la_arr[..., 3:4] * la; f[y0:y0 + lg.height, x0:x0 + lg.width] = reg * (1 - al) + la_arr[..., :3] * 255 * al
    f = comp(f, L_HEAD, ease((t - 1.5) / 0.7), 0, 10 * (1 - ease((t - 1.5) / 0.7)))
    f = comp(f, L_CTA, ease((t - 2.6) / 0.8), 0, 10 * (1 - ease((t - 2.6) / 0.8)))
    f = comp(f, L_REF, ease((t - 4.4) / 0.8))
    fade = min(ease(t / 0.8), ease((DUR - t) / 1.2))
    g8 = (np.clip(f * fade, 0, 255)).astype(np.uint8); p.stdin.write(g8.tobytes())
p.stdin.close(); p.wait()
if MUS and os.path.exists(MUS):
    af = f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,loudnorm=I=-21:TP=-2:LRA=7,atrim=0:{DUR},asetpts=PTS-STARTPTS,afade=t=in:d=0.6,afade=t=out:st={DUR - 3.5}:d=3.5[o]"
    subprocess.run([FF, "-y", "-loglevel", "error", "-ss", SS, "-i", MUS, "-i", "_v_" + os.path.basename(out), "-filter_complex", af, "-map", "1:v", "-map", "[o]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
else:
    os.replace("_v_" + os.path.basename(out), out)
if os.path.exists("_v_" + os.path.basename(out)): os.remove("_v_" + os.path.basename(out))
print("endcard ok", out, W, H, FPS, DUR)
