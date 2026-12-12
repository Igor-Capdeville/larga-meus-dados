"""O que cada item do menu e cada comando faz quando alguém o executa."""

import json
import os
import re
import smtplib
import sys
from pathlib import Path

from . import VERSION, addresses, config, errors, formcheck, inbound, laws, outbound, pages, person, persona, prompts, records, registry, replies, report, roster, storage, tracker


def pick_place(default):
    keys = list(laws.PLACES)
    print('Qual lugar a ferramenta deve usar para o seu pedido? Escolha Outro lugar para um pedido geral com base na política de privacidade.')
    for number, key in enumerate(keys, 1):
        print('   ' + str(number) + '. ' + laws.PLACES[key][0])
    while True:
        answer = prompts.ask('Escolha um número', str(keys.index(default) + 1 if default in keys else 1)).lower()
        if answer in ('/back', '/forward'):
            return answer
        number = prompts.menu_number(answer, len(keys))
        if number:
            return keys[number - 1]
        for key in keys:
            if answer in (key, laws.PLACES[key][0].lower()):
                return key
        print('Escolha um número da lista. Se você se muda muito, escolha onde mora a maior parte do ano. Na dúvida, escolha 1 (Brasil).')


def region_prompt(country):
    country = ' '.join(country.casefold().replace('.', '').split())
    if country in ('br', 'bra', 'brasil', 'brazil'):
        return 'Estado (UF)'
    if country in ('uk', 'gb', 'gbr', 'united kingdom', 'great britain', 'england',
                   'scotland', 'wales', 'northern ireland',
                   'united kingdom of great britain and northern ireland'):
        return 'Condado ou área local'
    if country in ('us', 'usa', 'united states', 'united states of america', 'au', 'aus', 'australia'):
        return 'Estado ou território'
    if country in ('ca', 'can', 'canada'):
        return 'Província ou território'
    if country in ('jp', 'jpn', 'japan', '日本'):
        return 'Província (prefeitura)'
    return 'Estado, província ou outra região'


def do_setup(state):
    old = dict(state.get('profile') or {})
    print('\nDe quem são os dados que as empresas devem apagar? Suas respostas ficam salvas neste computador.')
    print('Quando você envia um pedido, a empresa recebe os dados que estão naquela carta.')
    print('Enter para continuar | Ctrl+Q para sair')
    print('A localidade é opcional. Deixe em branco se não se aplicar, ou digite - para apagar um valor salvo.')
    fields = [('name', 'Seu nome completo'), ('email', 'Seu e-mail (as empresas respondem aqui)'),
              ('email2', 'Outros e-mails que as empresas podem ter, separados por vírgula (opcional; - para apagar)'),
              ('reply_only', 'O primeiro endereço é novo, criado só para estes pedidos? Então as cartas dão às empresas só o outro (s/n)'),
              ('alias_domain', 'Seu próprio domínio catch-all, para dar a cada empresa um endereço próprio (opcional; - para apagar)'),
              ('country', 'País (opcional)'), ('city', 'Cidade (opcional)'),
              ('region', ''), ('place', '')]
    index, back = 0, False
    while True:
        field, label = fields[index]
        if field == 'reply_only' and not old.get('email2', '').strip():
            old['reply_only'] = False  # um endereço só: as empresas o recebem, seja qual for
            index += -1 if back else 1
            continue
        back = False
        if index == 1:
            print('/back para o campo anterior | /forward para manter uma resposta')
        if field == 'region':
            label = region_prompt(old.get('country', '')) + ' (opcional)'
        default = ('s' if old.get(field) is True else 'n') if field == 'reply_only' else old.get(field, '')
        answer = pick_place(default) if field == 'place' else prompts.ask(label, default)
        if answer.lower() == '/back':
            if index == 0:
                print('Este é o primeiro campo.')
            index, back = max(0, index - 1), True
            continue
        if answer.lower() == '/forward':
            if field not in old:
                print('Responda este campo primeiro, ou aperte Enter para deixar um campo opcional em branco.')
                continue
        elif field == 'reply_only':
            # Kept as a real yes or no, so a "n" kept with Enter when setup asks again stays no.
            if answer.strip().lower() not in ('s', 'sim', 'y', 'yes', 'n', 'nao', 'não', 'no'):
                print('Responda s ou n.')
                continue
            old[field] = answer.strip().lower() in ('s', 'sim', 'y', 'yes')
        else:
            old[field] = '' if field in ('city', 'region', 'country', 'email2', 'alias_domain') and answer == '-' else answer
        index += 1
        if index < len(fields):
            continue
        index = 0
        try:
            person.set_profile(state, old['name'], old['email'], old['city'], old['region'], old['country'], old['place'], '' if old['email2'].strip() == '-' else old['email2'],
                               old.get('reply_only') is True, old.get('alias_domain', ''))
            break
        except errors.Oops as problem:
            print('\n' + str(problem) + ' Tente de novo; aperte Enter para manter uma resposta.\n')
    saved, known = state['profile'], person.lookup_emails(state['profile'])
    print('Salvo. Sem endereço, sem data de nascimento, sem CPF, sem documento. Eles recebem o mínimo.'
          + ('\nCada empresa recebe a carta de um endereço próprio em ' + saved['alias_domain'] + ', que ela é orientada a não incluir nos seus registros. As cartas dão às empresas '
             + ', '.join(known) + ' para encontrar você.' if saved.get('alias_domain')
             else '\nAs cartas dão às empresas só ' + ', '.join(known) + ' para encontrar você, e saem de ' + saved['email'] + ', que elas são orientadas a não incluir nos registros.' if saved.get('reply_only')
             else ('\nAs cartas vão listar os dois e-mails, para que as empresas encontrem qualquer um deles.' if len(known) == 2 else '\nAs cartas vão listar os ' + str(len(known)) + ' e-mails, para que as empresas encontrem qualquer um deles.') * ('email2' in saved)))
    rewritten = tracker.redraft(state)
    if rewritten:
        print(str(len(rewritten)) + (' carta ainda não enviada agora leva' if len(rewritten) == 1 else ' cartas ainda não enviadas agora levam') + ' estes dados.')
    if old['place'] == 'california':
        print('\n' + person.DROP_TIP)


