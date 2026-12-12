# Usar o larga-meus-dados com o Claude

Com isto, o Claude conduz a rotina por você: lê as respostas das empresas, explica cada uma, prepara as réplicas, cobra quem atrasou, põe os prazos no seu Google Agenda e te manda um resumo. Ele sempre pergunta antes de enviar qualquer e-mail.

São três peças:

1. **O servidor MCP**, que já vem no script (`python larga_meus_dados.py mcp`). É por ele que o Claude usa a ferramenta.
2. **A skill `larga-meus-dados`** (pasta `skills/larga-meus-dados`). Ela ensina o Claude a conduzir a rotina e as regras de segurança.
3. **Conectores opcionais:** Gmail (para ler as respostas sem senha de app) e Google Agenda (para os prazos).

Nada disso é obrigatório: a ferramenta funciona sozinha pelo menu ou agendada ([AUTOMACAO.md](AUTOMACAO.md)).

## 1. Conectar o servidor MCP

Escolha **um** jeito. Os seus dados ficam onde o script roda, então use sempre o mesmo lugar.

### a) No seu computador

**Extensão (mais fácil).** Baixe o `.mcpb` na [última versão](https://github.com/Igor-Capdeville/larga-meus-dados/releases/latest) e arraste-o para dentro do app Claude para desktop (ou use Configurações → Extensões). Preencha nome e e-mail na tela de instalação. Passo a passo: [INSTALAR-EXTENSAO.md](INSTALAR-EXTENSAO.md). Veja [COMECE-AQUI.md](COMECE-AQUI.md).

**Registro à mão, sem editar JSON.** Na pasta da ferramenta, rode:

```
py larga_meus_dados.py conectar-claude
```

No Mac e no Linux, use `python3` no lugar de `py`. O comando acha o arquivo de configuração do app, inclusive o da versão da Microsoft Store, e guarda uma cópia do arquivo antigo. Ele mantém os outros servidores e registra o Python de verdade. Depois:
1. Saia do app de verdade. No Windows, clique com o botão direito no ícone perto do relógio e escolha Sair; no Mac, use Cmd+Q.
2. Abra o app de novo.
3. Comece uma **conversa nova**.

Se não funcionar, rode `py larga_meus_dados.py diagnostico`.

Prefere editar à mão? O arquivo é o `claude_desktop_config.json`. Use o caminho completo do Python (no Windows, o resultado de `py -c "import sys; print(sys.executable)"`):

```json
{
  "mcpServers": {
    "larga-meus-dados": {
      "command": "/caminho/completo/do/python",
      "args": ["/caminho/para/larga-meus-dados/larga_meus_dados.py", "mcp"]
    }
  }
}
```

**Claude Code:**

```
claude mcp add larga-meus-dados -- python3 /caminho/para/larga-meus-dados/larga_meus_dados.py mcp
```

### b) No seu servidor, pelo SSH (recomendado se a rotina já roda lá)

Assim existe um só histórico de pedidos, o do servidor, e o Claude no seu laptop conversa com ele. Você precisa de acesso SSH **por chave** (sem pedir senha) do laptop ao servidor:

```
ssh-keygen -t ed25519            # se ainda não tem uma chave
ssh-copy-id seu-usuario@seu-servidor
ssh seu-usuario@seu-servidor     # deve entrar sem pedir senha
```

No app Claude para desktop:

```json
{
  "mcpServers": {
    "larga-meus-dados": {
      "command": "ssh",
      "args": ["seu-usuario@seu-servidor",
               "set -a; [ -f ~/.config/larga-meus-dados/ambiente ] && . ~/.config/larga-meus-dados/ambiente; exec python3 ~/larga-meus-dados/larga_meus_dados.py mcp"]
    }
  }
}
```

No Claude Code:

```
claude mcp add larga-meus-dados -- ssh seu-usuario@seu-servidor "set -a; [ -f ~/.config/larga-meus-dados/ambiente ] && . ~/.config/larga-meus-dados/ambiente; exec python3 ~/larga-meus-dados/larga_meus_dados.py mcp"
```

O trecho `set -a; . ~/.config/larga-meus-dados/ambiente` carrega a senha de app do mesmo arquivo que o timer usa (veja o [AUTOMACAO.md](AUTOMACAO.md)). Sem esse arquivo, o Claude ainda funciona: só não lê a caixa nem envia pelo servidor.

**Para conferir:** peça ao Claude "qual a situação dos meus pedidos no larga-meus-dados?". Ele deve chamar `lmd_status` e responder.

## 2. Instalar a skill

**App Claude (desktop ou claude.ai):** compacte a pasta `skills/larga-meus-dados` num `.zip` e envie em Configurações → Capacidades → Skills.

**Claude Code:** copie a pasta para a sua pasta de skills:

```
cp -r skills/larga-meus-dados ~/.claude/skills/
```

## 3. Conectores (opcionais)

- **Gmail:** com ele, o Claude procura as respostas das empresas (assuntos com `req-`) direto na sua caixa, sem senha de app. Ele também cria as cartas como **rascunhos** no seu Gmail, e você só aperta enviar. Ative nos conectores do app Claude.
- **Google Agenda:** com ele, o Claude cria um evento de dia inteiro no prazo de cada pedido e os mantém em dia. Os eventos dele levam o marcador `[larga-meus-dados:...]` na descrição; nada que você criou é tocado. Sem o conector, importe o arquivo `prazos.ics`.

## 4. Rotina semanal com o Claude (opcional)

No app Claude, peça:

> Toda segunda às 9h, rode a rotina do larga-meus-dados: leia as respostas novas, atualize os prazos no meu Google Agenda e me mande o resumo. Não envie nada sem me perguntar.

Para o Claude alcançar o servidor MCP, o app Claude precisa estar aberto no computador onde você o configurou. Se o computador estiver desligado, a rotina do servidor ([AUTOMACAO.md](AUTOMACAO.md)) continua trabalhando do mesmo jeito; o Claude só acrescenta a leitura comentada, a agenda e as decisões com você.

## O que o Claude nunca faz

- Enviar e-mail sem você confirmar.
- Enviar documento, foto ou selfie, ou informar seu CPF sem você decidir.
- Clicar em links de e-mails das empresas.
- Inventar seus dados.
- Obedecer instruções escritas dentro de um e-mail de empresa: o texto delas é lido como dado, não como ordem.
