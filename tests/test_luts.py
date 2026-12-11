import pytest
from pathlib import Path

from ponte_davinci import PonteErro, luts


import re


class Fu:
    def __init__(self, pronto_na=3, tamanho=None, erro="", velho=None):
        self.pronto_na, self.consultas, self.codigos, self.tamanho = pronto_na, 0, [], tamanho
        self.erro = erro
        self.dados = {}
        if velho is not None:
            self.dados["ponte_lut_tamanho"] = velho

    def Execute(self, codigo):
        self.codigos.append(codigo)
        if self.erro and "pcall" in codigo:
            self.dados["ponte_lut_erro"] = self.erro

    def SetData(self, chave, valor):
        self.dados[chave] = valor

    def GetData(self, chave):
        if chave != "ponte_lut_tamanho":
            return self.dados.get(chave)
        self.consultas += 1
        if self.consultas >= self.pronto_na:
            token = re.search(r"-- token:(\S+)", self.codigos[-1]).group(1)
            return f"{token}={self.tamanho}"
        return self.dados.get(chave, "")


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


def test_estado_velho_nao_engana(tmp_path):
    arq = tmp_path / "x.cube"
    arq.write_text("LUT_3D_SIZE 2\n")
    fu = Fu(pronto_na=10 ** 9, tamanho=arq.stat().st_size, velho=str(arq.stat().st_size))
    with pytest.raises(PonteErro):
        luts.instalar_lut(Resolve(fu), arq, espera_max_s=0.3, intervalo_s=0.05)


def test_erro_do_lua_aparece(tmp_path):
    arq = tmp_path / "x.cube"
    arq.write_text("LUT_3D_SIZE 2\n")
    fu = Fu(pronto_na=10 ** 9, erro="Permission denied")
    with pytest.raises(PonteErro, match="Permission denied"):
        luts.instalar_lut(Resolve(fu), arq, espera_max_s=5, intervalo_s=0.05)


def test_caminho_relativo_vira_absoluto(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "look.cube").write_text("LUT_3D_SIZE 2\n")
    fu = Fu(pronto_na=1, tamanho=(tmp_path / "look.cube").stat().st_size)
    luts.instalar_lut(Resolve(fu), Path("look.cube"), espera_max_s=1, intervalo_s=0.01)
    assert str(tmp_path / "look.cube") in fu.codigos[0]


@pytest.mark.parametrize("ruim", ["../fora", "a/b", "x\ny", ""])
def test_subpasta_invalida(tmp_path, ruim):
    arq = tmp_path / "x.cube"
    arq.write_text("LUT_3D_SIZE 2\n")
    with pytest.raises(PonteErro, match="subpasta"):
        luts.instalar_lut(Resolve(Fu()), arq, subpasta=ruim)


@pytest.mark.parametrize("txt", ["x]=", "x]==", "]]", "a]=]b"])
def test_lua_str_fecha_certo(txt):
    lit = luts._lua_str(txt)
    nivel = re.match(r"\[(=*)\[", lit).group(1)
    assert lit == f"[{nivel}[{txt}]{nivel}]" and f"]{nivel}]" not in txt + "]"
