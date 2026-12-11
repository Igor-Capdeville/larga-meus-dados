# Automação: deixar o larga-meus-dados rodando sozinho

Este guia mostra como fazer a ferramenta trabalhar sem você: escrever as cartas novas, enviar, ler as respostas, cobrar quem atrasou e mandar um resumo para o seu e-mail, toda semana, num servidor ou no seu próprio computador.

Se é a sua primeira vez, comece pelo [COMO-USAR.md](COMO-USAR.md) e faça a primeira rodada à mão, para ver as cartas antes de automatizar.

## 1. O arquivo de configuração

Tudo o que a rotina faz é decidido num arquivo `config.ini`. Para criá-lo, já com cada opção explicada:

```
python larga_meus_dados.py configurar-automacao
```

Ele fica em `~/.larga_meus_dados/config.ini` (ou na pasta da variável `LMD_HOME`). Abra num editor de texto e tire o `#` da frente das opções que quiser usar. Um exemplo completo para rodar num servidor:

```ini
[voce]
nome = Seu Nome Completo
email = voce@example.com      # o seu e-mail, de preferência um criado só para isso
cidade = Brasília
estado = DF
lugar = brazil

[rotina]
cartas_novas_por_rodada = 20
enviar_automaticamente = sim
ler_respostas = sim

[empresas]
alcance = brasil
pular = mailing

[resumo]
enviar_por_email = sim

[calendario]
gerar_arquivo_ics = sim
```

| Seção | O que controla |
|---|---|
| `[voce]` | Os dados que vão nas cartas. Com nome e e-mail aqui, o comando `configurar` não é necessário. |
| `[rotina]` | Quantas cartas por rodada, e se o `auto` envia e lê as respostas sozinho. |
| `[empresas]` | `alcance = brasil` escreve só para empresas brasileiras; `todas` inclui os data brokers dos EUA. `pular` lista palavras de nomes para nunca escrever. |
| `[email]` | Servidores de e-mail, só para provedores que a ferramenta não conhece (Gmail, Yahoo e iCloud ela já conhece). |
| `[resumo]` | Manda, depois de cada `auto`, um resumo para o seu próprio e-mail. |
| `[calendario]` | Mantém `outbox/prazos.ics` com o prazo de resposta de cada empresa, para importar em qualquer calendário. |

**Quem vale mais:** uma opção na linha de comando, depois uma variável de ambiente, depois o `config.ini`, depois o padrão. Por exemplo, `auto --limit 5` escreve 5 cartas mesmo que o config diga 20.

## 2. A senha de app (nunca no config)

Para enviar e ler e-mails sozinha, a ferramenta precisa de uma **senha de app** do seu e-mail. Ela **nunca** fica no `config.ini`; vai só na variável de ambiente `LMD_SMTP_PASS`.

No Gmail:
1. Ligue a **verificação em duas etapas** na sua Conta Google (Segurança).
2. Em Segurança, crie uma **senha de app**. São 16 letras.
3. Ative o acesso **IMAP** nas configurações do Gmail (Encaminhamento e POP/IMAP), para a ferramenta ler as respostas.

Contas Outlook e Hotmail não aceitam senha de app; para elas, use a página de envio.

## 3. No servidor Linux (recomendado: systemd)

Os comandos abaixo supõem que o repositório está na pasta `larga-meus-dados` dentro da sua pasta de usuário (`~/larga-meus-dados`). Troque pelo caminho real.

**a) A senha, num arquivo que só o seu usuário lê.** O systemd carrega esse arquivo como variável de ambiente; a ferramenta continua lendo só `LMD_SMTP_PASS`.

```
mkdir -p ~/.config/larga-meus-dados
printf 'LMD_SMTP_PASS=suasenhadeapp\n' > ~/.config/larga-meus-dados/ambiente
chmod 600 ~/.config/larga-meus-dados/ambiente
```

**b) O serviço**, em `~/.config/systemd/user/larga-meus-dados.service`:

```ini
[Unit]
Description=larga-meus-dados: rotina semanal

[Service]
Type=oneshot
EnvironmentFile=%h/.config/larga-meus-dados/ambiente
WorkingDirectory=%h/larga-meus-dados
ExecStart=/usr/bin/python3 %h/larga-meus-dados/larga_meus_dados.py auto
```

**c) O timer**, em `~/.config/systemd/user/larga-meus-dados.timer` (toda segunda às 9h; se o servidor estava desligado, roda quando ligar):

```ini
[Unit]
Description=larga-meus-dados toda semana

[Timer]
OnCalendar=Mon *-*-* 09:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

**d) Ligar:**

```
systemctl --user daemon-reload
systemctl --user enable --now larga-meus-dados.timer
loginctl enable-linger "$USER"     # roda mesmo sem você estar logado
```

**Conferir:**

```
systemctl --user list-timers larga-meus-dados.timer   # próxima execução
systemctl --user start larga-meus-dados.service       # roda agora, para testar
journalctl --user -u larga-meus-dados.service -n 50   # o que aconteceu
```

### Alternativa: cron

```
crontab -e
```

e acrescente (toda segunda às 9h):

```
0 9 * * 1  . $HOME/.config/larga-meus-dados/ambiente && export LMD_SMTP_PASS && /usr/bin/python3 $HOME/larga-meus-dados/larga_meus_dados.py auto >> $HOME/.larga_meus_dados/auto.log 2>&1
```

## 4. No Windows

1. Defina a senha como variável de ambiente do seu usuário (no PowerShell; depois feche e abra o terminal):
   ```
   [Environment]::SetEnvironmentVariable("LMD_SMTP_PASS", "suasenhadeapp", "User")
   ```
2. Abra o **Agendador de Tarefas** → **Criar Tarefa Básica** → semanal.
3. Em **Ação**, escolha **Iniciar um programa**:
   - Programa: `python`
   - Argumentos: `larga_meus_dados.py auto`
   - Iniciar em: a pasta do repositório.

## 5. O que chega para você

- **Resumo por e-mail** (com `[resumo] enviar_por_email = sim`): as respostas novas e o que cada uma quer dizer, quantas cartas e lembretes saíram, o que espera você (formulários, reclamações) e quem já passou do prazo.
- **Calendário** (com `[calendario] gerar_arquivo_ics = sim`): o arquivo `~/.larga_meus_dados/outbox/prazos.ics`. Importe no Google Agenda, no Outlook ou no Apple Calendar. Cada pedido mantém o mesmo identificador, então importar de novo atualiza os eventos em vez de duplicar.
- **O que a automação não faz por você:** preencher formulários com CAPTCHA, decidir se informa o CPF e reclamar na ANPD. Essas aparecem no resumo como "esperando você".

## 6. Atualizar

```
cd ~/larga-meus-dados && git pull
```

Seus dados, o `config.ini` e o histórico de pedidos ficam em `~/.larga_meus_dados` e não são tocados pela atualização.