def do_import(state):
    print('\nCarregando empresas e plataformas dos registros públicos e de fontes revisadas...')
    result = roster.load_brokers(state)
    print('Carregadas {in_registry:,} entradas de {from}.'.format(**result).replace(',', '.'))
    print('Novas na sua lista: {new:,} | Com e-mail: {with_email:,} | Removidas: {dropped:,}'.format(**result).replace(',', '.'))
    print('Registros oficiais (EUA): ' + '; '.join(source['name'] for source in registry.SOURCES) + '.\n'
          'Outras fontes: empresas brasileiras e de outros países revisadas, e plataformas conferidas nas próprias páginas.')


BROKER_REGIONS = {
    'Brasil': {'brazil'},
    'América do Sul (outros)': {'argentina', 'chile', 'colombia', 'ecuador', 'peru', 'uruguay'},
    'América do Norte': {'california', 'new_jersey', 'us_other', 'quebec', 'canada_other', 'mexico'},
    'Europa': {'eu', 'uk', 'switzerland'},
    'África': {'south_africa'},
    'Ásia': {'india', 'israel', 'japan', 'turkey'},  # a Turquia com Israel na Ásia Ocidental, como as regiões M49 da ONU
    'Oceania': {'australia'},
}


UNSPECIFIED, ALL = 'Região não informada', 'Todas as empresas'


def browse_brokers(state):
    options = list(BROKER_REGIONS) + [UNSPECIFIED, ALL]
    print('\nEscolha uma região')
    for number, label in enumerate(options, 1):
        print('  {}. {}'.format(number, label))
    print('  0. Voltar ao menu')
    while True:
        answer = prompts.ask('Região').strip().lower()
        if answer in ('0', 'v', 'voltar'):
            return
        number = int(answer) if len(answer) == 1 and answer.isdecimal() else 0
        if 1 <= number <= len(options):
            break
        print('Escolha o número de uma região, ou 0 para voltar.')

    label = options[number - 1]
    roster.load_brokers(state)
    known_places = set().union(*BROKER_REGIONS.values())
    matches = []
    for key, broker in state['brokers'].items():
        if key.startswith('app-') or broker.get('same_as'):
            continue
        places = set(broker.get('only') or ())
        if (label == ALL or places.intersection(BROKER_REGIONS.get(label, ()))
                or (label == UNSPECIFIED and not places.intersection(known_places))):
            matches.append(broker)
    print('\n{} ({} empresas)'.format(label, len(matches)))
    for number, broker in enumerate(sorted(matches, key=lambda b: b['name'].casefold()), 1):
        contact = broker.get('email') or addresses.form_url(broker)
        print('  {}. {}{}'.format(number, broker['name'], ' | ' + contact if contact else ''))
    if label in BROKER_REGIONS:
        print('Com base na cobertura registrada. Empresas sem região conhecida estão em ' + UNSPECIFIED + '.')


