"""Teste com o Resolve DE VERDADE (não roda no pytest).

ATENÇÃO: abre o projeto descartável TESTE_PONTE, o que fecha o projeto aberto.
Salve seu trabalho antes. Uso:

  python3 tests/manual_smoke.py --lut minha.cube --midia ~/Movies/teste --pode-trocar-projeto

Passa se: a LUT instala, aplica no 1º clipe e o quadro exportado muda (diferença média > 2 níveis).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ponte_davinci import PonteErro, aplicar_lut, conectar, exportar_quadro, instalar_lut, timeline_da_pasta  # noqa: E402

SAIDA = Path(__file__).parent / "saida"


def diferenca_media(a: Path, b: Path) -> float:
    from PIL import Image, ImageChops, ImageStat  # pip install pillow
    x, y = Image.open(a).convert("RGB"), Image.open(b).convert("RGB").resize(Image.open(a).size)
    return sum(ImageStat.Stat(ImageChops.difference(x, y)).mean) / 3


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lut", required=True)
    ap.add_argument("--midia", required=True)
    ap.add_argument("--pode-trocar-projeto", action="store_true")
    a = ap.parse_args()
    if not a.pode_trocar_projeto:
        print("Este teste fecha o projeto aberto. Salve e rode de novo com --pode-trocar-projeto.")
        return 2
    try:
        resolve = conectar()
        pm = resolve.GetProjectManager()
        if not pm.LoadProject("TESTE_PONTE") and not pm.CreateProject("TESTE_PONTE"):
            raise PonteErro("Não consegui abrir nem criar o projeto TESTE_PONTE.")
        tl = timeline_da_pasta(resolve, Path(a.midia), "PONTE_SMOKE")
        item = tl.GetItemListInTrack("video", 1)[0]
        antes = exportar_quadro(resolve, item, SAIDA / "antes.png")
        rel = instalar_lut(resolve, Path(a.lut))
        resolve.OpenPage("color")
        if not aplicar_lut(item, rel):
            raise PonteErro(f"A LUT {rel} não pegou no nó 1.")
        depois = exportar_quadro(resolve, item, SAIDA / "depois.png")
    except PonteErro as e:
        print("FALHOU:", e)
        return 1
    d = diferenca_media(antes, depois)
    print(f"LUT {rel} · diferença média {d:.1f} níveis · {'OK' if d > 2 else 'FALHOU'}")
    return 0 if d > 2 else 1


if __name__ == "__main__":
    sys.exit(main())
