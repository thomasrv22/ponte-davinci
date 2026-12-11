import plistlib
from types import SimpleNamespace

import pytest

from ponte_davinci import PonteErro, conexao


def _app(tmp_path, nome, bundle):
    app = tmp_path / nome
    (app / "Contents" / "Libraries" / "Fusion").mkdir(parents=True)
    (app / "Contents" / "Libraries" / "Fusion" / "fusionscript.so").write_bytes(b"")
    (app / "Contents" / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": bundle}))
    return app


@pytest.mark.parametrize("nome,bundle,esperado", [
    ("DaVinci Resolve Studio.app", "com.blackmagic-design.DaVinciResolveAppStore", "studio-appstore"),
    ("DaVinci Resolve.app", "com.blackmagic-design.DaVinciResolveLite", "free-appstore"),
    ("DaVinci Resolve Studio.app", "com.blackmagic-design.DaVinciResolve", "studio-site"),
    ("DaVinci Resolve.app", "com.blackmagic-design.DaVinciResolve", "free-site"),
])
def test_edicao(tmp_path, nome, bundle, esperado):
    assert conexao.edicao(_app(tmp_path, nome, bundle)) == esperado


def test_acha_studio_antes_do_free(tmp_path):
    _app(tmp_path, "DaVinci Resolve.app", "com.blackmagic-design.DaVinciResolve")
    studio = _app(tmp_path, "DaVinci Resolve Studio.app", "com.blackmagic-design.DaVinciResolve")
    assert conexao.achar_app(tmp_path) == studio


def test_sem_resolve_instalado(tmp_path):
    with pytest.raises(PonteErro, match="Não encontrei o DaVinci Resolve"):
        conexao.conectar(apps=tmp_path)


def test_resolve_fechado(tmp_path):
    _app(tmp_path, "DaVinci Resolve Studio.app", "com.blackmagic-design.DaVinciResolve")
    falso = SimpleNamespace(scriptapp=lambda nome: None)
    with pytest.raises(PonteErro) as e:
        conexao.conectar(apps=tmp_path, carregar=lambda so: falso)
    assert str(e.value).startswith("Abra o DaVinci Resolve e tente de novo")
    assert "External scripting" in str(e.value) and "Local" in str(e.value)


def test_resolve_gratuito(tmp_path):
    _app(tmp_path, "DaVinci Resolve.app", "com.blackmagic-design.DaVinciResolve")
    falso = SimpleNamespace(scriptapp=lambda nome: None)
    with pytest.raises(PonteErro, match="gratuito"):
        conexao.conectar(apps=tmp_path, carregar=lambda so: falso)


def test_fusionscript_nao_carrega(tmp_path):
    _app(tmp_path, "DaVinci Resolve Studio.app", "com.blackmagic-design.DaVinciResolve")
    def quebra(so):
        raise ImportError("arquitetura errada")
    with pytest.raises(PonteErro, match="arquitetura errada"):
        conexao.conectar(apps=tmp_path, carregar=quebra)


def test_conecta(tmp_path):
    _app(tmp_path, "DaVinci Resolve Studio.app", "com.blackmagic-design.DaVinciResolve")
    resolve = object()
    falso = SimpleNamespace(scriptapp=lambda nome: resolve)
    assert conexao.conectar(apps=tmp_path, carregar=lambda so: falso) is resolve