def do_letters(state, limit=20, match=None, everything=False):
    if person.need_profile(state) and not state['brokers']:  # ainda sem lista (dá para sair do menu de regiões sem ela): buscar agora
        print('\nBuscando primeiro a lista de data brokers...')
        roster.load_brokers(state)
    if match is None:
        match = prompts.ask('\nEscrever para todas as empresas, ou só para nomes que contêm uma palavra? (Enter para todas)')
    made = tracker.prepare(state, limit, match, everything=everything)
    if everything and made:
        print('\nVocê pediu tudo. Uma plataforma que recebe uma destas cartas é orientada a encerrar sua conta e apagar tudo. Baixe seus dados antes: rode "plataformas".')
    if not made:
        print('\nNenhuma carta nova para escrever. Todas as empresas ' + ('com "' + match + '" no nome ' if match else '') + 'já receberam pedido, não divulgam e-mail (veja "formularios", ou "plataformas" para uma plataforma), ou você ainda não tem a lista (rode "empresas").')
        return
    print('\nCada carta leva seu nome e e-mail, e também o segundo e-mail, a cidade, o estado e o país, se você informou.')
    print('\n' + str(len(made)) + ' cartas escritas. Os rascunhos estão em ' + str(storage.home() / 'outbox') + '\n')
    for request in made[:5]:
        broker = state['brokers'][request['broker']]
        print('  ' + request['ref'] + '  ' + broker['name'] + '  <' + broker['email'] + '>')
    if len(made) > 5:
        print('  ... e mais ' + str(len(made) - 5) + '.')
    print('\nEnviar não custa nada. Use a caixa de e-mail gratuita que você já tem. Dois jeitos:')
    print('  1. Abra esta página e clique em um botão por carta, depois rode "enviados todos" (no menu: "' + pages.MENU_SEND + '", depois sim):')
    print('       ' + pages.write_send_page(state))
    print('  2. Ou rode "enviar" e deixe esta ferramenta enviar todas. ' + outbound.SMTP_HELP)
    print('\nDica: um endereço gratuito separado, só para isso, mantém as respostas longe da sua caixa de verdade.')


def do_forms(state, limit=10, match=''):
    tracker.prepare_forms(state, limit, match)
    waiting = [r for r in state['requests'].values() if records.form_waiting(r)]
    if not waiting:
        print('\nNenhuma empresa só-formulário' + (' com "' + match + '" no nome' if match else '') + ' esperando. Ou você já fez todas, ou rode "empresas" antes.')
        return
    print('\n' + str(len(waiting)) + ' empresas insistem no próprio formulário. Claro que insistem.')
    print('Abra esta página. Ela tem cada formulário e seus dados prontos para colar:\n  ' + pages.write_forms_page(state))
    print('Você clica em enviar e resolve o CAPTCHA. Depois rode "enviados" com as referências que concluiu (no menu: "' + pages.MENU_SEND + '", depois sim).')
    print('Se um formulário exigir foto do seu documento, feche a aba e rode "semdoc" com a referência. O pedido segue sem ele.')


