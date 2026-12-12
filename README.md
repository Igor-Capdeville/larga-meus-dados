# larga-meus-dados

[![Testes](https://github.com/Igor-Capdeville/larga-meus-dados/actions/workflows/tests.yml/badge.svg)](https://github.com/Igor-Capdeville/larga-meus-dados/actions/workflows/tests.yml)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-blue)](LICENSE)

> **Gratuito e de código aberto, para qualquer pessoa usar. Ao usar, você aceita a [política](policy.md):** você envia as cartas e é responsável por elas. Quem faz esta ferramenta não é responsável pelo uso que outras pessoas fazem dela.

**Faça os data brokers apagarem você, com base na LGPD.**

Serasa, Boa Vista, Quod, sites de "consulta de CPF", vendedores de mailing: empresas que você nunca autorizou juntam seu nome, CPF, endereço, telefone, parentes e histórico, e vendem tudo para quem pagar. A LGPD (Lei nº 13.709/2018) dá a você o direito de pedir a eliminação desses dados e de se opor ao uso deles. Esta ferramenta faz o trabalho chato:

1. Escreve para cada empresa uma requisição de titular **em português**, citando o art. 18 da LGPD, endereçada ao Encarregado (DPO).
2. Envia pela sua própria caixa de e-mail gratuita, ou deixa tudo pronto para você enviar com um clique.
3. Lê as respostas (em português ou inglês), diz qual é a desculpa e escreve a sua réplica.
4. Cobra quem fica calado e, para quem recusa, diz como peticionar à ANPD e reclamar no consumidor.gov.br ou no Procon.

Um arquivo Python. Nenhuma dependência. Roda no seu computador, e seus dados ficam no seu computador.

Esta é a **edição brasileira** do projeto [f*ck_data_brokers](https://github.com/gary23w/f-ck_data_brokers), de código aberto sob licença MIT. Tudo o que o original faz continua aqui; esta versão acrescenta a interface em português, cartas em português para empresas brasileiras, uma lista de empresas brasileiras e os canais oficiais do Brasil.

## O que você precisa

- Python 3.8 ou mais novo. Confira com `python --version` (no Windows, `py --version`). Se não tiver, baixe de graça em [python.org](https://www.python.org/downloads/).
- Um e-mail. Um gratuito serve. (Melhor ainda: crie um só para isso.)

Só isso. Sem conta, sem assinatura, sem IA obrigatória.

## Como usar

> **Primeira vez?** Comece por [COMECE-AQUI.md](COMECE-AQUI.md): a extensão do app Claude se instala arrastando um arquivo para o app. O passo a passo sem IA está em [COMO-USAR.md](COMO-USAR.md).
>
> No Windows, use `py` no lugar de `python` nos comandos abaixo: `python` às vezes abre a Microsoft Store.

Baixe o ZIP (botão verde **Code**, depois **Download ZIP**), descompacte, abra um terminal nessa pasta e rode:

```
python larga_meus_dados.py
```

Aparece um menu. Siga a ordem:

1. **Configurar ou editar meus dados.** Nome completo, e-mail e onde você mora (Brasil é a opção 1). Cidade e estado são opcionais.
2. **Ver as empresas por região.** Escolha "Brasil" para ver as empresas brasileiras da lista.
3. **Preparar as cartas de exclusão.** Ela escreve 20 por vez, começando pelas empresas brasileiras.
4. **Enviar as cartas.** Veja abaixo.
5. Quando uma empresa responder, escolha **Uma empresa respondeu. E agora?** e cole a resposta.
6. De vez em quando, escolha **Cobrar as caladas**. Elas vão ficar caladas. Contam com a sua desistência.

Cada item do menu também é um comando, com nome em português (o nome em inglês do projeto original continua valendo):

| Comando | O que faz |
|---|---|
| `configurar` | seus dados |
| `empresas` | baixa a lista de empresas |
| `buscar "serasa"` | procura uma empresa na lista |
| `cartas` | escreve as cartas (`--match` para só algumas) |
| `enviar` | envia pela sua caixa de e-mail |
| `enviados todos` | registra que você enviou pela página de envio |
| `resposta` | lê a resposta de uma empresa |
| `cobrar` | lembretes e onde reclamar |
| `formularios` | empresas que só aceitam formulário |
| `semdoc REF` | o formulário exigiu documento: seguir sem ele |
| `lista` | cada pedido em uma linha, com o protocolo da empresa |
| `situacao` | como está tudo |
| `mais` | passos oficiais gratuitos além dos data brokers |
| `auto` | a rotina inteira; dá para agendar |
| `configurar-automacao` | cria o `config.ini`, que decide como o `auto` age |

Veja todos com `python larga_meus_dados.py --help`.

## As empresas brasileiras na lista

O Brasil não tem um registro oficial de data brokers (os EUA têm, e é de lá que vem a maior parte da lista original). Por isso, a lista brasileira é feita à mão: cada endereço abaixo foi lido na página da própria empresa, com o link de evidência salvo em `src/larga_meus_dados/data/more_brokers.json`.

| Empresa | O que é | Canal de pedido |
|---|---|---|
| Serasa Experian | birô de crédito | e-mail do Encarregado |
| Equifax BoaVista | birô de crédito | e-mail do Encarregado |
| Quod | birô de crédito | e-mail do Encarregado |
| TransUnion Brasil | birô de crédito | e-mail do Encarregado |
| SPC Brasil | birô de crédito | formulário (portal LGPD) |
| BigDataCorp | dados de pessoas para empresas | e-mail do Encarregado |
| Assertiva | localização de pessoas | e-mail do Encarregado |
| Nova Vida TI | dados de pessoas para empresas | e-mail do Encarregado |
| Procob | consultas para crédito e cobrança | e-mail do Encarregado |
| Direct Data | dados de pessoas para empresas | e-mail do Encarregado |
| Neoway | dados de pessoas para empresas | formulário (OneTrust) |
| Data Mailing | venda de mailing | e-mail do Encarregado |
| Ramper | prospecção comercial | e-mail do Encarregado |
| Contatus | venda de mailing | formulário |
| Konsulte | consulta de CPF | e-mail do Encarregado |
| Consultagora | consulta de CPF | e-mail de suporte |
| Consultaai | consulta de CPF | formulário de bloqueio |
| BuscaPrime | consulta de CPF | e-mail de suporte |

Para os **birôs de crédito**, a carta também pede o cancelamento do **Cadastro Positivo** (Lei nº 12.414/2011, art. 5º, I). Atenção: sair do Cadastro Positivo pode reduzir as ofertas de crédito que você recebe.

**Conhece outra empresa?** Abra uma issue com o nome, o e-mail ou a página de privacidade, e um link mostrando que ela vende, aluga ou compartilha dados pessoais. Nada entra na lista por palpite.

## Enviar as cartas, de graça

**A página de envio (nenhuma configuração).** Depois de escrever as cartas, a ferramenta gera uma página `send.html`. Abra no navegador. Cada carta tem um botão que abre o seu e-mail com tudo preenchido, e outro que abre direto no Gmail. Clique em enviar. Próxima. Quando terminar, rode `python larga_meus_dados.py enviados todos` para o prazo começar a correr.

**Deixar a ferramenta enviar.** Rode `python larga_meus_dados.py enviar`. Ela envia pela sua própria caixa e já conhece Gmail, Yahoo e iCloud. Ela pede uma *senha de app*, que você cria nas configurações de segurança da sua conta depois de ligar a verificação em duas etapas. A senha é usada uma vez e nunca é salva. (Outlook e Hotmail não aceitam senha de app; use a página de envio.)

## Agendar

> **Quer deixar rodando num servidor, com resumo semanal por e-mail?** Veja [AUTOMACAO.md](AUTOMACAO.md): o arquivo `config.ini` decide o que a rotina faz.

Um comando faz tudo o que não precisa de decisão sua:

```
python larga_meus_dados.py auto
```

Ele atualiza a lista, escreve as próximas 20 cartas, escreve lembretes para quem está atrasado e refaz a página de envio. Pode rodar quantas vezes quiser; nunca escreve duas vezes para a mesma empresa. Com `--send` ele também envia, usando a senha de app da variável `LMD_SMTP_PASS`. Com `--inbox` ele lê as respostas da sua caixa (só lê; nada é apagado nem marcado como lido).

No Linux ou macOS, uma linha no crontab:

```
0 9 * * 1  python3 /caminho/para/larga_meus_dados.py auto
```

No Windows, crie uma tarefa semanal no Agendador de Tarefas com o mesmo comando.

## Quando a empresa diz "use nosso formulário"

Rode `python larga_meus_dados.py formularios`. Você recebe uma página com o link do formulário de cada empresa e botões para copiar exatamente o que colar. Você preenche, resolve o CAPTCHA e envia. Depois avise: `python larga_meus_dados.py enviados req-1a2b3c4d`.

Antes de abrir um formulário, `python larga_meus_dados.py verform req-1a2b3c4d` lê o formulário e diz o que ele vai pedir: o que é obrigatório, o que dá para deixar em branco e se ele exige algo que sua carta não deu, como CPF, telefone, endereço ou documento.

Se o formulário exigir foto do seu documento, feche a aba e rode:

```
python larga_meus_dados.py semdoc req-1a2b3c4d
```

O pedido continua por escrito, sem o formulário.

## O que as desculpas significam

| Eles dizem | Quer dizer | A ferramenta |
|---|---|---|
| "Seus dados foram excluídos" | Dizem que está feito | Encerra o pedido |
| "Não localizamos registros" | Não têm nada sobre você | Encerra o pedido |
| "Recebemos sua solicitação, protocolo..." | Um robô disse oi | Guarda o protocolo e deixa o prazo correr |
| "Envie cópia do RG/CNH" | Quem vende dados quer mais dados | Escreve uma recusa |
| "Informe seu CPF e data de nascimento" | Mais dados antes de apagar os dados | Escreve uma resposta pedindo o mínimo |
| "Acesse nosso portal do titular" | Preferem um CAPTCHA a uma carta | Coloca na sua página de formulários |
| "Mantemos com base na proteção ao crédito" | Recusaram | Responde uma vez, depois manda o aviso final |

Uma empresa que recusa duas vezes recebe um aviso final com sete dias para agir. Depois disso, a ferramenta diz como peticionar à ANPD.

## Perguntas

### E o CPF? As empresas brasileiras sempre pedem.

As cartas não levam CPF, data de nascimento, endereço nem documento: só nome, e-mail e, se você quiser, cidade e estado. É de propósito. Muitas empresas brasileiras localizam o cadastro pelo CPF e vão pedi-lo. A ferramenta reconhece esse pedido e escreve uma resposta pedindo que eles digam qual dado, um só, é estritamente necessário. Se você decidir informar o CPF a um birô que já tem o seu CPF, é uma escolha razoável; para um site de consulta que talvez nem tenha você, pense duas vezes.

### Vou entregar meus dados a empresas que nunca ouviram falar de mim?

Às vezes, sim. Um pedido de exclusão precisa dizer quem você é, senão a empresa não encontra você. A carta leva o mínimo e diz à empresa para usar os dados só para atender o pedido (a LGPD exige isso: art. 6º, I e III, finalidade e necessidade). Você escolhe para quem escrever:

```
python larga_meus_dados.py buscar "consulta"
python larga_meus_dados.py cartas --match "Serasa"
python larga_meus_dados.py pular "mailing"
```

### Isso me apaga de verdade?

Faz o pedido direito, acompanha, cobra e escala. Se a empresa apagou mesmo, você precisa confiar na palavra dela, e a ferramenta diz isso: ela mostra "dizem que apagaram", não "apagado".

### E as empresas de fora?

A lista original tem mais de 700 data brokers registrados nos EUA. Eles recebem a carta em inglês, citando a LGPD (que vale para quem trata dados de pessoas no Brasil, art. 3º). A maioria provavelmente não tem dados de quem mora no Brasil; por isso as empresas brasileiras vêm primeiro.

## Mais coisas que você pode fazer de graça

O comando `mais` mostra, para quem mora no Brasil:

- **Não Me Perturbe** ([naomeperturbe.com.br](https://www.naomeperturbe.com.br)): bloqueia telemarketing de operadoras e de bancos de consignado.
- **Cadastro Positivo**: você pode pedir o cancelamento em cada birô.
- **Registrato**, do Banco Central: mostra empréstimos, contas e chaves Pix no seu CPF, de graça com conta gov.br. É o jeito mais rápido de descobrir fraude.
- **consumidor.gov.br** e **Procon**: para reclamar de quem ignorou ou recusou.

## Usar com a sua IA

> **Com o Claude:** a extensão (`.mcpb`, na [última versão](https://github.com/Igor-Capdeville/larga-meus-dados/releases/latest)) se instala arrastando o arquivo para o app ([INSTALAR-EXTENSAO.md](INSTALAR-EXTENSAO.md)). O comando `conectar-claude` registra a ferramenta à mão. A conexão pelo SSH até o seu servidor, a skill pronta e a agenda de prazos estão em [USAR-COM-CLAUDE.md](USAR-COM-CLAUDE.md).

A ferramenta também é um servidor MCP. Em outro app de IA, adicione isto às configurações de MCP, com o caminho real do arquivo:

```json
{
  "mcpServers": {
    "larga_meus_dados": {
      "command": "python",
      "args": ["/caminho/para/larga_meus_dados.py", "mcp"]
    }
  }
}
```

Depois diga: *"Use o larga_meus_dados para me tirar dos data brokers."* A IA é orientada a falar em português, a perguntar antes de enviar qualquer coisa, a nunca inventar seus dados, nunca enviar documento e nunca clicar em links das empresas.

## Onde ficam seus dados

Em um arquivo, `state.json`, numa pasta `.larga_meus_dados` dentro da sua pasta pessoal. As cartas esperando envio ficam em `outbox`, ao lado. Nada é enviado a lugar nenhum além das empresas para quem você escreve. Apague a pasta e tudo some. Para guardar em outro lugar, defina a variável `LMD_HOME`.

## Persona: ruído para os rastreadores

Apagar é metade. A outra metade é alimentar os rastreadores com lixo. Escolha uma persona e um navegador no seu computador lê, por alguns minutos, os sites favoritos de uma pessoa inventada, num perfil separado (seu navegador de todo dia nunca é tocado):

```
python larga_meus_dados.py persona
python larga_meus_dados.py persona run tractor
```

Precisa do Chrome, Edge, Brave ou Chromium. Não clica, não digita, não faz login, e respeita o robots.txt de cada site. Não muda nenhum cadastro; é só ruído.

## Contribuir

O que mais ajuda:

- **Uma empresa brasileira que falta na lista**, com evidência (veja acima).
- **Respostas reais de empresas** que a ferramenta leu errado. Use `ensinar TIPO "algumas palavras"` e depois `compartilhar`, e publique o resultado numa issue (sem nenhum dado pessoal).
- **Correções nas cartas**, citando o texto da lei.

Todo push e pull request roda os testes no Linux, Windows e macOS, incluindo uma checagem que impede vazar caminho de computador, e-mail real, telefone ou chave.

## Testes

```
python -m unittest
```

Usam pessoas e empresas inventadas. Nada é enviado e nada é baixado.

## Licença e créditos

MIT. Pegue, mude, compartilhe. Mantenha o arquivo [LICENSE](LICENSE), que leva o aviso de copyright do projeto original.

Baseado no [f*ck_data_brokers](https://github.com/gary23w/f-ck_data_brokers) e seus colaboradores. As listas de data brokers dos EUA são registros públicos dos estados da Califórnia, Oregon e Texas e não estão cobertas por esta licença.

## Política

**Ao usar esta ferramenta você aceita a [política](policy.md). Leia.** Em resumo:

- É gratuita, de código aberto, e vem sem garantia de nenhum tipo.
- Não é aconselhamento jurídico.
- Você envia as cartas, em seu nome, da sua caixa de e-mail. Só você é responsável por elas.
- Quem faz esta ferramenta nunca vê seus dados, suas cartas, suas senhas ou as respostas que você recebe.
