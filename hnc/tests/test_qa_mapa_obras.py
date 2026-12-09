import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "voz"))
from qa_mapa_obras import analisar

def o(i, g, **k):
    d = {"id": i, "grupo": g, "tipo": "gravura", "licenca": "CC0", "cena": 3, "versiculo": "1Sm 17:4", "status": "UTILIZAVEL", "obs": ""}
    d.update(k); return d

def test_ok():
    e, a, c = analisar([o("A", "ga"), o("B", "gb", cena=4)], {3: 20, 4: 20})
    assert not e and c == {3: 1, 4: 1}

def test_mesma_chapa_bloqueia():
    e, _, _ = analisar([o("A", "g"), o("B", "g")])
    assert any("IMAGEM REPETIDA" in x for x in e)

def test_licenca_incerta_e_cc_by_sem_credito():
    e, _, _ = analisar([o("A", "ga", licenca="PD?"), o("B", "gb", licenca="CC BY 4.0")])
    assert len(e) == 2

def test_sem_versiculo_bloqueia_e_nudez_avisa():
    e, a, _ = analisar([o("A", "ga", versiculo=""), o("N", "gn", status="FLAG_NUDEZ")])
    assert any("versiculo" in x for x in e) and any("NUDEZ" in x for x in a)

def test_cena_sem_obra_avisa_e_id_duplicado():
    e, a, _ = analisar([o("A", "ga"), o("A", "gb")], {3: 10, 9: 40})
    assert any("DUPLICADO" in x for x in e) and any("CENA 9 SEM OBRA" in x for x in a)