def do_send(state, limit=20):
    if not outbound.smtp_host(person.need_profile(state)):  # um provedor que ela não conhece (issue #44): perguntar, como pergunta a senha
        host = prompts.ask('Servidor de envio (SMTP) de ' + addresses.email_domain(state['profile']['email']) + ', das páginas de ajuda do seu provedor (Enter se não souber)')
        if host:  # nunca adivinhado; vale só nesta execução, para que "caixa" na mesma sessão também o encontre
            os.environ['LMD_SMTP_HOST'] = host
    outbound.check_sign_in(state['profile'])
    password = None if os.environ.get('LMD_SMTP_PASS') or not outbound.smtp_host(state['profile']) else prompts.read_prompt('Senha de app de ' + state['profile']['email'] + ' (não é salva): ', secret=True)
    done = tracker.send_all(state, limit, password)
    print(('Enviados: ' + ', '.join(done) + '\nO prazo está correndo. Eles odeiam isso.') if done else 'Nada esperando envio.')
    if tracker.held(state):
        print('\nNão enviados: ' + ', '.join(sorted(set(tracker.held(state).values()))) + '. ' + tracker.HELD + '\n  ' + pages.write_send_page(state))


def send_menu(state):
    """The menu's send step. The free way is the send page's buttons, and the menu had no way to say they were used: a
    letter sent from the page stayed a draft, nothing chased it, and the broker's reply to it was refused (issue #96)."""
    if records.unsent(state) or any(records.form_waiting(r) for r in state['requests'].values()):
        if prompts.ask('\nVocê mesmo enviou, com os botões da página de envio ou da página de formulários? (s/N)').lower() in ('s', 'sim', 'y', 'yes'):
            refs = prompts.ask('Quais? As referências, separadas por espaço (Enter para todas as cartas da página de envio)').split()
            print('Marcados como enviados: ' + (', '.join(tracker.record_sent(state, refs or ['all'])) or 'nenhum') + '\nO prazo está correndo. Eles odeiam isso.')
            return
    do_send(state)


def do_reply(state, ref=None, file=None):
    if ref and not file and not re.fullmatch(r'req-[0-9a-f]{8}', ref) and Path(ref).is_file():
        ref, file = None, ref  # deram o arquivo e deixaram a referência para ser achada nele
    if file:
        text = Path(file).read_text(encoding='utf-8', errors='replace')
    else:
        print('Cole a resposta. Termine com uma linha contendo só um ponto.')
        text = ''.join(iter(lambda: (lambda line: '' if line.strip() == '.' else line)(sys.stdin.readline()), ''))
    if not ref and not replies.find_ref(state, text) and text.strip():
        maybe = replies.maybe_refs(state, text)  # issue 115: a empresa reescreveu o assunto e a referência sumiu junto
        if maybe:
            print('\nNão há referência nela, mas ela cita uma empresa para quem você escreveu. Pode ser a resposta a:\n' + ''.join('  ' + str(n) + '. ' + replies.about(state, key) + '\n' for n, key in enumerate(maybe, 1)))
        answer = prompts.ask('A qual pedido isto se refere? Digite o número, ou a referência req-...' if maybe else
                             'A qual pedido isto se refere (a referência req-... do assunto; "buscar" com o nome da empresa a mostra)')
        number = prompts.menu_number(answer, len(maybe))
        ref = maybe[number - 1] if number else answer
    result = replies.read_reply(state, ref, text)
    print('\n' + result['broker'] + ': ' + result['meaning'])
    if result['answer']:
        answer = result['answer']
        print('\nSua resposta está escrita. Responda o e-mail deles com este texto. Ela também está na sua página de envio:\n  ' + pages.write_send_page(state) + '\n\n' + answer['body'])


def do_chase(state):
    out = tracker.chase(state)
    if not out['reminders'] and not out['complaints']:
        print('\nNinguém para cobrar hoje. Volte quando atrasarem. Eles vão atrasar.')
    print(''.join('\nLembrete para ' + item['broker'] + (' colocado na sua página de formulários.\n' if item.get('form') else ' escrito.\n') for item in out['reminders']), end='')
    if any(item.get('to') for item in out['reminders']):
        print('\nEnvie os lembretes pela sua página de envio, ou rode "enviar":\n  ' + pages.write_send_page(state))
    if any(item.get('form') for item in out['reminders']):
        print('\nEnvie os lembretes de formulário pela sua página de formulários, depois rode "enviados" com as referências:\n  ' + pages.write_forms_page(state))
    for item in out['complaints']:
        print('\n' + item['broker'] + ' ' + item['why'] + '.\nReclame para ' + item['regulator'] + '. ' + item['how'] + '\nAnexe: ' + item['include'])


