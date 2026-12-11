# ponte-davinci · o Claude no DaVinci Resolve

Uma ponte pequena entre o Claude e o DaVinci Resolve: instala e aplica LUT,
monta timeline a partir de uma pasta e exporta quadros. Com mensagens em
português quando algo dá errado.

## Requisito honesto

- macOS Apple Silicon e Python 3.9 ou mais novo (o do macOS serve).
- **DaVinci Resolve Studio** (site ou App Store): a API de script externa só
  funciona no Studio. No Resolve gratuito, os mesmos comandos rodam pelo console
  interno (Workspace → Console → Py3).
- O Resolve precisa estar aberto.

## Instalar

```bash
git clone https://github.com/<conta>/ponte-davinci.git ~/ponte-davinci
mkdir -p ~/.claude/skills/ponte-davinci && cp ~/ponte-davinci/SKILL.md ~/.claude/skills/ponte-davinci/
```

Depois é só pedir ao Claude: "instala essa LUT no Resolve e aplica no primeiro clipe".

## Usar direto em Python

```python
import sys; sys.path.insert(0, "/Users/voce/ponte-davinci")
from pathlib import Path
from ponte_davinci import conectar, instalar_lut, aplicar_lut

resolve = conectar()
rel = instalar_lut(resolve, Path("~/Downloads/meu_look.cube"))
tl = resolve.GetProjectManager().GetCurrentProject().GetCurrentTimeline()
resolve.OpenPage("color")
aplicar_lut(tl.GetItemListInTrack("video", 1)[0], rel)
```

## Resolve da App Store

Na versão da App Store, o Resolve só enxerga a própria pasta de LUT (dentro do
contêiner dele). Por isso `instalar_lut` copia o arquivo **por dentro** do
Resolve e espera a cópia terminar antes de atualizar a lista de LUTs.

## Testes

```bash
python3 -m pip install pytest && python3 -m pytest -q
```

`tests/manual_smoke.py` testa com o Resolve de verdade. Ele abre um projeto
descartável (`TESTE_PONTE`), então salve seu trabalho antes.

Licença MIT. DaVinci Resolve é marca da Blackmagic Design e Claude é marca da
Anthropic. Projeto independente, sem vínculo com elas.
