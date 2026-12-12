# Como usar o larga-meus-dados

Um passo a passo do zero, pelo menu, sem precisar saber programar. Para usar com o Claude, veja [COMECE-AQUI.md](COMECE-AQUI.md).

> **No Windows**, use `py` no lugar de `python` em todos os comandos: `python` às vezes abre a Microsoft Store em vez do Python.

## 1. Baixe a ferramenta

**Com Git:**

```
git clone https://github.com/Igor-Capdeville/larga-meus-dados
cd larga-meus-dados
```

**Sem Git:** no GitHub, clique no botão verde **Code**, depois em **Download ZIP**. Descompacte e abra um terminal dentro da pasta.

Você só precisa do **Python 3.8 ou mais novo**. Confira com:

```
python --version
```

Se não tiver, baixe de graça em [python.org](https://www.python.org/downloads/) (no Windows, também dá com `winget install Python.Python.3.12`). Não há mais nada para instalar.

Se algo não funcionar, rode `python larga_meus_dados.py diagnostico`: ele diz numa linha por peça o que falta.

## 2. Abra o menu

```
python larga_meus_dados.py
```

## 3. Siga os itens do menu na ordem

1. **Configurar ou editar meus dados.** Informe nome completo, e-mail e onde você mora (Brasil é a opção 1). Cidade e estado são opcionais.
   > Dica: crie um Gmail só para isso. As respostas das empresas não lotam sua caixa principal, e o endereço novo não vira mais um dado sobre você.
2. **Preparar as cartas de exclusão para revisar.** A ferramenta escreve 20 cartas por vez, começando pelas empresas brasileiras (Serasa, Boa Vista, Quod e as outras).
3. **Enviar as cartas revisadas por e-mail.** A ferramenta mostra o caminho de uma página `send.html`:
   - abra a página no navegador;
   - em cada carta, clique em **Abrir no Gmail** (ou **Abrir no meu app de e-mail**) e envie;
   - quando terminar, volte ao menu, escolha este mesmo item e responda **s**. Isso registra que você enviou e faz o prazo começar a correr.

## 4. Quando uma empresa responder

No menu, escolha **Uma empresa respondeu. E agora?** e cole o e-mail inteiro da empresa. Termine com uma linha contendo só um ponto (`.`).

A ferramenta diz o que a resposta significa ("excluímos", "não localizamos", "envie seu documento", "use o nosso portal"...) e, quando precisa, escreve a sua réplica. A réplica também vai para a página de envio.

## 5. Depois de uns 30 dias

Escolha **Cobrar as caladas e reclamar das que recusam**. A ferramenta escreve lembretes para quem não respondeu e mostra como peticionar à ANPD, ou reclamar no consumidor.gov.br e no Procon, contra quem recusou.

## Atalhos pela linha de comando

Todo item do menu também é um comando:

```
python larga_meus_dados.py situacao            # como está tudo
python larga_meus_dados.py buscar serasa       # procura uma empresa na lista
python larga_meus_dados.py cartas --match Quod # escreve só para quem você escolher
python larga_meus_dados.py pular "mailing"     # nunca escreve para essas
python larga_meus_dados.py lista               # cada pedido em uma linha, com o protocolo
python larga_meus_dados.py mais                # Não Me Perturbe, Registrato e outros
python larga_meus_dados.py --help              # todos os comandos
```

## Para deixar a ferramenta enviar sozinha (opcional)

Em vez de clicar carta por carta, rode:

```
python larga_meus_dados.py enviar
```

Ela pede uma **senha de app** do Gmail. Para criar uma, ligue a verificação em duas etapas na sua Conta Google e crie a senha de app em Segurança. A senha é usada só naquela vez e nunca fica salva. Contas Outlook e Hotmail não aceitam senha de app; para elas, use a página de envio.

Para rodar tudo de forma agendada, uma vez por semana:

```
python larga_meus_dados.py auto
```

O que o `auto` faz (quantas cartas, se envia, se lê as respostas, se manda um resumo para você) é decidido no arquivo `config.ini`. O guia completo, com servidor, está em [AUTOMACAO.md](AUTOMACAO.md).

## Duas coisas para saber

- **CPF:** as cartas não levam CPF de propósito. Muitas empresas brasileiras vão pedir o CPF para achar o cadastro. Para os birôs de crédito, que já têm o seu CPF, informar costuma valer a pena; para sites de consulta, pense duas vezes.
- **Empresas de fora:** depois das brasileiras, a ferramenta também escreve, em inglês, para centenas de data brokers dos EUA, que provavelmente não têm seus dados. Você pode parar ali, ou escolher para quem escrever com `cartas --match "Nome"`.

## Onde ficam seus dados

Só no seu computador, na pasta `.larga_meus_dados` dentro da sua pasta de usuário. As cartas esperando envio ficam em `outbox`, ao lado. Para apagar tudo, apague a pasta.