def do_inbox(state):
    missing = []
    found = inbound.inbox(state, None if not inbound.imap_host(person.need_profile(state)) or os.environ.get('LMD_SMTP_PASS') else prompts.read_prompt('Senha de app de ' + state['profile']['email'] + ' (não é salva): ', secret=True), missing=missing)
    print('\n\n'.join(item['broker'] + ': ' + item['meaning'] for item in found) or 'Nenhuma resposta nova.')
    if missing:
        print('\n' + inbound.MISSING_FOLDERS + ', '.join(missing))
    if any(item['answer'] for item in found):
        print('\nSuas respostas estão escritas. Envie pela sua página de envio, ou rode "enviar":\n  ' + pages.write_send_page(state))


def do_more(state):
    print('\n' + ('\n\n'.join(person.more(state)) or 'Nada verificado ainda para onde você mora. As cartas continuam valendo.'))


REPOSITORY = 'https://github.com/Igor-Capdeville/larga-meus-dados'


def how_installed(package=None):
    """Como esta cópia chegou aqui: (jeito, a linha que traz a mais nova). Esta ferramenta é distribuída só pelo GitHub."""
    package = Path(package or Path(__file__).resolve().parent)
    top = package.parent.parent
    if (top / '.git').exists():
        return 'git', 'git -C "' + str(top) + '" pull'
    return 'download', REPOSITORY + '/archive/refs/heads/main.zip'


def version_line():
    return 'larga_meus_dados ' + VERSION


def do_update(state=None):
    """Qual é esta versão e como obter a mais nova. Só informa: a ferramenta nunca muda os próprios arquivos (issue #101 do projeto original)."""
    way, line = how_installed()
    data = os.environ.get('LMD_HOME') or str(Path.home() / '.larga_meus_dados')
    if way == 'git':
        print('Esta cópia é um clone do repositório. A versão mais nova está a um pull de distância:\n    ' + line)
        return
    print('Esta é a versão ' + VERSION + ', baixada do repositório. Para pegar a mais nova, baixe de novo o ZIP:\n    ' + line +
          '\ne descompacte por cima. Seus dados, cartas e respostas ficam onde estão, em ' + data + '.')


def attempt(action, gap=''):
    try:
        return action() and 0 or 0  # whatever a command returns, working is 0
    except errors.Oops as problem:
        print(gap + str(problem))
    except (EOFError, KeyboardInterrupt):
        print('\nParado. Nada foi perdido.')
        return 130
    except (OSError, smtplib.SMTPException) as problem:
        print(gap + outbound.explain(problem))
    return 1


def do_update_list(args):
    try:
        files = dict(item.split('=', 1) for item in args.files)
        if any(key not in [source['key'] for source in registry.SOURCES] for key in files) or any('=' not in item for item in args.files):
            raise errors.Oops('Use --from CHAVE=ARQUIVO com uma destas: ' + ', '.join(source['key'] for source in registry.SOURCES))
        report = registry.write_list(args.file, files)
    except (errors.Oops, ValueError) as problem:
        print(str(problem))
        return 1
    print(''.join(label + name + '\n' for label, key in (('nova:  ', 'new'), ('saiu:  ', 'gone'), ('problema: ', 'problems')) for name in report[key]) + report['line'])
    return 0


def do_find(state, text):
    found = roster.find_brokers(state, text)
    # Issue 115: a referência de cada carta sob a empresa, para uma resposta cujo assunto a perdeu.
    print(''.join('  ' + broker['name'] + '  <' + (broker['email'] or 'sem e-mail, só formulário') + '>  ' + broker['status'] + '\n'
                  + ''.join('      ' + '  '.join(part for part in (r['ref'], 'enviado ' + r['sent'] if r['sent'] else '', tracker.STATE_WORDS.get(r['state'], r['state']), 'protocolo ' + r['theirs'] if r['theirs'] else '') if part) + '\n' for r in broker['requests'])
                  for broker in found['brokers'])
          + str(found['matching']) + ' empresas encontradas.' + (' Mostrando as 50 primeiras.' if found['matching'] > 50 else ''))


