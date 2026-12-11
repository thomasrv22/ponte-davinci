"""Acha o DaVinci Resolve instalado e conecta pela API de script."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import plistlib
from pathlib import Path
from typing import Callable

from . import PonteErro

APPS = ["DaVinci Resolve Studio.app", "DaVinci Resolve.app"]
FUSIONSCRIPT = Path("Contents/Libraries/Fusion/fusionscript.so")


def achar_app(apps: Path = Path("/Applications")) -> Path | None:
    for nome in APPS:
        app = apps / nome
        if (app / FUSIONSCRIPT).exists():
            return app
    return None


def edicao(app: Path) -> str:
    """studio-site, studio-appstore, free-site ou free-appstore."""
    try:
        bundle = plistlib.loads((app / "Contents" / "Info.plist").read_bytes()).get("CFBundleIdentifier", "")
    except (OSError, plistlib.InvalidFileException):
        bundle = ""
    if bundle.endswith("DaVinciResolveAppStore"):
        return "studio-appstore"
    if bundle.endswith("DaVinciResolveLite"):
        return "free-appstore"
    return "studio-site" if "Studio" in app.name else "free-site"


def _carregar(so: Path):
    loader = importlib.machinery.ExtensionFileLoader("fusionscript", str(so))
    spec = importlib.util.spec_from_loader("fusionscript", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def conectar(apps: Path = Path("/Applications"), carregar: Callable = _carregar):
    """Devolve o objeto Resolve. O Resolve precisa estar aberto."""
    app = achar_app(apps)
    if app is None:
        raise PonteErro(f"Não encontrei o DaVinci Resolve em {apps}. Instale o Resolve (Studio, do site ou da App Store).")
    try:
        resolve = carregar(app / FUSIONSCRIPT).scriptapp("Resolve")
    except (ImportError, OSError) as e:
        raise PonteErro(f"Não consegui carregar a biblioteca de script do Resolve ({e}). "
                        "Use o Python do macOS (python3) num Mac Apple Silicon.")
    if not resolve:
        if edicao(app).startswith("free"):
            raise PonteErro("O DaVinci Resolve gratuito não aceita script de fora. Use o Studio, ou rode pelo "
                            "console interno do Resolve (Workspace → Console → Py3; veja o README).")
        raise PonteErro("Abra o DaVinci Resolve e tente de novo. Se ele já está aberto, confira em "
                        "Preferences → System → General → External scripting using: Local.")
    return resolve
