"""Monta timeline a partir de uma pasta e exporta quadros."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Callable

from . import PonteErro

MIDIA = {".mov", ".mp4", ".m4v", ".mxf", ".braw", ".r3d", ".avi", ".mkv", ".wav", ".mp3", ".aif", ".aiff",
         ".m4a", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".dng"}


def _projeto(resolve):
    projeto = resolve.GetProjectManager().GetCurrentProject()
    if not projeto:
        raise PonteErro("Nenhum projeto aberto no Resolve. Abra (ou crie) um projeto e tente de novo.")
    return projeto


def em_rede(pasta: Path) -> bool:
    """True se a pasta está num disco de rede (SMB, AFP, NFS)."""
    try:
        saida = subprocess.run(["df", "-P", str(pasta)], capture_output=True, text=True).stdout.splitlines()
        origem = saida[-1].split()[0] if len(saida) > 1 else ""
    except (OSError, IndexError):
        return False
    return origem.startswith("//") or ":" in origem


def timeline_da_pasta(resolve, pasta: Path, nome: str, rede: Callable[[Path], bool] = em_rede):
    """Importa a mídia da pasta (ordem alfabética) e cria a timeline `nome` no projeto aberto."""
    pasta = Path(pasta).expanduser()
    arquivos = sorted((p for p in pasta.iterdir() if p.is_file() and not p.name.startswith(".")
                       and p.suffix.lower() in MIDIA), key=lambda p: p.name.lower()) if pasta.is_dir() else []
    if not arquivos:
        raise PonteErro(f"Nenhum vídeo, áudio ou foto em {pasta}.")
    projeto = _projeto(resolve)
    if rede(pasta):
        print("Aviso: a pasta está num disco de rede. No Resolve da App Store a mídia de rede aparece "
              "'Media Offline'; copie para um disco local se isso acontecer.", file=sys.stderr)
    pool = projeto.GetMediaPool()
    clipes = pool.ImportMedia([str(p) for p in arquivos])
    if not clipes:
        raise PonteErro("O Resolve não importou a mídia. Confira se os arquivos abrem no Resolve.")
    tl = pool.CreateTimelineFromClips(nome, clipes)
    if not tl:
        raise PonteErro(f"Não consegui criar a timeline '{nome}'. Já existe uma com esse nome?")
    return tl


def exportar_quadro(resolve, item, destino: Path) -> Path:
    """Exporta o quadro atual (ou o início de `item`) como imagem."""
    projeto = _projeto(resolve)
    if item is not None:
        tl = projeto.GetCurrentTimeline()
        fps = float(tl.GetSetting("timelineFrameRate") or 24)
        quadro = int(item.GetStart())
        s, f = divmod(quadro, int(round(fps)))
        tl.SetCurrentTimecode(f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}:{f:02d}")
    destino = Path(destino).expanduser()
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not projeto.ExportCurrentFrameAsStill(str(destino)) or not destino.exists():
        raise PonteErro("O Resolve não exportou o quadro. Abra a página Color ou Edit com a timeline e tente de novo.")
    return destino
