"""larga-meus-dados: a edição brasileira do f*ck_data_brokers.

Data brokers juntam seu nome, CPF, endereço e hábitos sem pedir, vendem para estranhos e se fazem de confusos quando
você reclama. Esta ferramenta faz eles apagarem você, com base na LGPD.

Sem dependências. Tudo fica no seu computador.

    larga-meus-dados          modo manual: um menu, sem IA
    larga-meus-dados mcp      deixa sua IA conduzir pelo MCP
    larga-meus-dados auto     a rotina inteira de uma vez; agende
    larga-meus-dados --help   todos os comandos

Baixando o repositório, `python larga_meus_dados.py` roda a mesma coisa.

How the code is laid out, from the bottom up:
  errors, clock, laws, addresses    plain building blocks
  storage, person, templates        your state file, your details, the letter text
  registry                          the broker list, from registries and reviewed reports
  outbound, records, pages          sending, each request's record, the send and forms pages
  formcheck, roster, replies        reading forms, your copy of the list, reading replies
  inbound, tracker                  reading your mailbox, each request from draft to done
  browser, persona                  driving a browser on your computer, and the made-up people it reads as
  mcp_server, commands, menu, cli   the ways in: an AI, a menu, the command line
  prompts                           the console
"""

VERSION = '1.0.0'
__version__ = VERSION


def main(argv=None):
    """The command line. Kept here so `larga_meus_dados:main`, the entry point of every release before the package
    was split up, still works for packagers and scripts that name it."""
    from .cli import main as run
    return run(argv)
