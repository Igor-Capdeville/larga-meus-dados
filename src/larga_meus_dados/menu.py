"""Modo manual, para gente: o menu em páginas."""

from . import commands, pages, prompts, roster, storage, tracker


BANNER = '''
  Larga Meus Dados
  Porque "valorizamos a sua privacidade" é a frase mais engraçada que um data broker já escreveu.
'''


MENU = [('setup', 'Configurar ou editar meus dados', commands.do_setup), ('brokers', 'Ver as empresas por região', commands.browse_brokers), ('letters', 'Preparar as cartas de exclusão para revisar', commands.do_letters),
        ('send', pages.MENU_SEND, commands.send_menu), ('forms', 'Empresas que só aceitam formulário', commands.do_forms), ('reply', 'Uma empresa respondeu. E agora?', commands.do_reply), ('chase', 'Cobrar as caladas e reclamar das que recusam', commands.do_chase),
        ('status', 'Como está tudo', lambda state: prompts.show(tracker.status(state))), ('more', 'Mais coisas que você pode fazer de graça', commands.do_more), ('inbox', 'Ler as respostas na minha caixa de e-mail', commands.do_inbox), ('apps', 'Redes sociais, lojas e big techs', lambda state: prompts.show(roster.apps(state))), ('persona', 'Ser outra pessoa para os rastreadores', commands.persona_menu), ('business', 'Vendedores de contatos profissionais: escrever para eles também?', commands.do_business), ('update', 'Existe uma versão mais nova?', commands.do_update)]


def menu():
    print(BANNER)
    pages = ((0, 4, 'Para começar'), (4, 8, 'Acompanhar os pedidos'), (8, len(MENU), 'Mais ferramentas'))
    page = 0
    while True:
        start, end, title = pages[page]
        print('\n' + title + ' (' + str(page + 1) + '/' + str(len(pages)) + ')')
        for number in range(start, end):
            print('  ' + str(number + 1) + '. ' + MENU[number][1])
        navigation = 'V. Voltar   ' * (page > 0) + 'A. Avançar   ' * (page < len(pages) - 1)
        print('  ' + navigation + '0. Sair (Ctrl+Q)')
        try:
            choice = prompts.read_prompt('Escolha uma opção: ').strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        number = prompts.menu_number(choice, len(MENU))
        if number == 0 or choice in ('q', 'sair'):
            if prompts.confirm_quit():
                return
            continue
        if choice in ('v', 'voltar', 'a', 'avancar', 'avançar'):
            target = page + (-1 if choice in ('v', 'voltar') else 1)
            if 0 <= target < len(pages):
                page = target
            else:
                print('Você já está na ' + ('primeira' if target < 0 else 'última') + ' página.')
            continue
        if number is None:
            print('Escolha um dos números da lista' + ''.join(', ' + key for key, shown in (('V', page > 0), ('A', page < len(pages) - 1)) if shown) + ' ou 0.')
            continue
        def turn():
            if MENU[number - 1][0] in ('persona', 'update'):  # minutos navegando, ou nenhum estado: nenhum dos dois segura o estado
                return MENU[number - 1][2]()
            with storage.one_at_a_time():
                state = roster.keep_current(storage.load())
                commands.attempt(lambda: MENU[number - 1][2](state), '\n')
                storage.save(state)

        commands.attempt(turn, '\n')  # outra execução em andamento, ou um arquivo de estado ilegível, também é dito em palavras simples
