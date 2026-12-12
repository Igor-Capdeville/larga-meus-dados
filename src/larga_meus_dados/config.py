"""O arquivo de configuração: como a ferramenta age quando ninguém está olhando.

Fica em config.ini, na mesma pasta do estado (~/.larga_meus_dados, ou LMD_HOME). Quem não cria o arquivo não perde
nada: cada opção tem um padrão, e é o mesmo comportamento de antes. A ordem de prioridade é sempre esta: uma opção na
linha de comando, depois uma variável de ambiente, depois o config.ini, depois o padrão.

A senha de app nunca fica aqui: só na variável de ambiente LMD_SMTP_PASS."""

import configparser
import os
import re
from pathlib import Path

from . import errors


NAME = 'config.ini'
YES, NO = ('sim', 's', 'yes', 'y', 'true', '1', 'verdadeiro'), ('nao', 'não', 'n', 'no', 'false', '0', 'falso')

TEMPLATE = '''# Configuração do larga-meus-dados
#
# Este arquivo diz como a ferramenta age, principalmente no "auto", que pode rodar agendado num servidor.
# Linhas que começam com # são comentários. Apague o # de uma opção para usá-la.
# Uma opção na linha de comando ou uma variável de ambiente vale mais que este arquivo.
#
# A senha de app do seu e-mail NÃO fica aqui. Defina a variável de ambiente LMD_SMTP_PASS
# (veja AUTOMACAO.md para o jeito seguro de fazer isso num servidor).

[voce]
# Os dados que vão nas cartas. Com nome e e-mail preenchidos aqui, o comando "configurar" não é necessário.
# nome = Seu Nome Completo
# email = voce@example.com
# Outros e-mails que as empresas podem ter, separados por vírgula:
# email2 =
# O primeiro e-mail é novo, criado só para estes pedidos? (sim/nao)
# so_para_pedidos = nao
# cidade = Brasília
# estado = DF
# pais = Brasil
# Onde você mora, para a lei que a carta cita: brazil, california, eu, uk, other... (padrão: brazil)
# lugar = brazil

[rotina]
# Quantas cartas novas cada execução do "auto" escreve.
# cartas_novas_por_rodada = 20
# Enviar sozinho pela sua caixa de e-mail (precisa de LMD_SMTP_PASS)? (sim/nao)
# enviar_automaticamente = nao
# Ler as respostas das empresas na sua caixa (precisa de LMD_SMTP_PASS)? (sim/nao)
# ler_respostas = nao

[empresas]
# brasil = só empresas brasileiras; todas = inclui os data brokers dos EUA e de outros países.
# alcance = todas
# Escrever também para quem vende contatos profissionais (nome, cargo, e-mail do trabalho)? (sim/nao)
# vendedores_de_contatos_profissionais = nao
# Nunca escrever para empresas cujo nome contém estas palavras, separadas por vírgula:
# pular =

[email]
# Só para provedores que a ferramenta não conhece (Gmail, Yahoo e iCloud ela já conhece).
# servidor_smtp = smtp.seuprovedor.com.br
# porta_smtp = 587
# servidor_imap = imap.seuprovedor.com.br
# usuario = voce@example.com
# Pastas onde as respostas chegam, separadas por vírgula:
# pastas_para_ler = INBOX

[resumo]
# Depois de cada "auto", mandar um resumo para o seu próprio e-mail (precisa de LMD_SMTP_PASS)? (sim/nao)
# enviar_por_email = nao
# Para onde mandar (padrão: o seu e-mail):
# para =

[calendario]
# Manter um arquivo prazos.ics com o prazo de resposta de cada empresa, para abrir em qualquer calendário? (sim/nao)
# gerar_arquivo_ics = nao
'''


def home():
    return Path(os.environ.get('LMD_HOME') or Path.home() / '.larga_meus_dados')


def path():
    return home() / NAME


def read():
    """O config como está no disco agora. Sem arquivo, um config vazio: tudo no padrão."""
    parser = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=('#', ';'))
    file = path()
    if file.exists():
        try:
            parser.read(file, encoding='utf-8')
        except configparser.Error as problem:
            raise errors.Oops('O arquivo de configuração ' + str(file) + ' tem um erro: ' + str(problem).splitlines()[0])
    return parser


# Seus dados e o alcance também podem vir de variáveis de ambiente, e então valem mais que o config.ini. É assim que
# a extensão do app Claude passa o que a pessoa digitou no formulário dela.
FROM_ENVIRONMENT = {('voce', 'nome'): 'LMD_NOME', ('voce', 'email'): 'LMD_EMAIL', ('voce', 'cidade'): 'LMD_CIDADE', ('voce', 'estado'): 'LMD_ESTADO',
                    ('empresas', 'alcance'): 'LMD_ALCANCE'}


def from_environment(section, key):
    value = os.environ.get(FROM_ENVIRONMENT.get((section, key), ''), '').strip()
    return '' if value.startswith('${') else value  # um campo opcional que o app deixou sem substituir é um campo vazio


