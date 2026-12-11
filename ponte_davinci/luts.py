"""Instala e aplica LUTs (.cube) no Resolve, inclusive na versão da App Store.

Na App Store o Resolve vive numa caixa de areia: só ele enxerga a própria pasta
de LUT. Por isso a cópia é feita por Lua DENTRO do Resolve (fusion.Execute),
e a gente espera até o tamanho do arquivo copiado bater com o original.
"""
from __future__ import annotations

import time
from pathlib import Path

from . import PonteErro

# Pasta de LUT da própria instância: no contêiner da App Store ou na do site.
_LUA_BASE = ('(string.find(os.getenv("HOME"), "Containers") and os.getenv("HOME").."/Library/Application Support/LUT" '
             'or "/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT")')


def _lua_str(txt: str) -> str:
    """Texto literal em Lua sem precisar escapar nada (colchetes longos)."""
    nivel = "="
    while f"]{nivel}]" in txt:
        nivel += "="
    return f"[{nivel}[{txt}]{nivel}]"


def instalar_lut(resolve, arquivo: Path, subpasta: str = "CrIAndo", espera_max_s: float = 30,
                 intervalo_s: float = 0.5) -> str:
    """Copia a LUT para <pasta de LUT>/<subpasta>/ e devolve "subpasta/nome.cube"."""
    arquivo = Path(arquivo).expanduser()
    if not arquivo.is_file():
        raise PonteErro(f"A LUT {arquivo} não existe.")
    tamanho = arquivo.stat().st_size
    fu = resolve.Fusion()
    chave = "ponte_lut_tamanho"
    destino = f"local d = {_LUA_BASE}..\"/\"..{_lua_str(subpasta)}..\"/\""
    fu.Execute(
        f"{destino}; bmd.createdir(d)\n"
        f"local i = io.open({_lua_str(str(arquivo))}, \"rb\"); local s = i:read(\"*a\"); i:close()\n"
        f"local o = io.open(d..{_lua_str(arquivo.name)}, \"wb\"); o:write(s); o:close()"
    )
    conferir = (f"{destino}; local h = io.open(d..{_lua_str(arquivo.name)}, \"rb\"); local n = 0\n"
                f"if h then n = h:seek(\"end\"); h:close() end; fu:SetData(\"{chave}\", tostring(n))")
    limite = time.monotonic() + espera_max_s
    while True:
        fu.Execute(conferir)
        if fu.GetData(chave) == str(tamanho):
            break
        if time.monotonic() >= limite:
            raise PonteErro("A LUT não terminou de copiar. Confira o espaço em disco e tente de novo.")
        time.sleep(intervalo_s)
    projeto = resolve.GetProjectManager().GetCurrentProject()
    if projeto:
        projeto.RefreshLUTList()
    return f"{subpasta}/{arquivo.name}"


def aplicar_lut(item, relativo: str, no: int = 1) -> bool:
    """Põe a LUT no nó `no` do clipe e confere se pegou."""
    grafo = item.GetNodeGraph()
    if not grafo or not grafo.SetLUT(no, relativo):
        return False
    lido = grafo.GetLUT(no) or ""
    return lido.replace("\\", "/").endswith(relativo)
