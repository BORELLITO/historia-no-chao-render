#!/usr/bin/env python3
"""ORACAO DA NOITE (piloto isolado): alinha a voz (Whisper, palavra a palavra), monta a PREVIA vertical.
Sem gasto, nada aprovado, nada publicado. Uso: python oracao/montar_previa.py cfg.json OUT"""
import json, os, re, subprocess, sys, time, unicodedata, difflib, urllib.request
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FF = imageio_ffmpeg.get_ffmpeg_exe()
UA = {"User-Agent": "VNC-oracao-piloto/1.0 (https://github.com/BORELLITO/historia-no-chao-render)"}
cfg = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
W, H = cfg["W"], cfg["H"]; VOZ = cfg["voz"]; FPS = 30
LINES = ["Pai,", "eu cheguei do jeito que deu.", "Com o corpo cansado, a cabeça cheia e o coração machucado.",
 "Obrigado por este dia vencido.", "Tu viste tudo:", "o que eu calei,", "o choro que eu segurei,", "o sorriso que eu forcei.",
 "Tu conheces aquele nome que eu carrego no peito.", "Eu não preciso explicar. Eu deixo nas tuas mãos.", "Cuida da minha casa.",
 "Abraça quem eu amo, o que está perto e o que está longe.", "Acalma o meu medo do amanhã.",
 "Em paz me deito e logo adormeço, porque só tu, Senhor, me fazes repousar seguro.", "Fica comigo esta noite.", "Em nome de Jesus, amém."]
LINES = cfg.get("lines", LINES)
EMPH = set(cfg["emph"]) if "emph" in cfg else {"vencido", "tudo", "calei", "choro", "sorriso", "nome", "maos", "casa", "amanha", "repousar", "comigo", "amem", "dia"}
def norm(s): return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())
def run(a, **k):
    k.setdefault("timeout", 300)
    try: r = subprocess.run(a, capture_output=True, text=True, stdin=subprocess.DEVNULL, **k)
    except subprocess.TimeoutExpired as e:
        print("TIMEOUT", " ".join(a)[:120], "STDERR:", (e.stderr or b"")[-900:] if isinstance(e.stderr, (bytes, str)) else "", flush=True); raise SystemExit(1)
    if r.returncode: print("ERRO", " ".join(a)[:200], r.stderr[-800:]); raise SystemExit(1)
    return r
def get(u, binary=True, t=120):
    d = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read()
    return d if binary else d.decode("utf-8", "replace")
def dur_of(f):
    e = subprocess.run([FF, "-i", f], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e); return int(m[1])*3600+int(m[2])*60+float(m[3])

# ---------- tokens conhecidos
toks = []  # (texto exibido, norm, linha)
for li, L in enumerate(LINES):
    for w in L.split(): toks.append([w, norm(w), li])
# ---------- alinhamento
voz_d = dur_of(VOZ)
run([FF, "-y", "-i", VOZ, "-ac", "1", "-ar", "16000", f"{OUT}/v16.wav"])
import numpy as np, wave
with wave.open(f"{OUT}/v16.wav") as wf: a = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype("float32")/32768
asr_words = []
st = [None]*len(toks); en = [None]*len(toks)
FA_OK = False
try:  # alinhamento forcado (CTC, MMS_FA): tempos por palavra com precisao de ~20 ms
    import torch, torchaudio
    bundle = torchaudio.pipelines.MMS_FA
    fam = bundle.get_model(with_star=False); DICT = bundle.get_dict(star=None)
    wav = torch.from_numpy(a).unsqueeze(0)
    with torch.inference_mode(): emission, _ = fam(wav)
    words_n = [re.sub(r"[^a-z]", "", t[1]) for t in toks]
    tgt = [DICT[c] for w in words_n for c in w]
    ali, sc = torchaudio.functional.forced_align(emission, torch.tensor([tgt], dtype=torch.int32), blank=0)
    spans = torchaudio.functional.merge_tokens(ali[0], sc[0].exp())
    ratio = wav.size(1)/emission.size(1)/16000; k = 0
    for i, w in enumerate(words_n):
        sp = spans[k:k+len(w)]; k += len(w)
        st[i] = sp[0].start*ratio; en[i] = sp[-1].end*ratio
    FA_OK = True; print("FA ok: primeira palavra", round(st[0], 2), "ultima", round(en[-1], 2))
except Exception as ex:
    print("FA falhou, usando Whisper:", repr(ex)[:300])