def do_list(state, text='', page=1, hide=False, theirs=None):
    """Cada pedido em uma linha, com o protocolo da empresa (issue 115)."""
    if theirs:
        request = tracker.set_their_ref(state, theirs[0], theirs[1])
        return print('Anotado: ' + request['ref'] + ' é o protocolo ' + request['their_ref'] + ' para eles.')
    shown = tracker.listing(state, text, page, hide)
    if not shown['rows']:
        return print('Nenhum pedido' + (' para uma empresa com "' + text + '" no nome' if text else ' ainda. Rode "cartas" para escrever os primeiros') + '.')
    head = {'ref': 'referência', 'sent': 'enviado', 'state': 'situação', 'theirs': 'protocolo', 'company': 'empresa'}
    rows = [head] + [dict(row, sent=row['sent'] or 'não enviado') for row in shown['rows']]
    width = {key: max(len(row[key]) for row in rows) for key in ('ref', 'sent', 'state', 'theirs')}
    print(''.join('  ' + '  '.join(row[key].ljust(width[key]) for key in width) + '  ' + row['company'] + '\n' for row in rows)
          + str(shown['requests']) + (' pedido.' if shown['requests'] == 1 else ' pedidos.') + (' Página ' + str(shown['page']) + ' de ' + str(shown['pages']) + '.' if shown['pages'] > 1 else '')
          + (' Próxima: lista --page ' + str(shown['page'] + 1) + '.' if shown['page'] < shown['pages'] else '')
          + ('' if hide else ' O protocolo aparece quando uma resposta traz um; "lista --theirs REF NUMERO" anota um à mão.'))


def do_skip(state, text, undo):
    done = roster.skip_brokers(state, text, undo)
    if 'set_aside' in done:
        return print('Posto de lado, não enviado: ' + (', '.join(done['set_aside']) or 'nada esperava envio nesse pedido') + '.')
    names = done['brokers']
    print(('Voltando a incluir ' if undo else 'Pulando ') + str(len(names)) + ' empresas' + (': ' + ', '.join(names[:8]) + (' ...' if len(names) > 8 else '') if names else '.'))


def do_business(state, switch=None):
    """Liga ou desliga as cartas para vendedores de contatos profissionais. Pelo menu (sem argumento) explica e pergunta."""
    if switch is None:
        now = roster.business(state)
        print('\n' + now['what'] + '\n\nNo momento elas ' + ('recebem cartas.' if now['written_to'] else 'não recebem cartas.'))
        switch = {'s': 'on', 'y': 'on', 'n': 'off'}.get(prompts.ask('Escrever para elas? (s/n, Enter para deixar como está)').lower()[:1], '')
    done = roster.business(state, {'on': True, 'off': False}.get(switch))
    print(str(done['companies']) + ' empresas da sua lista vendem contatos profissionais. Elas ' + ('recebem cartas: o próximo "cartas" ou "auto" as inclui.' if done['written_to'] else 'não recebem cartas.')
          + ('' if switch else ' Rode "profissionais sim" ou "profissionais nao" para mudar.'))


def do_noid(state, ref):
    result = tracker.form_demands_id(state, ref)
    print('\n' + result['broker'] + ': ' + result['meaning'])
    if result.get('answer'):
        print('\nSua resposta está escrita e na sua página de envio:\n  ' + pages.write_send_page(state) + '\n\n' + result['answer']['body'])


def do_checkform(state, ref, url=''):
    found = formcheck.form_check(state, ref, url)
    print('\n' + found['broker'] + ': ' + found['url'] + '\n' + found['meaning'])
    for field in found['fields']:
        if field['required'] != 'no' or field['asks'] not in ('', *formcheck.LETTER_GIVES):
            print('  ' + {'yes': 'obrigatório', 'sometimes': 'às vezes   ', 'no': 'opcional   '}[field['required']] + '  ' + field['label'] + ('  (' + formcheck.ASK_WORDS.get(field['asks'], field['asks']) + ')' if field['asks'] else ''))


QUESTIONS = [(('voce', 'nome'), 'Seu nome completo', ''), (('voce', 'email'), 'Seu e-mail (as empresas respondem aqui)', ''),
             (('voce', 'cidade'), 'Cidade (opcional)', ''), (('voce', 'estado'), 'Estado, como DF ou SP (opcional)', ''),
             (('empresas', 'alcance'), 'Só empresas brasileiras? (s/n)', 's'), (('rotina', 'enviar_automaticamente'), 'O "auto" deve enviar as cartas sozinho? Precisa da senha de app (s/n)', 'n')]


