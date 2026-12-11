import pytest

from ponte_davinci import PonteErro, luts


class Fu:
    def __init__(self, pronto_na=3, tamanho=None):
        self.pronto_na, self.consultas, self.codigos, self.tamanho = pronto_na, 0, [], tamanho

    def Execute(self, codigo):
        self.codigos.append(codigo)

    def GetData(self, chave):
        self.consultas += 1
        return str(self.tamanho) if self.consultas >= self.pronto_na else "0"


class Projeto:
    atualizado = False

    def RefreshLUTList(self):
        Projeto.atualizado = True
        return True


class Resolve:
    def __init__(self, fu):
        self.fu = fu

    def Fusion(self):
        return self.fu

    def GetProjectManager(self):
        return self

    def GetCurrentProject(self):
        return Projeto()


def test_instalar_lut_espera(tmp_path):
    arq = tmp_path / "x.cube"
    arq.write_text("LUT_3D_SIZE 2\n")
    fu = Fu(pronto_na=3, tamanho=arq.stat().st_size)
    assert luts.instalar_lut(Resolve(fu), arq, espera_max_s=5, intervalo_s=0.01) == "CrIAndo/x.cube"
    assert fu.consultas >= 3 and Projeto.atualizado


def test_instalar_lut_timeout(tmp_path):
    arq = tmp_path / "x.cube"
    arq.write_text("LUT_3D_SIZE 2\n")
    fu = Fu(pronto_na=10 ** 9)
    with pytest.raises(PonteErro, match="A LUT não terminou de copiar"):
        luts.instalar_lut(Resolve(fu), arq, espera_max_s=1, intervalo_s=0.05)


def test_caminho_com_aspas_e_acento(tmp_path):
    pasta = tmp_path / 'Meu "SSD" ção'
    pasta.mkdir()
    arq = pasta / "Look 01.cube"
    arq.write_text("LUT_3D_SIZE 2\n")
    fu = Fu(pronto_na=1, tamanho=arq.stat().st_size)
    luts.instalar_lut(Resolve(fu), arq, espera_max_s=1, intervalo_s=0.01)
    assert str(arq) in fu.codigos[0]


def test_lut_inexistente(tmp_path):
    with pytest.raises(PonteErro, match="não existe"):
        luts.instalar_lut(Resolve(Fu()), tmp_path / "nada.cube")


class Grafo:
    def __init__(self, ok, lido):
        self.ok, self.lido = ok, lido

    def SetLUT(self, no, rel):
        return self.ok

    def GetLUT(self, no):
        return self.lido


class Item:
    def __init__(self, grafo):
        self.grafo = grafo

    def GetNodeGraph(self):
        return self.grafo


def test_aplicar_lut_confere():
    assert luts.aplicar_lut(Item(Grafo(True, "")), "CrIAndo/x.cube") is False
    assert luts.aplicar_lut(Item(Grafo(True, "CrIAndo/x.cube")), "CrIAndo/x.cube") is True