if not FA_OK:
    try:
        from transformers import pipeline
        asr = pipeline("automatic-speech-recognition", model="openai/whisper-small", chunk_length_s=30)
        r = asr({"raw": a, "sampling_rate": 16000}, return_timestamps="word", generate_kwargs={"language": "portuguese", "task": "transcribe"})
        for c in r["chunks"]:
            t0, t1 = c["timestamp"]; asr_words.append((norm(c["text"]), t0, t1 if t1 is not None else t0+0.3))
    except Exception as ex:
        print("ASR falhou, usando distribuicao proporcional:", repr(ex)[:200])
    if asr_words:
        sm = difflib.SequenceMatcher(None, [t[1] for t in toks], [w[0] for w in asr_words], autojunk=False)
        for blk in sm.get_matching_blocks():
            for k in range(blk.size):
                st[blk.a+k] = asr_words[blk.b+k][1]; en[blk.a+k] = asr_words[blk.b+k][2]
matched = sum(x is not None for x in st)
if (not FA_OK) and st[0] is not None and st[0] < 1.0: st[0] = 1.0; en[0] = max(en[0], 1.4)
# interpola o que faltou (peso = n. de letras)
SP0, SP1 = 1.0, voz_d-0.9
i = 0
while i < len(toks):
    if st[i] is not None: i += 1; continue
    j = i
    while j < len(toks) and st[j] is None: j += 1
    t0 = en[i-1] if i > 0 else SP0; t1 = st[j] if j < len(toks) else SP1
    wsum = sum(len(toks[k][1])+1 for k in range(i, j)); acc = t0
    for k in range(i, j):
        d = (t1-t0)*(len(toks[k][1])+1)/wsum; st[k] = acc; en[k] = acc+d*0.92; acc += d
    i = j
for k in range(1, len(toks)):  # monotonia
    if st[k] < st[k-1]: st[k] = st[k-1]
    if en[k] < st[k]: en[k] = st[k]+0.15
print(f"alinhamento: {matched}/{len(toks)} palavras casadas")
json.dump({"casadas": matched, "total": len(toks), "palavras": [{"w": t[0], "t0": round(s, 2), "t1": round(e, 2), "linha": t[2]} for t, s, e in zip(toks, st, en)]},
          open(f"{OUT}/alinhamento.json", "w"), ensure_ascii=False, indent=1)
T = round(voz_d + cfg.get("cauda", 1.5), 2)
line_t0 = {}
for k, t in enumerate(toks): line_t0.setdefault(t[2], st[k])

# ---------- chunks de legenda
chunks = []
cur = []
def flush():
    global cur
    if cur: chunks.append(cur); cur = []
for k, t in enumerate(toks):
    if cur and (t[2] != cur[-1][3] or len(cur) >= 3): flush()
    cur.append((k, t[0], t[1], t[2]))
    if t[0][-1] in ",:.": flush()
flush()
# ---------- fonte
FONT = f"{OUT}/Serif.ttf"
for u in ("https://github.com/google/fonts/raw/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf",):
    try: open(FONT, "wb").write(get(u)); break
    except Exception as ex: print("fonte falhou", ex)
def font(sz):
    try:
        f = ImageFont.truetype(FONT, sz)
        try: f.set_variation_by_name("SemiBold")
        except Exception: pass
        return f
    except Exception: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", sz)
