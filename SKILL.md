---
name: ponte-davinci
description: Conecta o Claude ao DaVinci Resolve aberto. Use quando o usuário pedir para instalar ou aplicar uma LUT, montar uma timeline a partir de uma pasta, ou exportar um quadro do Resolve.
---

# ponte-davinci: o Claude no DaVinci Resolve

Pacote Python clonado em `~/ponte-davinci` (se o usuário clonou em outro lugar, pergunte onde).
Rode os scripts com `sys.path.insert(0, os.path.expanduser("~/ponte-davinci"))` e `from ponte_davinci import ...`.

## As 5 funções
- `conectar()` → objeto Resolve. O Resolve precisa estar ABERTO e com Preferences → System → General → External scripting using: **Local**. Se der erro, mostre a mensagem ao usuário: ela diz o que fazer.
- `edicao(app)` → `studio-site`, `studio-appstore`, `free-site` ou `free-appstore` (use `conexao.achar_app()` para achar o app).
- `instalar_lut(resolve, Path("~/Movies/look.cube"))` → `"CrIAndo/look.cube"`. Funciona na versão da App Store (copia por dentro do Resolve e espera terminar).
- `aplicar_lut(item, "CrIAndo/look.cube", no=1)` → True só se a LUT realmente pegou. Precisa estar na página Color (`resolve.OpenPage("color")`).
- `timeline_da_pasta(resolve, Path("pasta"), "Nome")` → importa a mídia em ordem alfabética e cria a timeline no projeto ABERTO.
- `exportar_quadro(resolve, item, Path("quadro.png"))` → exporta o início do clipe (ou o quadro atual com `item=None`).

Todo erro esperado vem como `PonteErro` com mensagem em português: mostre a mensagem ao usuário.

## Regras
1. Um projeto por vez. Nunca troque, feche ou crie projeto sem o usuário pedir: isso fecha o trabalho dele.
2. Nunca mexa na timeline ou na cor de um projeto do usuário sem pedir. Para testar, peça um projeto descartável.
3. Script externo (Python fora do Resolve) só funciona no **Studio**. No Resolve gratuito, o usuário cola o código no console interno (Workspace → Console → Py3); lá não use `conectar()`: o objeto `resolve` já existe.
4. Mídia em disco de rede aparece "Media Offline" no Resolve da App Store: avise e sugira copiar para disco local.
