"""The command line: every command, its options, and the entry point."""

import argparse
import sys

from . import commands, errors, mcp_server, menu, prompts, registry, replies, roster, storage, tracker


# Cada comando: o nome, o que faz e o que recebe. O nome em inglês continua valendo; o apelido em português também.
COMMANDS = [
    ('setup', 'diga quem você é', []), ('brokers', 'baixar a lista de data brokers', []),
    ('add', 'adicionar uma empresa à mão', [('name', {}), ('email', {}), ('website', dict(nargs='?', default=''))]),
    ('letters', 'escrever as cartas de exclusão como rascunhos', [('--limit', dict(type=int, default=20)), ('--match', dict(default='', help='só empresas cujo nome contém este texto')), ('--everything', dict(action='store_true', help='para uma plataforma indicada com --match: pedir tudo, inclusive a sua conta'))]),
    ('apps', 'redes sociais, lojas e big techs: as páginas delas e como escrever para uma', [('text', dict(nargs='?', default=''))]),
    ('find', 'procurar uma empresa na lista pelo nome', [('text', dict(nargs='?', default=''))]),
    ('list', 'cada pedido em uma linha, com o número de protocolo da empresa', [('text', dict(nargs='?', default='', help='só empresas cujo nome contém este texto')), ('--page', dict(type=int, default=1)),
                                                                              ('--hide', dict(action='store_true', help='omitir as empresas e os números, para compartilhar a lista')),
                                                                              ('--theirs', dict(nargs=2, metavar=('REF', 'NUMERO'), help='anotar à mão o protocolo que a empresa deu a um pedido'))]),
    ('skip', 'nunca escrever para empresas cujo nome contém este texto; com uma referência req-..., deixar de fora a empresa de uma primeira carta não enviada, ou pôr de lado o que espera envio nesse pedido (REF:ROTULO para um de vários)', [('text', {}), ('--undo', dict(action='store_true', help='voltar a incluir'))]),
    ('business', 'empresas que vendem contatos profissionais: desligado até você ligar', [('switch', dict(nargs='?', default='', choices=['', 'on', 'off', 'sim', 'nao']))]),
    ('noid', 'um formulário exigiu seu documento: seguir com o pedido sem ele', [('ref', {})]),
    ('checkform', 'ler o formulário de uma empresa e dizer o que ele vai pedir de você, antes de preencher', [('ref', {}), ('url', dict(nargs='?', default='', help='outra página do formulário, se a registrada estiver errada'))]),
    ('send', 'enviar os rascunhos da sua própria caixa de e-mail', [('--limit', dict(type=int, default=20))]),
    ('forms', 'empresas sem e-mail: o formulário e seus dados, prontos para colar', [('--limit', dict(type=int, default=10)), ('--match', dict(default='', help='só empresas cujo nome contém este texto'))]),
    ('update-list', '(mantenedores) gravar o brokers.json que acompanha a ferramenta', [('file', dict(nargs='?', default=str(registry.BUNDLED_LIST))), ('--from', dict(dest='files', action='append', default=[], metavar='CHAVE=ARQUIVO', help='um arquivo de registro baixado à mão, por exemplo or=oregon.csv'))]),
    ('sent', 'registrar que você mesmo enviou os rascunhos', [('refs', dict(nargs='+', help='referências, ou "all"/"todos"; REF:ROTULO quando vários e-mails esperam por um pedido'))]),
    ('reply', 'ler a resposta de uma empresa e receber a sua resposta pronta', [('ref', dict(nargs='?', help='a referência req-...; pode omitir se a resposta já a contém')), ('file', dict(nargs='?', help='arquivo com o texto da resposta; senão, cole'))]),
    ('chase', 'lembretes e onde reclamar', []), ('share', 'mostrar o que você ensinou, sem nada sobre você, para publicar como issue', []),
    ('teach', 'ela leu errado uma resposta: diga o que algumas palavras queriam dizer, e ela lê a próxima sozinha', [('kind', {}), ('phrase', {})]),
    ('auto', 'a rotina inteira em um comando; agende (veja config.ini)', [('--limit', dict(type=int, default=None, help='quantas cartas novas por vez (padrão: config.ini, ou 20)')), ('--send', dict(action='store_true', help='também enviar, com a senha de app em LMD_SMTP_PASS')), ('--inbox', dict(action='store_true', help='também ler as respostas na sua caixa, com a mesma senha de app'))]),
    ('inbox', 'ler as respostas das empresas direto da sua caixa de e-mail; só lê', []),
    ('persona', 'ser outra pessoa para os rastreadores: um navegador aqui visita os sites favoritos de uma pessoa inventada', [('action', dict(nargs='?', default='list', choices=['list', 'show', 'run', 'add', 'remove', 'template', 'status'])), ('name', dict(nargs='?', default='', help='uma persona, ou para "add" o arquivo a importar')), ('--minutes', dict(type=int, default=5, help='quanto dura uma sessão (padrão 5)')), ('--show', dict(action='store_true', help='deixar a janela do navegador na tela'))]),
    ('update', 'qual é esta versão e como obter uma mais nova; não muda nada sozinha', []),
    ('doctor', 'conferir cada peça (Python, config, app Claude, pedidos) e dizer o que falta; só lê', []),
    ('connect-claude', 'ligar a ferramenta ao app Claude para desktop: acha o arquivo de configuração certo e registra o servidor MCP', [('--undo', dict(action='store_true', help='tirar o registro'))]),
    ('config', 'criar o config.ini respondendo a perguntas (sem perguntas: só o modelo comentado)', [('--no-questions', dict(action='store_true', help='só criar o modelo comentado, para editar à mão'))]),
    ('status', 'como está tudo', []), ('more', 'passos oficiais e gratuitos além dos data brokers', []), ('mcp', 'rodar como servidor MCP para a sua IA', []),
]

