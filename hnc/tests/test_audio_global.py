import subprocess, sys, pytest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "voz"))
import audio_global as ag


def _tom(p, f, d):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=f={f}:d={d}", str(p)], check=True)


def test_parse_ok():
    assert ag.parse_blocos("b1=0-5,b2=5-9")[1] == ("b2", 5.0, 9.0)


def test_parse_lacuna():
    with pytest.raises(AssertionError): ag.parse_blocos("b1=0-5,b2=6-9")


def test_mix_continuo_e_fatias(tmp_path):
    v = tmp_path / "v.wav"; _tom(v, 200, 12)
    m = tmp_path / "mus"; m.mkdir(); _tom(m / "a.wav", 440, 4)  # musica curta: tem de entrar em loop
    g = tmp_path / "g.wav"; d = ag.mixar_global(v, m, g)
    assert abs(ag.dur(g) - d) < 0.3
    outs = ag.fatiar(g, ag.parse_blocos("b1=0-6,b2=6-12"), tmp_path / "bl")
    assert abs(sum(ag.dur(o) for o in outs) - d) < 0.3
    assert -19 < ag.lufs(g) < -13
