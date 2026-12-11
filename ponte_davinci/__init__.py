"""ponte-davinci: o Claude conversando com o DaVinci Resolve."""
from __future__ import annotations


class PonteErro(Exception):
    """Erro com mensagem em português, pronta para mostrar ao usuário."""


from .conexao import conectar, edicao  # noqa: E402
from .luts import aplicar_lut, instalar_lut  # noqa: E402
from .timeline import exportar_quadro, timeline_da_pasta  # noqa: E402

__all__ = ["PonteErro", "conectar", "edicao", "instalar_lut", "aplicar_lut", "timeline_da_pasta", "exportar_quadro"]
