import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "voz"))
import qa_longo

def _w(d, nome, srcs):
    p = os.path.join(d, nome)
    json.dump({"shots": [{"src": s} for s in srcs]}, open(p, "w"))
    return p

def test_repetida_entre_arquivos():
    with tempfile.TemporaryDirectory() as d:
        e, _, _ = qa_longo.analisar([_w(d, "a.json", ["X", "Y"]), _w(d, "b.json", ["Y", "Z"])])
        assert len(e) == 1 and "Y" in e[0]

def test_grupo_conta_como_mesma_imagem():
    with tempfile.TemporaryDirectory() as d:
        e, _, _ = qa_longo.analisar([_w(d, "a.json", ["P1", "P2"])], grupos={"P1": "G", "P2": "G"})
        assert len(e) == 1

def test_unicas_ok_e_mapa_exige_versiculo():
    with tempfile.TemporaryDirectory() as d:
        f = _w(d, "a.json", ["A", "B"])
        assert qa_longo.analisar([f])[0] == []
        e, _, _ = qa_longo.analisar([f], mapa={"A": {"ref": "1Sm 17:4"}})
        assert len(e) == 1 and "B" in e[0]
