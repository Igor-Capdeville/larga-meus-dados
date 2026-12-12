# Como instalar a extensão larga-meus-dados no app Claude

O arquivo `larga-meus-dados-<versão>.mcpb` é uma extensão do **app Claude para desktop**. Ele não abre sozinho em outros programas.

## Antes de começar

- **App Claude para desktop.** Baixe em [claude.ai/download](https://claude.ai/download), se ainda não tiver.
- **Python 3.8 ou mais novo:**
  - Windows: no PowerShell, rode `winget install Python.Python.3.12`, ou baixe em [python.org](https://www.python.org/downloads/).
  - Mac: baixe em [python.org](https://www.python.org/downloads/).
  - Linux: quase sempre já vem instalado.

## Instalar

1. **Abra o app Claude.**
2. **Arraste o arquivo `.mcpb`** da pasta Downloads para dentro da janela do app. Aparece a tela de instalação.

   Se arrastar não funcionar, use o menu do app: **Configurações → Extensões**, depois **Configurações avançadas → Instalar extensão…**, e escolha o arquivo. O nome do botão pode variar um pouco conforme a versão do app.
3. **Preencha os campos.** Nome completo e e-mail são obrigatórios; cidade e estado são opcionais. Depois confirme a instalação.
4. **Saia do app de verdade e abra de novo.** No Windows, clique com o botão direito no ícone do Claude perto do relógio e escolha Sair. No Mac, use Cmd+Q.
5. **Comece uma conversa nova** e pergunte: *"Qual a situação dos meus pedidos no larga-meus-dados?"*

## Se der problema

**O Windows pergunta "Selecione um aplicativo para abrir este .mcpb arquivo".** Feche essa janela sem escolher nada. Com o app Claude instalado pela Microsoft Store, o Windows não sabe que esse arquivo é dele. Use o passo 2: arraste o arquivo para a janela do app, ou instale pelo menu de Extensões.

**O app avisa que a extensão não é assinada.** É esperado: o projeto é aberto e feito por voluntários, sem certificado pago. O código está em [github.com/Igor-Capdeville/larga-meus-dados](https://github.com/Igor-Capdeville/larga-meus-dados).

**O app diz que não encontrou o Python, ou a extensão não inicia.** Instale o Python (veja "Antes de começar"). No Windows, a extensão usa o lançador `py`, que vem com o Python do python.org e do winget. Depois, saia do app e abra de novo.

**As ferramentas aparecem em dobro.** Você também registrou a ferramenta à mão antes. Na pasta do projeto, rode `py larga_meus_dados.py conectar-claude --undo` (no Mac e no Linux, `python3` no lugar de `py`).

**As ferramentas não aparecem.** Saia do app de verdade, abra de novo e comece uma conversa **nova**: as ferramentas só entram nas conversas abertas depois da instalação.

## Onde ficam seus dados

No seu computador, na pasta `.larga_meus_dados` dentro da sua pasta pessoal. Nada é enviado sem você pedir.

Mais ajuda: [COMECE-AQUI.md](https://github.com/Igor-Capdeville/larga-meus-dados/blob/main/COMECE-AQUI.md)