# Os apelidos em português de cada comando. As mensagens da ferramenta usam estes nomes.
ALIASES = {'setup': 'configurar', 'brokers': 'empresas', 'add': 'adicionar', 'letters': 'cartas', 'apps': 'plataformas', 'find': 'buscar', 'list': 'lista',
           'skip': 'pular', 'business': 'profissionais', 'noid': 'semdoc', 'checkform': 'verform', 'send': 'enviar', 'forms': 'formularios', 'sent': 'enviados',
           'reply': 'resposta', 'chase': 'cobrar', 'share': 'compartilhar', 'teach': 'ensinar', 'inbox': 'caixa', 'update': 'atualizar', 'status': 'situacao', 'more': 'mais', 'config': 'configurar-automacao', 'connect-claude': 'conectar-claude', 'doctor': 'diagnostico'}
COMMAND_FOR = {alias: name for name, alias in ALIASES.items()}

def main(argv=None):
    try:
        return run_cli(argv)
    except errors.QuitRequested:
        return 0


def run_cli(argv=None):
    parser = argparse.ArgumentParser(prog='larga_meus_dados', description='Faça os data brokers apagarem você. Rode sem comando para abrir o menu.')
    parser.add_argument('--version', action='version', version=commands.version_line())
    sub = parser.add_subparsers(dest='command')
    for name, text, takes in COMMANDS:
        command = sub.add_parser(name, help=text, aliases=[ALIASES[name]] if name in ALIASES else [])
        for flag, options in takes:
            command.add_argument(flag, **options)
    args = parser.parse_args(argv)
    args.command = COMMAND_FOR.get(args.command, args.command)
    if getattr(args, 'switch', None) in ('sim', 'nao'):
        args.switch = {'sim': 'on', 'nao': 'off'}[args.switch]
    for stream in (sys.stdout, sys.stderr):  # a console that cannot print a broker's fancy apostrophe must not crash the tool
        try:
            stream.reconfigure(errors='replace')
        except (AttributeError, ValueError):
            pass
    if args.command in (None, 'mcp', 'update-list'):
        return menu.menu() if not args.command else mcp_server.mcp_serve() if args.command == 'mcp' else commands.do_update_list(args)
    if args.command == 'persona':  # takes the state only to read and to record: a session is minutes of browsing
        return commands.attempt(lambda: commands.do_persona(args.action, args.name, args.minutes, args.show))
    if args.command == 'update':  # touches no state
        return commands.attempt(commands.do_update)
    if args.command == 'doctor':  # só lê
        from . import doctor
        text, failed = doctor.report()
        print(text)
        return 1 if failed else 0
    if args.command == 'connect-claude':  # mexe só no arquivo do app Claude
        return commands.attempt(lambda: commands.do_connect_claude(args.undo))
    if args.command == 'config':  # só cria o arquivo; o estado não é lido
        return commands.attempt(lambda: commands.do_config(questions=False if args.no_questions else None))
    try:
        with storage.one_at_a_time():
            return run_command(args)
    except errors.Oops as problem:  # outra execução em andamento, ou o arquivo de estado não pode ser lido
        print(problem)
        return 1


def run_command(args):
    state = storage.load()
    if args.command not in ('brokers', 'auto'):  # these two bring the list up to date themselves, and say what came new
        roster.keep_current(state)
    run = {
        'setup': lambda: commands.do_setup(state), 'brokers': lambda: commands.do_import(state), 'chase': lambda: commands.do_chase(state), 'status': lambda: prompts.show(tracker.status(state)), 'more': lambda: commands.do_more(state),
        'add': lambda: print('Adicionada: ' + roster.add_broker(state, args.name, args.email, args.website)),
        'letters': lambda: commands.do_letters(state, args.limit, args.match, args.everything), 'apps': lambda: prompts.show(roster.apps(state, args.text)), 'find': lambda: commands.do_find(state, args.text), 'list': lambda: commands.do_list(state, args.text, args.page, args.hide, args.theirs), 'skip': lambda: commands.do_skip(state, args.text, args.undo),
        'business': lambda: commands.do_business(state, args.switch), 'noid': lambda: commands.do_noid(state, args.ref), 'checkform': lambda: commands.do_checkform(state, args.ref, args.url), 'send': lambda: commands.do_send(state, args.limit), 'forms': lambda: commands.do_forms(state, args.limit, args.match),
        'sent': lambda: print('Marcados como enviados: ' + (', '.join(tracker.record_sent(state, args.refs)) or 'nenhum')), 'reply': lambda: commands.do_reply(state, args.ref, args.file), 'auto': lambda: commands.do_auto(state, args.limit, args.send, args.inbox), 'inbox': lambda: commands.do_inbox(state),
        'teach': lambda: print('Aprendido. Regras que você ensinou: ' + str(replies.teach(state, args.kind, args.phrase)['rules_you_taught']) + '. Rode "compartilhar" para passá-las a todo mundo.'),
        'share': lambda: print('\n'.join(replies.share(state)) or 'Nada ensinado ainda.'),
    }
    return (commands.attempt(run[args.command]), storage.save(state))[0]
