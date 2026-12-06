# screenshot

Ferramenta leve de screenshot para GNOME/Wayland, com edição de tarjas
(retângulos preenchidos) na hora da captura e saída para arquivo ou área
de transferência.

## Como funciona

1. Ao rodar, captura a tela inteira **instantaneamente** via portal
   `org.freedesktop.portal.Screenshot` (sem diálogo, sem poluir o sistema).
2. Abre um editor fullscreen com a imagem:
   - A ferramenta **Retângulo** vem ativa: **arrastar com o mouse** desenha
     uma tarja (retângulo preenchido) na cor atual.
   - A ferramenta **Seleção** permite **arrastar para escolher a área** que
     será salva/copiada (o restante fica escurecido). Clique simples ou
     botão direito limpa a seleção. Com uma seleção ativa, **Salvar** e
     **Copiar** recortam a imagem para essa área — e você pode voltar à
     ferramenta Retângulo para tarjar dentro dela antes de salvar.
   - Botão **Cor** abre a roda de cores (anel de matiz + quadrado de
     saturação/brilho) para trocar a cor da próxima tarja.
   - **Desfazer** (`Ctrl+Z`) remove a última tarja, **Limpar** remove todas.
   - **Salvar** (`Ctrl+S`) abre um diálogo para escolher **onde salvar** e o
     nome do arquivo (sugere `screenshot-<data>.png` em `~/Pictures` ou no
     diretório passado por `--save-dir`). Cancelar o diálogo volta ao editor
     sem salvar.
   - **Copiar** (`Ctrl+C`) manda a imagem final para a área de transferência.
   - **Cancelar** (`Esc`) fecha sem gravar nada.

## Instalação

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Nada é instalado no sistema: tudo fica no `.venv/` do projeto
(PyQt6 + jeepney, cliente DBus puro-python).

## Uso

```bash
./screenshot.sh              # captura instantânea da tela toda
./screenshot.sh --interactive  # usa o diálogo nativo do GNOME (tela/janela/área)
./screenshot.sh --save-dir ~/Imagens/shots
```

## Atalho de teclado (GNOME)

Configurações → Teclado → *Atalhos personalizados* → **+**:

- **Nome:** screenshot
- **Comando:** `/Path/To/Repo/screenshot.sh`
- **Atalho:** ex. `Print` ou `Ctrl+Print`

Depois disso, a tecla dispara a captura e o editor abre na hora.

## Notas

- **Copiar:** no Wayland, a área de transferência pertence ao processo que a
  definiu. Por isso, após copiar, o app fica vivo em segundo plano (sem janela)
  até você copiar outra coisa — só então ele encerra, e o conteúdo nunca se
  perde. Como o `screenshot.sh` já dispara o app desacoplado do terminal,
  esse processo é invisível e não ocupa seu shell.
- **Multi-monitor:** a captura não-interativa cobre o desktop inteiro
  (todos os monitores) em resolução nativa.