def do_config(state=None, questions=None):
    """Sem perguntas (ou sem alguém no teclado), só cria o modelo comentado. Com perguntas, grava as respostas nele."""
    if questions is None:
        questions = sys.stdin.isatty()
    file, made = config.create()
    if not questions:
        print(('Criei o arquivo de configuração: ' if made else 'O arquivo de configuração já existe: ') + str(file)
              + '\nAbra num editor de texto. Cada opção está explicada nele; tire o # da frente para usar.'
              + '\nA senha de app nunca vai nele: use a variável de ambiente LMD_SMTP_PASS. Veja AUTOMACAO.md.')
        return
    print('Vou fazer algumas perguntas e gravar as respostas em ' + str(file) + '. Enter mantém o valor entre colchetes.')
    values = {}
    for (section, key), label, default in QUESTIONS:
        current = config.text(section, key)
        if key == 'alcance':
            current = {'brasil': 's', 'todas': 'n'}.get(current, default)
        elif key == 'enviar_automaticamente':
            current = 's' if config.flag(section, key) else default
        while True:
            answer = prompts.ask(label, current or default).strip()
            if key in ('alcance', 'enviar_automaticamente'):
                if answer.lower() not in config.YES + config.NO:
                    print('Responda s ou n.')
                    continue
                yes = answer.lower() in config.YES
                answer = ('brasil' if yes else 'todas') if key == 'alcance' else ('sim' if yes else 'nao')
            elif key == 'email' and answer and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', answer):
                print('Isso não parece um endereço de e-mail.')
                continue
            elif key in ('nome', 'email') and not answer:
                print('Este é obrigatório.')
                continue
            break
        values[(section, key)] = answer
    config.set_values(values)
    print('Gravado em ' + str(file) + '. Para conferir tudo: diagnostico')
    if values[('rotina', 'enviar_automaticamente')] == 'sim':
        print('Para enviar sozinho, a ferramenta precisa da senha de app na variável LMD_SMTP_PASS. Veja AUTOMACAO.md.')


def do_connect_claude(undo=False):
    from . import claude_app
    if undo:
        gone = claude_app.disconnect()
        print('Removido de: ' + ', '.join(str(file) for file in gone) if gone else 'O larga-meus-dados não estava registrado no app Claude.')
        return
    if claude_app.store_alias():
        raise errors.Oops('Este Python é o atalho da Microsoft Store (' + sys.executable + '), e o app Claude não consegue usá-lo. '
                          'Rode de novo com o lançador: py larga_meus_dados.py conectar-claude')
    for file, what in claude_app.connect():
        print({'novo': 'Registrado em ', 'atualizado': 'Atualizado em ', 'já estava': 'Já estava registrado em '}[what] + str(file))
    entry = claude_app.launcher()
    print('O app vai iniciar: ' + ' '.join([entry['command']] + entry['args']))
    print('Uma cópia do arquivo anterior, se havia um, ficou ao lado dele com o final ' + claude_app.BACKUP_SUFFIX + '.')
    print('\n' + claude_app.RESTART)


def do_auto(state, limit=None, send=False, read=False):
    # A linha de comando vale mais que o config.ini, e o config.ini mais que o padrão.
    limit = limit or config.number('rotina', 'cartas_novas_por_rodada', 20)
    send = send or config.flag('rotina', 'enviar_automaticamente')
    read = read or config.flag('rotina', 'ler_respostas')
    done = tracker.routine(state, limit, send, read)
    if config.flag('resumo', 'enviar_por_email'):
        try:
            done['notes'].append(report.send_summary(state, done))
        except errors.Oops as problem:  # o resto da rotina já aconteceu e está salvo; o resumo só avisa
            done['notes'].append('Resumo não enviado: ' + str(problem))
        except (OSError, smtplib.SMTPException) as problem:
            done['notes'].append('Resumo não enviado: ' + outbound.explain(problem))
    if config.flag('calendario', 'gerar_arquivo_ics'):
        done['notes'].append('Prazos para o seu calendário: ' + report.write_calendar(state))
    for label, value, page in [('Empresas novas na lista:     ', done['new_brokers'], None), ('Cartas escritas:             ', done['letters_written'], None), ('Lembretes escritos:          ', done['reminders_written'], None),
                               ('Enviados:                    ', sum('(bounced' not in s for s in done['sent']), None), ('Esperando você enviar:       ', done['waiting_to_send'], 'send_page'), ('Formulários esperando você:  ', done['forms_waiting'], 'forms_page')]:
        print(label + str(value) + ('   ' + done[page] if page and value else ''))
    if done['complaints_ready']:
        print('Empresas para reclamar: ' + str(done['complaints_ready']) + '   rode "cobrar" para ver onde')
    print('\n'.join(done['notes']), end='\n' if done['notes'] else '')


