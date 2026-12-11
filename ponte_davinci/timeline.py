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
        saida = subprocess.run(["df", "-P", str(pasta)], capture_output=True, text=True, timeout=5).stdout.splitlines()
        origem = saida[-1].split()[0] if len(saida) > 1 else ""
    except (OSError, IndexError, subprocess.TimeoutExpired):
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


def quadro_para_tc(quadro: int, fps: str, drop_frame: bool) -> str:
    """Número absoluto do quadro → timecode (com drop-frame em 29,97 e 59,94)."""
    taxa = float(str(fps).split()[0])
    inteiro = int(round(taxa))
    sep = ":"
    if drop_frame and inteiro in (30, 60):
        sep = ";"
        pula = inteiro // 15
        por_10min = int(round(taxa * 600))
        por_min = inteiro * 60 - pula
        d, m = divmod(quadro, por_10min)
        quadro += pula * 9 * d + (pula * ((m - pula) // por_min) if m > pula else 0)
    f = quadro % inteiro
    s = quadro // inteiro
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}{sep}{f:02d}"


def exportar_quadro(resolve, item, destino: Path) -> Path:
    """Exporta o quadro atual (ou o início de `item`) como imagem."""
    projeto = _projeto(resolve)
    if item is not None:
        tl = projeto.GetCurrentTimeline()
        if not tl:
            raise PonteErro("Nenhuma timeline aberta no Resolve. Abra a timeline do clipe e tente de novo.")
        try:
            tc = quadro_para_tc(int(item.GetStart()), tl.GetSetting("timelineFrameRate") or "24",
                                tl.GetSetting("timelineDropFrameTimecode") == "1")
        except ValueError:
            raise PonteErro("Não entendi a taxa de quadros da timeline.")
        if not tl.SetCurrentTimecode(tc):
            raise PonteErro(f"O Resolve não foi para o quadro {tc}. Abra a página Edit ou Color e tente de novo.")
    destino = Path(destino).expanduser()
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not projeto.ExportCurrentFrameAsStill(str(destino)) or not destino.exists():
        raise PonteErro("O Resolve não exportou o quadro. Abra a página Color ou Edit com a timeline e tente de novo.")
    return destino
