# Comece aqui

Escolha um dos três caminhos. O primeiro é o mais fácil.

## Caminho 1: extensão do app Claude (recomendado)

O Claude conduz tudo para você: escreve as cartas, lê as respostas, cobra os prazos e pergunta antes de enviar qualquer coisa.

1. **Instale o Python**, se ainda não tiver:
   - Windows: abra o PowerShell e rode `winget install Python.Python.3.12`. Ou baixe em [python.org](https://www.python.org/downloads/) e marque "Add python.exe to PATH" na instalação.
   - Mac: baixe em [python.org](https://www.python.org/downloads/).
   - Linux: quase sempre já vem instalado.
2. **Baixe a extensão:** o arquivo `larga-meus-dados-<versão>.mcpb` na [página da última versão](https://github.com/Igor-Capdeville/larga-meus-dados/releases/latest).
3. **Instale:** abra o app Claude para desktop e arraste o arquivo para dentro da janela dele, ou use **Configurações → Extensões → Configurações avançadas → Instalar extensão…**. O app mostra uma tela de instalação. O passo a passo, com os problemas comuns, está em [INSTALAR-EXTENSAO.md](INSTALAR-EXTENSAO.md), que também vai junto do download. Preencha:
   - nome completo e e-mail (obrigatórios);
   - cidade e estado (opcionais).
   
   A opção "Só empresas brasileiras" já vem ligada.
4. **Abra uma conversa nova** e pergunte: *"Qual a situação dos meus pedidos no larga-meus-dados?"*
5. **Opcional:** instale a skill `larga-meus-dados` (pasta [`skills/larga-meus-dados`](skills/larga-meus-dados)), que ensina ao Claude a rotina semanal. Ative também os conectores do Gmail e do Google Agenda. Com eles, o Claude:
   - cria os e-mails como rascunhos no seu Gmail, para você enviar;
   - lê as respostas das empresas;
   - põe os prazos na sua agenda.
   
   Nada disso pede senha de app.

Seus dados ficam no seu computador, na pasta `.larga_meus_dados` dentro da sua pasta pessoal.

## Caminho 2: registrar à mão no app Claude ou no Claude Code

Use este caminho se a extensão não funcionar para você, ou se quiser rodar a partir de uma cópia do repositório.

1. **Baixe a ferramenta.** Uma opção é `git clone https://github.com/Igor-Capdeville/larga-meus-dados`. A outra é baixar o ZIP pelo botão verde **Code → Download ZIP** e descompactar.
2. **Entre na pasta e preencha seus dados** respondendo às perguntas:
   ```
   py larga_meus_dados.py configurar-automacao
   ```
   No Mac e no Linux, use `python3` no lugar de `py`.
3. **Ligue ao app Claude para desktop.** O comando abaixo acha o arquivo certo do app, inclusive na versão da Microsoft Store, guarda uma cópia dele e registra a ferramenta:
   ```
   py larga_meus_dados.py conectar-claude
   ```
   No Claude Code, rode:
   ```
   claude mcp add larga-meus-dados -- py C:/caminho/larga_meus_dados.py mcp
   ```
4. **Saia do app de verdade e abra de novo.**
   - Windows: botão direito no ícone perto do relógio → Sair.
   - Mac: Cmd+Q.
   
   Depois comece uma **conversa nova**.
5. **Se algo não funcionar,** rode o diagnóstico. Ele mostra uma linha por peça e diz o que falta:
   ```
   py larga_meus_dados.py diagnostico
   ```

## Caminho 3: sem IA

```
py larga_meus_dados.py
```

Isso abre um menu. Siga os itens na ordem; o passo a passo está em [COMO-USAR.md](COMO-USAR.md).

## Problemas comuns

**O Windows pergunta com qual aplicativo abrir o arquivo `.mcpb`.** Feche essa janela sem escolher nada. Com o app Claude da Microsoft Store, o Windows não associa o arquivo ao app. Arraste o arquivo para dentro da janela do Claude, ou instale pelo menu de Extensões. Veja [INSTALAR-EXTENSAO.md](INSTALAR-EXTENSAO.md).

**"python" abre a Microsoft Store ou diz que não existe (Windows).** O Windows tem um atalho com esse nome que só leva à Store. Use `py` no lugar de `python`. Se nem `py` existir, instale o Python pelo passo 1 do Caminho 1.

**As ferramentas do larga-meus-dados não aparecem no Claude.** Faça nesta ordem:
1. Saia do app de verdade (fechar a janela não basta) e abra de novo.
2. Comece uma conversa nova: as ferramentas entram nas conversas abertas depois do registro.
3. Rode `py larga_meus_dados.py diagnostico` e veja a linha "App Claude".

**O app Claude foi instalado pela Microsoft Store.** Ele guarda a configuração numa pasta diferente da documentada em muitos guias. O `conectar-claude` já sabe disso. Se você registrou à mão antes, rode o `conectar-claude` de novo.

**Aparecem duas cópias das ferramentas.** A extensão e o registro à mão estão ligados juntos. Fique com um só. Para tirar o registro à mão, rode `py larga_meus_dados.py conectar-claude --undo`.

**Mudei de pasta e parou de funcionar.** O app guarda o caminho do script. Rode `conectar-claude` de novo na pasta nova. A extensão não tem esse problema.

**Quero que a ferramenta envie sozinha, num servidor.** Veja [AUTOMACAO.md](AUTOMACAO.md). É o único caso que precisa de senha de app.
