"""Capa 1280x720 do EP02 (HISTORIA NO CHAO - Davi e Golias). Uso: python voz/capa_ep02.py IMG out.jpg [cx cy wf] [titulo] [subtitulo]
Recorte 16:9 em torno do foco (fracoes da imagem), vinheta escura embaixo, titulo Atkinson Bold. Sem rosto cortado: conferir no olho."""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
Image.MAX_IMAGE_PIXELS = None
HD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hnc"); FB = os.path.join(HD, "fonts", "AtkinsonHyperlegibleNext-Bold.ttf")
src, out = sys.argv[1], sys.argv[2]
cx, cy, wf = (float(v) for v in sys.argv[3:6]) if len(sys.argv) > 5 else (0.5, 0.5, 1.0)
tit = sys.argv[6] if len(sys.argv) > 6 else "DAVI E GOLIAS"; sub = sys.argv[7] if len(sys.argv) > 7 else "HISTÓRIA NO CHÃO · 1 Samuel 17"
im = Image.open(src).convert("RGB"); W, H = im.size
ww = min(W, wf * W); hh = ww * 9 / 16
if hh > H: hh = H; ww = hh * 16 / 9
x = max(0, min(W - ww, cx * W - ww / 2)); y = max(0, min(H - hh, cy * H - hh / 2))
im = im.crop((int(x), int(y), int(x + ww), int(y + hh))).resize((1280, 720), Image.LANCZOS)
im = ImageEnhance.Color(im).enhance(0.8); im = ImageEnhance.Contrast(im).enhance(1.08)
ov = Image.new("RGBA", (1280, 720), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
for yy in range(300, 720):
    a = int(215 * ((yy - 300) / 420) ** 1.5); d.line([(0, yy), (1280, yy)], fill=(10, 8, 6, a))
im = Image.alpha_composite(im.convert("RGBA"), ov); d = ImageDraw.Draw(im)
f1 = ImageFont.truetype(FB, 124); f2 = ImageFont.truetype(FB, 38)
while d.textlength(tit, font=f1) > 1160: f1 = ImageFont.truetype(FB, f1.size - 4)
d.text((640, 585), tit, font=f1, fill=(244, 232, 205), anchor="mm", stroke_width=3, stroke_fill=(15, 10, 6))
d.text((640, 672), sub, font=f2, fill=(212, 178, 112), anchor="mm", stroke_width=2, stroke_fill=(15, 10, 6))
im.convert("RGB").save(out, quality=92); print("capa", out)
