"""Instala e aplica LUTs (.cube) no Resolve, inclusive na versão da App Store.

Na App Store o Resolve vive numa caixa de areia: só ele enxerga a própria pasta
de LUT. Por isso a cópia é feita por Lua DENTRO do Resolve (fusion.Execute),
e a gente espera até o tamanho do arquivo copiado bater com o original.
"""
from __future__ import annotations

import re
import time
import uuid
from pathlib import Path

from . import PonteErro

# Pasta de LUT da própria instância: no contêiner da App Store ou na do site.
_LUA_BASE = ('(string.find(os.getenv("HOME"), "Containers") and os.getenv("HOME").."/Library/Application Support/LUT" '
             'or "/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT")')
_ERRO = "ponte_lut_erro"
_TAMANHO = "ponte_lut_tamanho"


def _lua_str(txt: str) -> str:
    """Texto literal em Lua sem precisar escapar nada (colchetes longos)."""
    nivel = "="
    while f"]{nivel}]" in txt + "]":
        nivel += "="
    return f"[{nivel}[{txt}]{nivel}]"


def _validar_subpasta(subpasta: str) -> None:
    if not subpasta or ".." in subpasta or "/" in subpasta or "\\" in subpasta or re.search(r"[\x00-\x1f]", subpasta):
        raise PonteErro(f"Nome de subpasta inválido: {subpasta!r}. Use só um nome simples, como CrIAndo.")


def instalar_lut(resolve, arquivo: Path, subpasta: str = "CrIAndo", espera_max_s: float = 30,
                 intervalo_s: float = 0.5) -> str:
    """Copia a LUT para <pasta de LUT>/<subpasta>/ e devolve "subpasta/nome.cube"."""
    _validar_subpasta(subpasta)
    arquivo = Path(arquivo).expanduser().resolve()
    if not arquivo.is_file():
        raise PonteErro(f"A LUT {arquivo} não existe.")
    if "\n" in str(arquivo) or "\r" in str(arquivo):
        raise PonteErro("O caminho da LUT tem quebra de linha. Renomeie o arquivo ou a pasta.")
    tamanho = arquivo.stat().st_size
    token = uuid.uuid4().hex
    fu = resolve.Fusion()
    fu.SetData(_ERRO, "")
    fu.SetData(_TAMANHO, "")
    destino = f"local d = {_LUA_BASE}..\"/\"..{_lua_str(subpasta)}..\"/\"; local f = d..{_lua_str(arquivo.name)}"
    fu.Execute(
        f"{destino}\n"
        "local ok, err = pcall(function()\n"
        "  bmd.createdir(d)\n"
        f"  local i = assert(io.open({_lua_str(str(arquivo))}, \"rb\")); local s = i:read(\"*a\"); i:close()\n"
        "  os.remove(f..\".part\")\n"
        "  local o = assert(io.open(f..\".part\", \"wb\")); o:write(s); o:close()\n"
        "  os.remove(f); assert(os.rename(f..\".part\", f))\n"
        "end)\n"
        f"if not ok then fu:SetData(\"{_ERRO}\", tostring(err)) end"
    )
    conferir = (f"-- token:{token}\n{destino}; local h = io.open(f, \"rb\"); local n = 0\n"
                f"if h then n = h:seek(\"end\"); h:close() end; fu:SetData(\"{_TAMANHO}\", \"{token}=\"..tostring(n))")
    esperado = f"{token}={tamanho}"
    limite = time.monotonic() + espera_max_s
    while True:
        erro = fu.GetData(_ERRO)
        if erro:
            raise PonteErro(f"O Resolve não conseguiu copiar a LUT: {erro}")
        fu.Execute(conferir)
        if fu.GetData(_TAMANHO) == esperado:
            break
        if time.monotonic() >= limite:
            raise PonteErro("A LUT não terminou de copiar. Confira o espaço em disco e se o Resolve consegue "
                            "ler a pasta da LUT (no Resolve da App Store, prefira uma pasta dentro de Filmes ou Documentos).")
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