def persona_list():
    print('\nSeja outra pessoa para os rastreadores. Data brokers adoram um perfil; dê a eles o errado.\n')
    people = list(persona.everyone().values())
    for number, who in enumerate(people, 1):
        print('  {}. {} ({}){}\n       {}'.format(number, who['name'], who['key'], '  [sua]' * who['yours'], who['about']))
    return people


def persona_wear(name, minutes=5, show=False):
    """One session. The state is read and saved around it, never held while the browser reads: a session takes
    minutes, and a scheduled "auto" must not be kept waiting for it."""
    with storage.one_at_a_time():
        runs = (storage.load().get('persona') or {}).get('runs', [])
    if not name and not runs:
        raise errors.Oops('Qual persona? Rode "persona" para vê-las, depois "persona run NOME".')
    who = persona.get(name or runs[-1]['persona'])
    if not 1 <= minutes <= 60:
        raise errors.Oops('Uma sessão dura de 1 a 60 minutos.')
    if not runs:
        print('\n' + persona.WHAT_IT_IS)
    print('\nPor até ' + str(minutes) + ' minuto' + 's' * (minutes != 1) + ' você é: ' + who['name'] + '. Ctrl+C para.')
    done = persona.session(who, minutes, show)
    with storage.one_at_a_time():
        state = storage.load()
        persona.record(state, done)
        storage.save(state)
    print('Lida' + 's' * (len(done['read']) != 1) + ' ' + str(len(done['read'])) + ' página' + 's' * (len(done['read']) != 1) + ' como ' + who['name'] + '.' + (' ' + str(len(done['failed'])) + ' não abriram.') * bool(done['failed'])
          + ' Uma vez é só um ruído: agende "persona run ' + who['key'] + '" e deixe acumular.')


def do_persona(action='list', name='', minutes=5, show=False):
    if action == 'list':
        persona_list()
        print('\nUsar uma:  persona run NOME      Criar a sua:  persona template, depois persona add ARQUIVO\n\n' + persona.WHAT_IT_IS)
    elif action == 'template':
        print(json.dumps(persona.STARTER, indent=1))
    elif action == 'status':
        with storage.one_at_a_time():
            rows = persona.history(storage.load())
        print(''.join('  {persona}: {sessions} sessões, {pages_read} páginas lidas, de {first} a {last}\n'.format(**row) for row in rows) or 'Nenhuma persona usada ainda. Rode "persona" para escolher uma.')
    elif action == 'run':
        persona_wear(name, minutes, show)
    elif not name:
        raise errors.Oops('Diga qual: persona ' + action + (' ARQUIVO' if action == 'add' else ' NOME'))
    elif action == 'show':
        who = persona.get(name)
        print(who['name'] + '\n' + who['about'] + ''.join('\n  ' + url for url in who['sites']) + ('\nPáginas verificadas em ' + who['checked']) * ('checked' in who))
    elif action == 'add':
        who = persona.add(name)
        print('Adicionada ' + who['name'] + ' com ' + str(len(who['sites'])) + ' páginas. Use: persona run ' + who['key']
              + '\nVale compartilhar? Abra um pull request colocando o arquivo na pasta de personas da ferramenta.')
    elif action == 'remove':
        print('Removida: ' + persona.remove(name)['name'] + '.')


def persona_menu(state=None):
    people = persona_list()
    print('\n' + persona.WHAT_IT_IS)
    number = prompts.menu_number(prompts.ask('\nUsar qual por 5 minutos? (número, ou Enter para voltar)'), len(people))
    if number:
        persona_wear(people[number - 1]['key'], show=True)
