"""O que a rotina devolve para você: o resumo por e-mail e o calendário de prazos (prazos.ics)."""

import os

from . import clock, config, outbound, person, storage, tracker


def summary(state, done):
    """O resumo de uma execução do "auto", em texto simples: o que chegou, o que espera você, quem atrasou."""
    open_states = ('sent', 'acknowledged', 'answered')
    late = sorted(state['brokers'][r['broker']]['name'] for r in state['requests'].values()
                  if r['state'] in open_states and r['due_at'] and r['due_at'] < clock.now())
    lines = ['Resumo do larga-meus-dados de ' + clock.day(clock.now()) + '.', '']
    lines += ['Respostas novas:'] + ['  - ' + item['broker'] + ': ' + item['meaning'] for item in done.get('replies', [])] + [''] if done.get('replies') else ['Nenhuma resposta nova.', '']
    lines += ['Nesta rodada:',
              '  Empresas novas na lista: ' + str(done['new_brokers']),
              '  Cartas escritas: ' + str(done['letters_written']),
              '  Lembretes escritos: ' + str(done['reminders_written']),
              '  Enviados: ' + str(len(done['sent'])),
              '']
    waiting = done.get('waiting_to_send', 0)
    if waiting or done['forms_waiting'] or done.get('complaints'):
        lines.append('Esperando você:')
        if waiting:
            lines.append('  - ' + str(waiting) + ' e-mail(s) para enviar: ' + done.get('send_page', ''))
        if done['forms_waiting']:
            lines.append('  - ' + str(done['forms_waiting']) + ' formulário(s) para preencher: ' + done.get('forms_page', ''))
        lines += ['  - reclamar de ' + item for item in done.get('complaints', [])]
        lines.append('')
    if late:
        lines += ['Atrasadas (já passou o prazo de resposta):'] + ['  - ' + name for name in late] + ['']
    status = tracker.status(state)
    lines += ['Situação geral: ' + str(status['pedidos']) + ' pedidos.'] + ['  ' + words + ': ' + str(count) for words, count in status['por_situacao'].items()]
    lines += [''] + done.get('notes', []) + ['', 'Carta enviada não é exclusão. "Apagaram" quer dizer que a empresa disse isso.']
    return '\n'.join(lines).strip() + '\n'


def send_summary(state, done, password=None):
    """Manda o resumo para o seu próprio e-mail, pela sua caixa. Devolve uma nota para a saída do "auto"."""
    profile = person.need_profile(state)
    to = config.text('resumo', 'para') or profile['email']
    if not (password or os.environ.get('LMD_SMTP_PASS')):
        return 'Resumo não enviado: defina LMD_SMTP_PASS com a sua senha de app.'
    item = {'ref': '', 'to': to, 'subject': 'Resumo do larga-meus-dados - ' + clock.day(clock.now()), 'body': summary(state, done)}
    outbound.smtp_send(profile, [item], password, lambda item, bounced=False: None)
    return 'Resumo enviado para ' + to + '.'


def ics_escape(text):
    return str(text).replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def deadlines(state):
    """Cada prazo em aberto: o fim do prazo de resposta de um pedido enviado, e o fim de cada aviso final.
    Devolve (id, data em segundos, título, descrição, referência, empresa); o id não muda entre execuções."""
    events = []
    for request in sorted(state['requests'].values(), key=lambda r: r['ref']):
        broker = state['brokers'].get(request['broker'], {}).get('name', request['broker'])
        if request['state'] in ('sent', 'acknowledged', 'answered') and request.get('due_at'):
            events.append((request['ref'] + '-prazo', request['due_at'], 'Prazo LGPD: ' + broker,
                           'Pedido ' + request['ref'] + ' (' + tracker.STATE_WORDS.get(request['state'], request['state']) + '). Se não responderem, rode "cobrar".', request['ref'], broker))
        if request.get('notice_due') and request['state'] not in ('done', 'no_record'):
            events.append((request['ref'] + '-aviso', request['notice_due'], 'Fim do aviso final: ' + broker,
                           'Pedido ' + request['ref'] + '. Sem resposta, rode "cobrar" para ver como reclamar na ANPD.', request['ref'], broker))
    return events


def calendar(state):
    """Um evento de dia inteiro em cada prazo de deadlines(). Abre em qualquer calendário (Google, Outlook, Apple).
    Cada evento tem um UID fixo, então importar de novo atualiza em vez de duplicar."""
    stamp = clock.day(clock.now()).replace('-', '') + 'T000000Z'
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//larga-meus-dados//prazos//PT-BR', 'CALSCALE:GREGORIAN', 'X-WR-CALNAME:Prazos larga-meus-dados']
    for uid, when, title, about, _, _ in deadlines(state):
        day = clock.day(when).replace('-', '')
        lines += ['BEGIN:VEVENT', 'UID:' + uid + '@larga-meus-dados', 'DTSTAMP:' + stamp, 'DTSTART;VALUE=DATE:' + day,
                  'SUMMARY:' + ics_escape(title), 'DESCRIPTION:' + ics_escape(about), 'END:VEVENT']
    lines.append('END:VCALENDAR')
    return '\r\n'.join(lines) + '\r\n'


def write_calendar(state):
    file = storage.outbox('prazos.ics')
    with open(file, 'w', encoding='utf-8', newline='') as out:  # as quebras de linha CRLF que o formato pede, em qualquer sistema
        out.write(calendar(state))
    return str(file)


def refresh(state):
    """Chamado a cada gravação do estado: o calendário acompanha cada mudança, quando o config pede."""
    if state.get('profile') and config.path().exists() and config.flag('calendario', 'gerar_arquivo_ics'):
        write_calendar(state)

