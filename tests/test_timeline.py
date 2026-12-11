import pytest

from ponte_davinci import PonteErro, timeline


class Pool:
    def __init__(self):
        self.importados, self.criada = None, None

    def ImportMedia(self, caminhos):
        self.importados = caminhos
        return [f"clip:{c}" for c in caminhos]

    def CreateTimelineFromClips(self, nome, clips):
        self.criada = (nome, clips)
        return "TL"


class Projeto:
    def __init__(self, pool):
        self.pool = pool

    def GetMediaPool(self):
        return self.pool


class Resolve:
    def __init__(self, projeto):
        self.p = projeto

    def GetProjectManager(self):
        return self

    def GetCurrentProject(self):
        return self.p


def test_timeline_em_ordem(tmp_path):
    for n in ["b.mov", "a.MP4", "c.wav", "notas.txt", ".DS_Store", "._a.MP4"]:
        (tmp_path / n).write_bytes(b"")
    pool = Pool()
    assert timeline.timeline_da_pasta(Resolve(Projeto(pool)), tmp_path, "Teste", rede=lambda p: False) == "TL"
    assert [p.rsplit("/", 1)[1] for p in pool.importados] == ["a.MP4", "b.mov", "c.wav"]
    assert pool.criada[0] == "Teste"


def test_pasta_sem_midia(tmp_path):
    with pytest.raises(PonteErro, match="Nenhum vídeo"):
        timeline.timeline_da_pasta(Resolve(Projeto(Pool())), tmp_path, "T", rede=lambda p: False)


def test_sem_projeto_aberto(tmp_path):
    (tmp_path / "a.mov").write_bytes(b"")
    with pytest.raises(PonteErro, match="projeto"):
        timeline.timeline_da_pasta(Resolve(None), tmp_path, "T", rede=lambda p: False)


def test_aviso_rede(tmp_path, capsys):
    (tmp_path / "a.mov").write_bytes(b"")
    timeline.timeline_da_pasta(Resolve(Projeto(Pool())), tmp_path, "T", rede=lambda p: True)
    assert "rede" in capsys.readouterr().err.lower()


class ProjetoQuadro:
    def __init__(self, destino_cria):
        self.cria = destino_cria

    def ExportCurrentFrameAsStill(self, caminho):
        if self.cria:
            open(caminho, "wb").write(b"x")
        return self.cria


def test_exportar_quadro(tmp_path):
    destino = tmp_path / "q.png"
    assert timeline.exportar_quadro(Resolve(ProjetoQuadro(True)), None, destino) == destino
    with pytest.raises(PonteErro):
        timeline.exportar_quadro(Resolve(ProjetoQuadro(False)), None, tmp_path / "z.png")