def text(section, key, default=''):
    value = from_environment(section, key) or read().get(section, key, fallback='')
    return value.strip() if value and value.strip() else default


def flag(section, key, default=False):
    value = text(section, key).lower()
    if not value:
        return default
    if value in YES:
        return True
    if value in NO:
        return False
    raise errors.Oops('No arquivo de configuração, [' + section + '] ' + key + ' precisa ser sim ou nao, e está "' + value + '".')


def number(section, key, default):
    value = text(section, key)
    if not value:
        return default
    if not value.isdigit() or not 0 < int(value) <= 1000:
        raise errors.Oops('No arquivo de configuração, [' + section + '] ' + key + ' precisa ser um número entre 1 e 1000, e está "' + value + '".')
    return int(value)


def words(section, key):
    return [word.strip() for word in text(section, key).split(',') if word.strip()]


def create():
    """Escreve o modelo comentado, se ainda não existir. Nunca sobrescreve o arquivo de alguém."""
    file = path()
    if file.exists():
        return file, False
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(TEMPLATE, encoding='utf-8')
    return file, True


def set_values(values):
    """Grava opções no config.ini sem perder os comentários: a linha da opção (comentada ou não) passa a ter o valor
    novo. values: {(seção, opção): texto}. Um texto vazio deixa a opção como está."""
    create()
    file = path()
    lines = file.read_text(encoding='utf-8').splitlines()
    for (section, key), value in values.items():
        value = ' '.join(str(value).split())
        if not value:
            continue
        if any(mark in value for mark in ('#', ';')):
            raise errors.Oops('O valor de ' + key + ' não pode ter # nem ;.')
        start = next((n for n, line in enumerate(lines) if line.strip() == '[' + section + ']'), None)
        if start is None:
            lines += ['', '[' + section + ']', key + ' = ' + value]
            continue
        end = next((n for n in range(start + 1, len(lines)) if lines[n].strip().startswith('[')), len(lines))
        option = re.compile(r'^\s*#?\s*' + re.escape(key) + r'\s*=')
        spot = next((n for n in range(start + 1, end) if option.match(lines[n])), None)
        if spot is None:
            lines.insert(start + 1, key + ' = ' + value)
        else:
            lines[spot] = key + ' = ' + value
    file.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return file


# As opções de e-mail viram as variáveis de ambiente que a ferramenta já lia, sem passar por cima das que já existem.
ENVIRONMENT = {('email', 'servidor_smtp'): 'LMD_SMTP_HOST', ('email', 'porta_smtp'): 'LMD_SMTP_PORT', ('email', 'servidor_imap'): 'LMD_IMAP_HOST',
               ('email', 'usuario'): 'LMD_SMTP_USER', ('email', 'pastas_para_ler'): 'LMD_IMAP_FOLDERS'}


def apply(state):
    """Põe o config em prática sobre o estado: os seus dados, as empresas a pular, os vendedores de contatos
    profissionais e as opções de e-mail. Sem config.ini, não muda nada."""
    if not path().exists() and not any(from_environment(*option) for option in FROM_ENVIRONMENT):
        return state
    from . import person, roster, tracker  # aqui dentro: estes módulos usam o estado, que usa este
    for (section, key), variable in ENVIRONMENT.items():
        if text(section, key) and not os.environ.get(variable):
            os.environ[variable] = text(section, key)
    name, email = text('voce', 'nome'), text('voce', 'email')
    if name or email:
        if not (name and email):
            raise errors.Oops('No arquivo de configuração, [voce] precisa de nome e email juntos.')
        old = dict(state.get('profile') or {})
        try:
            person.set_profile(state, name, email, text('voce', 'cidade'), text('voce', 'estado'), text('voce', 'pais'), text('voce', 'lugar', 'brazil'),
                               text('voce', 'email2'), flag('voce', 'so_para_pedidos'), old.get('alias_domain', ''))
        except errors.Oops as problem:
            raise errors.Oops('No arquivo de configuração, [voce]: ' + str(problem))
        if state['profile'] != old and old:
            tracker.redraft(state)
    business = text('empresas', 'vendedores_de_contatos_profissionais')
    if business:
        wanted = flag('empresas', 'vendedores_de_contatos_profissionais')
        if bool(state.get('business')) != wanted:
            roster.business(state, wanted)
    if state.get('brokers'):
        for word in words('empresas', 'pular'):
            roster.skip_brokers(state, word)
    return state


def only_home_country():
    value = text('empresas', 'alcance', 'todas').lower()
    value = 'brasil' if value in YES else 'todas' if value in NO else value  # a extensão manda verdadeiro ou falso
    if value not in ('brasil', 'todas'):
        raise errors.Oops('No arquivo de configuração, [empresas] alcance precisa ser brasil ou todas, e está "' + value + '".')
    return value == 'brasil'