def card(text, size, fn, small=None):
    w = int(W*0.94); meas = ImageDraw.Draw(Image.new('RGBA',(10,10)))
    def lines_for(sz):
        f = font(sz)
        if meas.textlength(text, font=f) <= w-24: return [text], f
        ws = text.split()
        best = None
        for i in range(1, len(ws)):
            l1, l2 = " ".join(ws[:i]), " ".join(ws[i:])
            m = max(meas.textlength(l1, font=f), meas.textlength(l2, font=f))
            if best is None or m < best[0]: best = (m, [l1, l2])
        if best and best[0] <= w-24: return best[1], f
        return None, f
    while True:
        ls, f = lines_for(size)
        if ls or size <= 24: break
        size -= 2
    if not ls: ls = [text]
    lh = int(size*1.22); sw = max(2, int(size*0.035))
    im = Image.new("RGBA", (w, int(lh*len(ls) + size*0.5 + (size*1.6 if small else 0))), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    for j, l in enumerate(ls):
        x = (w-d.textlength(l, font=f))/2; y = 4 + j*lh
        sd.text((x+2, y+5), l, font=f, fill=(0, 0, 0, 220), stroke_width=sw, stroke_fill=(0, 0, 0, 220))
    sh = sh.filter(ImageFilter.GaussianBlur(size*0.06)); im.alpha_composite(sh)
    for j, l in enumerate(ls):
        x = (w-d.textlength(l, font=f))/2; y = 4 + j*lh
        d.text((x, y), l, font=f, fill=(252, 247, 238, 255), stroke_width=sw, stroke_fill=(0, 0, 0, 120))
    if small:
        g = font(int(size*0.5)); lines = [small]
        if meas.textlength(small, font=g) > w-24:
            ws = small.split(); h = len(ws)//2; lines = [" ".join(ws[:h]), " ".join(ws[h:])]
        for j, l in enumerate(lines):
            tw2 = d.textlength(l, font=g); d.text(((w-tw2)/2, 4+lh*len(ls)+int(size*0.25)+j*int(size*0.66)), l, font=g, fill=(252, 247, 238, 240), stroke_width=1, stroke_fill=(0,0,0,120))
        im = im.crop((0, 0, w, int(lh*len(ls)+size*0.3+size*0.66*len(lines))+16))
    im.save(fn); return im.size

base = int(W*0.135)
caps = []  # (png, t0, t1, ypos)
for ci, ch in enumerate(chunks):
    text = " ".join(x[1] for x in ch).rstrip(",:")
    t0 = max(0.0, st[ch[0][0]]-0.10); last = ch[-1][0]
    nxt = st[chunks[ci+1][0][0]] if ci+1 < len(chunks) else None
    t1 = min(nxt-0.04, en[last]+0.5) if nxt is not None and nxt-en[last] < 0.9 else en[last]+0.45
    emph = any(x[2] in EMPH for x in ch); sz = int(base*(1.32 if emph else 1.0))
    fn = f"{OUT}/cap{ci:02d}.png"; sizep = card(text, sz, fn); caps.append((fn, t0, max(t1, t0+0.5), sizep))
# fecho
fecho_t = en[-1]+0.55
card(cfg.get("cta1", "Você não está sozinho."), int(base*0.8), f"{OUT}/fecho.png", small=cfg.get("cta2", "Manda para alguém que precisa dormir em paz."))
caps.append((f"{OUT}/fecho.png", fecho_t, T, (int(W*0.94), int(base*0.9*3))))
caps[-2] = (caps[-2][0], caps[-2][1], min(caps[-2][2], fecho_t-0.05), caps[-2][3])
import numpy as np
_lg = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "vnc_logo.png")).convert("RGBA")
_a = np.array(_lg).astype(np.float32); _lum = _a[..., 0]*.299 + _a[..., 1]*.587 + _a[..., 2]*.114
_a[(_lum < 70) & (_a[..., 3] > 0), :3] = (236, 232, 250)
_lg = Image.fromarray(_a.astype(np.uint8)); _lg = _lg.crop(_lg.getbbox())
_lw = int(round(210*W/1080)); _lh = int(_lg.height*_lw/_lg.width); mk = _lg.resize((_lw, _lh), Image.LANCZOS)
_aa = np.array(mk).astype(np.float32); _aa[..., 3] *= 0.8; mk = Image.fromarray(_aa.astype(np.uint8))
mk.save(f"{OUT}/marca.png")

band = Image.new("RGBA", (W, int(H*0.30)), (0, 0, 0, 0)); bp = band.load()
for yy in range(band.height):
    a = int(95*max(0.0, 1-abs(yy-band.height/2)/(band.height/2))**0.8)
    for xx in range(W): bp[xx, yy] = (0, 0, 0, a)
band.save(f"{OUT}/banda.png")
# ---------- planos
SHOT_LINES = cfg["shot_lines"]; clips = cfg["clips"]; assert len(SHOT_LINES) == len(clips)
starts = [0.0] + [max(0.5, line_t0[l]-0.15) for l in SHOT_LINES[1:]]
ends = starts[1:] + [T]
os.makedirs(f"{OUT}/cl", exist_ok=True); parts = []
for i, c in enumerate(clips):
    f = f"{OUT}/cl/{i:02d}.src"; print("clipe", i, c["name"], flush=True)
    if not os.path.exists(f):
        open(f, "wb").write(get(c["url"], True, 300)); time.sleep(3)
    dur = ends[i]-starts[i]; p = f"{OUT}/cl/{i:02d}.mp4"
    vf = (f"setpts=PTS-STARTPTS,scale={int(W*1.18)}:{int(H*1.18)}:force_original_aspect_ratio=increase,"
          f"crop={W}:{H}:x='(iw-{W})*({c.get('cx', 0.5)}-0.12+0.24*t/{dur:.2f})':y='(ih-{H})*{c.get('cy', 0.5)}',"
          f"eq=brightness=-0.03:saturation=1.04,vignette=PI/5,fps={FPS},fade=t=in:st=0:d=0.35,fade=t=out:st={dur-0.35:.2f}:d=0.35,format=yuv420p")
    run([FF, "-y", "-stream_loop", "-1", "-ss", str(c.get("ss", 0)), "-i", f, "-t", f"{dur:.3f}", "-vf", vf, "-an", "-r", str(FPS), "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", p])
    print("  dur parte", i, round(dur_of(p),3), "esperado", round(dur,3), flush=True)
    parts.append(p)
open(f"{OUT}/cl/list.txt", "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
run([FF, "-y", "-f", "concat", "-safe", "0", "-i", f"{OUT}/cl/list.txt", "-r", str(FPS), "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", f"{OUT}/bg.mp4"])
print("bg dur", round(dur_of(f"{OUT}/bg.mp4"),3), "T", T, flush=True)
# ---------- musica
mus = None
try:
    pg = get(f"https://mixkit.co/free-stock-music/{cfg['musica']}/", False)
    if "mixkit license" in pg.lower():
        m = re.findall(r'https://assets\.mixkit\.co/[^"\' <>]+?\.mp3', pg)
        if m: mus = f"{OUT}/musica.mp3"; open(mus, "wb").write(get(m[0]))
except Exception as ex: print("musica falhou", ex)
# ---------- composicao
ins = ["-i", f"{OUT}/bg.mp4", "-i", VOZ] + (["-stream_loop", "-1", "-i", mus] if mus else [])
n0 = 3 if mus else 2
ins += ["-loop", "1", "-t", str(T), "-i", f"{OUT}/banda.png"]; n0 += 1
fc = [f"[{n0-1}:v]format=rgba[bd]", f"[0:v][bd]overlay=x=0:y={int(H*0.52-H*0.15)}:eof_action=pass:format=auto[bg0]"]; last = "[bg0]"
allc = caps + [(f"{OUT}/marca.png", 0.0, T, (_lw, _lh))]
for k, (png, t0, t1, sz) in enumerate(allc):
    ins += ["-loop", "1", "-t", f"{max(0.3, t1-t0):.2f}", "-i", png]
    idx = n0+k; isfecho = png.endswith("fecho.png"); ismarca = png.endswith("marca.png")
    y = f"{int(105*W/1080)}" if ismarca else (f"{int(H*0.60)}" if isfecho else f"{int(H*0.52)}-h/2")
    fc.append(f"[{idx}:v]format=rgba,fade=t=in:st=0:d=0.18:alpha=1,fade=t=out:st={max(0, t1-t0-0.18):.2f}:d=0.18:alpha=1,setpts=PTS+{t0:.2f}/TB[c{k}]")
    fc.append(f"{last}[c{k}]overlay=x=(W-w)/2:y={y}:eof_action=pass:format=auto[o{k}]"); last = f"[o{k}]"
fc.append(f"{last}format=yuv420p[vout]")
if mus:
    fc.append(f"[1:a]apad=whole_dur={T},asplit=2[va][vs]")
    fc.append(f"[2:a]atrim=0:{T},volume=0.30,afade=t=in:st=0:d=2.5,afade=t=out:st={T-3.5:.2f}:d=3.5[m]")
    fc.append("[m][vs]sidechaincompress=threshold=0.03:ratio=3:attack=80:release=1200[md]")
    fc.append("[va][md]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.84:level=0[aout]")
else:
    fc.append(f"[1:a]apad=whole_dur={T},loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
from PIL import Image as _I
for _png, _a, _b, _sz in allc: print("CAP", os.path.basename(_png), round(_a,2), round(_b,2), _I.open(_png).size, flush=True)
fcfile = f"{OUT}/fc.txt"; open(fcfile, "w").write(";\n".join(fc))
fin = f"{OUT}/PREVIA_oracao_{W}x{H}.mp4"
run([FF, "-y"] + ins + ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-t", str(T), "-c:v", "libx264", "-crf", "23", "-preset", "veryfast", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", fin], timeout=150)
run([FF, "-y", "-i", fin, "-vf", f"fps=12/{T},scale=270:-1,tile=6x2", "-frames:v", "1", f"{OUT}/folha.jpg"])
cred = ["CREDITOS / LICENCAS (a conferir pagina por pagina antes de publicar):"] + [f"- {c['name']}: {c['url']} | {c['lic']}" for c in clips] + [f"- Musica Mixkit: {cfg['musica']} (Mixkit License) {'OK' if mus else 'NAO BAIXADA'}", "- Fonte: Playfair Display (OFL)", "- Voz: ElevenLabs eleven_v4, Johnes Bittar (sintetica)"]
open(f"{OUT}/creditos.txt", "w").write("\n".join(cred)+"\n"); print("\n".join(cred)); print("PREVIA", fin, T, "s; musica:", bool(mus))
for f in os.listdir(OUT):
    if f.endswith((".png", ".wav")) or f == "bg.mp4": os.remove(f"{OUT}/{f}")
