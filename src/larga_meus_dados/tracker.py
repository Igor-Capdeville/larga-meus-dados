"""Cada pedido do rascunho até o fim: escrever, enviar, cobrar, a rotina inteira e a situação de tudo."""

import os
import smtplib

from . import addresses, clock, config, errors, formcheck, inbound, laws, outbound, pages, person, records, replies, roster, storage, templates


def prepare(state, limit=20, match='', forms=False, everything=False):
    """Write first letters for brokers that have an email address and no request yet. `match` keeps it to
    brokers whose name contains that text. With `forms`, it is the brokers with no email address instead."""
    profile, law = person.need_profile(state), person.law_of(state)
    # A broker that said "done" or "nothing here" is asked again after AGAIN_DAYS: they buy the same data again. No law sets the number.
    asked = {r['broker'] for r in state['requests'].values() if forms or r['state'] not in ('done', 'no_record') or r['sent_at'] > clock.now() - AGAIN_DAYS * clock.DAY}
    asked |= {state['brokers'][key].get('same_as') for key in asked if key in state['brokers']} - {None}  # a letter to one copy of a company asks the company
    skipped, want, made = set(state.get('skip', [])), str(match or '').strip().lower(), []
    home_only = config.only_home_country()  # [empresas] alcance = brasil: só quem trata dados de quem mora onde você mora
    never = [word.lower() for word in config.words('empresas', 'pular')]  # vale já na primeira rodada, antes de a lista existir
    # Quem mora no Brasil escreve primeiro às empresas brasileiras: são elas que têm os seus dados.
    first = lambda broker: 0 if profile['place'] in (broker.get('only') or ()) else 1
    for key, broker in sorted(state['brokers'].items(), key=lambda item: (first(item[1]), item[1]['name'].lower())):
        if len(made) >= limit:
            break
        if key in asked or key in skipped or broker.get('same_as') or want not in broker['name'].lower() or key.startswith('app-') and not want or profile['place'] not in broker.get('only', laws.PLACES) or home_only and profile['place'] not in (broker.get('only') or ()) or any(word in broker['name'].lower() for word in never) or not business_ok(state, broker, want) or (broker.get('email') or not addresses.form_url(broker) if forms else not broker.get('email')):
            continue
        ref = records.new_ref()
        mine = person.for_broker(profile, broker)
        subject, body = write_letter(mine, broker, key, law, ref, forms, everything)
        request = {'ref': ref, 'broker': key, 'law': law, 'state': 'draft', 'subject': subject, 'body': body, 'sent_at': 0, 'due_at': 0, 'answers': []}
        request.update({'via': 'form'} if forms else {'draft': outbound.write_draft(mine, broker['email'], subject, body, ref, 'request')})
        records.log(request, 'Texto para formulário escrito.' if forms else 'Carta escrita.')
        state['requests'][ref] = request
        made.append(request)
    return made


def business_ok(state, broker, want):
    """Issue #94: a company that sells the contact details of people at work (B2B lists for sales teams) is a class of
    its own. It gets a letter only when the person asked for that class. Any other broker is always fine here.
    state.get('business') is True once they ran "business on"; `want` is the text given to letters --match, lower case, '' if none.
    Naming one in full writes to that one only: a word that merely appears in its name ("data") never opens the class."""
    return not broker.get('business') or bool(state.get('business')) or want == broker['name'].lower()


def write_letter(profile, broker, key, law, ref, forms, everything=False):
    """A first letter, or the text for the broker's own form. A platform letter asks for everything only when told to."""
    if forms:
        return templates.law_name(law, broker) + ' [' + ref + ']', templates.form_text(profile, law, ref, broker)
    return templates.first_letter(profile, broker, law, ref, everything if key.startswith('app-') else None)


def not_gone_out(request):
    """True for a request whose letter or form text no broker has seen yet, so it can still be written again:
    a first letter or form sheet not sent, or the form waiting after a first letter bounced."""
    return not request['sent_at'] and request['state'] in ('draft', 'form')


def redraft(state):
    """Your details changed (issue #52): every letter and form text that has not gone out is written again from them,
    so no broker is sent an old name, address or law. One for a broker that holds no one from where you live now is dropped."""
    profile, law, done = person.need_profile(state), person.law_of(state), []
    for ref, request in list(state.get('requests', {}).items()):
        broker, forms = state.get('brokers', {}).get(request['broker']), records.form_waiting(request)
        if not broker or not not_gone_out(request):
            continue
        if profile['place'] not in broker.get('only', laws.PLACES):
            if not request['sent_at']:  # never reached them: thrown away, as forget() does. One that went out keeps its record.
                del state['requests'][ref]
            continue
        mine = person.for_broker(profile, broker)
        subject, body = write_letter(mine, broker, request['broker'], law, ref, forms, templates.APP_ALL in request['body'] or templates.APP_ALL_PT in request['body'])
        if not forms and (templates.ID_WALL in request['body'] or templates.ID_WALL_PT in request['body']):  # it goes by email because their form demanded ID, and still says so
            body = templates.with_id_wall(body, ref)
        if (subject, body, law) == (request['subject'], request['body'], request['law']):
            continue
        request.update(law=law, subject=subject, body=body, **({} if forms else {'draft': outbound.write_draft(mine, broker['email'], subject, body, ref, 'request')}))
        records.log(request, 'Reescrita com os seus novos dados.')
        done.append(ref)
    return done


def prepare_forms(state, limit=10, match=''):
    """For brokers with no email address: the form you fill in yourself, with everything ready to paste.
    You are the person, so you press submit and you do any CAPTCHA. Nothing is bypassed and nothing is submitted for you."""
    return prepare(state, limit, match, forms=True)


def mark_sent(state, refs):
    """Record what the person sent themselves. A reference stands for what waits to go for that request: its first
    letter or form, or its follow-up; REF:LABEL names one of several follow-ups waiting under it."""
    wanted = [str(ref).strip().partition(':')[::2] for ref in refs]
    first = lambda ref, label: not label and state['requests'].get(ref, {}).get('state') in ('draft', 'form')
    # Every reference is checked before any is recorded: one that does not say which of its emails went records nothing.
    picks = [(ref, None if first(ref, label) else records.follow_up(state, ref, label, 'enviados')) for ref, label in wanted]
    done = []
    for ref, pick in picks:
        request = state['requests'].get(ref)
        if not pick:
            reminder = bool(request.get('reminded'))
            words = ('Formulário de lembrete enviado' if reminder else 'Formulário enviado') if records.form_waiting(request) else 'Enviado'
            days = SILENCE_DAYS if reminder else laws.DEADLINE_DAYS[request['law']]
            request.update(state='sent', sent_at=request['sent_at'] or clock.now(), due_at=clock.now() + days * clock.DAY, **({'reminded': clock.now()} if reminder else {}))
            records.log(request, words + '. Eles têm até ' + clock.day(request['due_at']) + '.')
            done.append(ref)
        done += records.clear_mail(state, pick or (lambda item: item['ref'] == ref))
    return done


HELD = ('Um assistente adicionou estas empresas, então ninguém conferiu os endereços, e a ferramenta não envia para elas sozinha. '
        'As cartas estão na sua página de envio: confira cada endereço e envie você mesmo, ou rode "adicionar" com o mesmo nome e endereço para dizer que conferiu.')


def held(state):
    """Mail waiting for a company an assistant added and the person has not seen: {reference: company}."""
    return {item['ref']: item['broker'] for item in records.unsent(state) if state['brokers'][state['requests'][item['ref']]['broker']].get('unseen')}


def send_all(state, limit=20, password=None):
    """Send what is waiting: follow-ups first, then first letters, up to the limit. Each one is recorded the moment
    the mail server accepts it and the record is saved, so stopping half way never sends anything twice.
    An address the server refuses is a bounce, as if they had written back, and never holds up the rest."""
    profile = person.need_profile(state)
    items, done = [i for i in records.unsent(state) if i['ref'] not in held(state)], []
    items = [i for i in items if i['label'] != 'request'] + [i for i in items if i['label'] == 'request'][:limit]
    items = [dict(i, sender=person.for_broker(profile, state['brokers'][state['requests'][i['ref']]['broker']])['email']) for i in items]

    def accepted(item, bounced=False):
        request = state['requests'][item['ref']]
        if bounced:  # as a bounce reply: their form if they have one, otherwise the address is dead
            records.clear_mail(state, lambda m: m['ref'] == item['ref'], sent=False)
            request.update(state='form', via='form', body=templates.form_text(profile, request['law'], item['ref'], state['brokers'][request['broker']])) if addresses.form_url(state['brokers'][request['broker']]) else request.update(state='bounced')
            records.log(request, 'Voltou: ' + item['to'] + ' não existe.')
            done.append(item['ref'] + ' (bounced: ' + item['to'] + ' não existe)')
            storage.save(state)
            return
        if item.get('message_id'):  # the last few IDs its letters went out with: a bounce that carries one is believed
            request['sent_ids'] = (request.get('sent_ids') or [])[-9:] + [item['message_id']]
        if item['label'] == 'request':
            mark_sent(state, [item['ref']])
            done.append(item['ref'])
        else:
            done.extend(records.clear_mail(state, lambda m: m['ref'] == item['ref'] and m['label'] == item['label']))
        storage.save(state)

    try:
        outbound.smtp_send(profile, items, password, accepted)
    except (OSError, smtplib.SMTPException) as problem:
        if done:
            raise errors.Oops(str(len(done)) + ' enviados e registrados, depois parou: ' + outbound.explain(problem) + ' Rode "enviar" de novo para o resto; nada será enviado duas vezes.')
        raise
    return done


WALL_WHY = 'só aceita pedidos por um formulário que exige documento de identidade'


def form_demands_id(state, ref):
    """Their form wants a photo of your ID. Closing the tab is right, and it is not the end: the request goes on
    in writing, and if they still refuse it goes to the regulator. Refusing to hand over ID is not giving up."""
    profile = person.need_profile(state)
    request = state['requests'].get(str(ref or '').strip())
    if not request:
        raise errors.Oops('Nenhum pedido com a referência ' + str(ref) + '.')
    if not (records.form_waiting(request) or request.get('via') == 'form'):
        raise errors.Oops('Esse pedido não está esperando um formulário.')
    broker = state['brokers'][request['broker']]
    profile = person.for_broker(profile, broker)
    records.log(request, 'O formulário deles exige documento de identidade.')
    if request['sent_at'] and broker.get('email'):
        # They already have the request by email and sent you to the form: answer the demand as any ID demand.
        return replies.read_reply(state, request['ref'], 'Your form requires a government-issued photo ID.')
    result = {'ref': request['ref'], 'broker': broker['name'], 'kind': 'wants_id', 'answer': None}
    if broker.get('email'):
        subject, body = templates.first_letter(profile, broker, request['law'], request['ref'])
        body = templates.with_id_wall(body, request['ref'])
        request.pop('via', None)
        request.update(state='draft', subject=subject, body=body, draft=outbound.write_draft(profile, broker['email'], subject, body, request['ref'], 'request'))
        result['meaning'] = 'Você fez certo. Agora o pedido vai para eles por e-mail, e diz por quê. Ele está na sua página de envio.'
        return result
    request['state'] = 'id_wall'
    regulator, how = laws.regulator_name(request['law']), laws.REGULATOR[request['law']][1]
    result['meaning'] = ('Esta empresa não divulga e-mail e o único formulário dela exige seu documento. ' +
                         ('Isso é uma recusa. Reclame para ' + regulator + '. ' + how if regulator else how))
    return result


SILENCE_DAYS, AGAIN_DAYS = 14, 180


def chase(state):
    """Reminders for brokers that went quiet, and where to complain about the ones that refused twice or never answered."""
    profile, out, skipped = person.need_profile(state), {'reminders': [], 'complaints': []}, set(state.get('skip', []))
    queued = {item['ref'] for item in state.get('mail', [])}
    for request in [r for r in state['requests'].values() if r['broker'] not in skipped]:  # a broker you skip is never written to
        broker, waiting = state['brokers'][request['broker']], request['state'] in ('sent', 'acknowledged', 'answered')
        if waiting and request['due_at'] and request['due_at'] < clock.now() and not request.get('reminded'):
            subject, body = templates.reminder_letter(profile, broker, request['law'], request)
            if broker.get('email'):
                request['reminded'] = clock.now()
                records.log(request, 'Lembrete escrito.')
                out['reminders'].append({'ref': request['ref'], 'broker': broker['name'], 'to': broker['email'], 'subject': subject, 'body': body,
                                         'draft': records.queue(state, profile, broker, request['ref'], 'reminder', subject, body)})
            elif formcheck.request_form(state, request):
                request.update(state='form', via='form', body=body, reminded=clock.now())
                records.log(request, 'Lembrete colocado na sua página de formulários.')
                out['reminders'].append({'ref': request['ref'], 'broker': broker['name'], 'form': formcheck.request_form(state, request), 'body': body})
            continue
        if request['ref'] in queued:  # a reminder or notice still waiting to go has not been ignored: nobody has it yet (issue 113)
            continue
        regulator, how = laws.regulator_name(request['law']), laws.REGULATOR[request['law']][1]
        why = ('recusou duas vezes e ignorou o aviso final' if 'final_notice' in request['answers'] and request.get('notice_due', 0) < clock.now() and request['state'] not in ('done', 'no_record') else
               ('nunca respondeu' if request['state'] == 'sent' else 'não atendeu o pedido') + ', mesmo depois de um lembrete' if waiting and request.get('reminded') and request['reminded'] + SILENCE_DAYS * clock.DAY < clock.now() else WALL_WHY if request['state'] == 'id_wall' else '')
        if why and regulator:
            out['complaints'].append({'ref': request['ref'], 'broker': broker['name'], 'why': why, 'regulator': regulator, 'how': how,
                                      'include': 'Uma captura de tela do formulário exigindo o documento, e o endereço dessa página.' if why == WALL_WHY else
                                      'Seu pedido original (' + clock.day(request['sent_at']) + '), tudo o que a empresa respondeu, e seu lembrete ou aviso final.'})
    return out


def routine(state, limit=20, send=False, read=False):
    """Everything that needs no decision from you, in one go: refresh the broker list, write the next letters,
    write reminders for brokers that are late, rebuild your pages, and send if you asked for that. Safe to run
    as often as you like and built to be put on a schedule; it never writes to the same broker twice."""
    person.need_profile(state)
    done = {'new_brokers': 0, 'letters_written': 0, 'forms_waiting': 0, 'reminders_written': 0, 'complaints_ready': 0, 'sent': [], 'notes': [], 'replies': [], 'complaints': []}
    try:
        done['new_brokers'] = roster.load_brokers(state)['new']
    except Exception as problem:  # the list you already have is still good
        done['notes'].append('A lista de empresas não foi atualizada: ' + (str(problem) or type(problem).__name__)[:120])
    done['letters_written'] = len(prepare(state, limit))
    prepare_forms(state, limit)
    if read:
        try:
            missing = []
            done['replies'] = [{'broker': item['broker'], 'meaning': item['meaning']} for item in inbound.inbox(state, missing=missing)]
            done['notes'].append(str(len(done['replies'])) + ' respostas novas lidas da sua caixa.')
            if missing:
                done['notes'].append(inbound.MISSING_FOLDERS + ', '.join(missing))
        except Exception as problem:  # whatever went wrong there, the rest of the run still happens
            done['notes'].append('Sua caixa de e-mail não foi lida: ' + (str(problem) or type(problem).__name__)[:200])
    chased = chase(state)
    done['forms_waiting'] = sum(1 for r in state['requests'].values() if records.form_waiting(r))
    done['reminders_written'], done['complaints_ready'] = len(chased['reminders']), len(chased['complaints'])
    done['complaints'] = [item['broker'] + ': ' + item['why'] for item in chased['complaints']]
    done['waiting_to_send'], done['send_page'], done['forms_page'] = len(records.unsent(state)), pages.write_send_page(state), pages.write_forms_page(state)
    if send:
        if not os.environ.get('LMD_SMTP_PASS'):
            done['notes'].append('Nada foi enviado: defina LMD_SMTP_PASS com sua senha de app para enviar de forma agendada, ou abra a página de envio.')
        else:
            done['sent'] = send_all(state, max(limit, 20))  # letters already waiting go out whatever today's limit for new ones
            done['waiting_to_send'] = len(records.unsent(state))
    return done


STATE_WORDS = {'id_wall': 'o único formulário exige documento', 'form': 'querem o formulário preenchido', 'draft': 'carta escrita, não enviada', 'sent': 'enviada, aguardando', 'acknowledged': 'disseram "recebido"', 'answered': 'você respondeu a desculpa',
               'answer_waiting': 'resposta escrita, não enviada', 'refused': 'recusou duas vezes', 'bounced': 'endereço não existe', 'done': 'dizem que apagaram', 'no_record': 'não têm nada'}


def status(state):
    counts, waiting = {}, {item['ref'] for item in state.get('mail', []) if item['label'].startswith('answer-')}
    for request in state['requests'].values():
        # An answer is given when it goes out, not when it is written: until then it waits on the send page.
        key = 'answer_waiting' if request['state'] == 'answered' and request['ref'] in waiting else request['state']
        counts[key] = counts.get(key, 0) + 1
    brokers = state['brokers']
    return {'voce': (state['profile'] or {}).get('name', ''), 'empresas_conhecidas': len(brokers), 'empresas_com_email': sum(1 for b in brokers.values() if b.get('email')),
            'pedidos': len(state['requests']), 'por_situacao': {STATE_WORDS[k]: v for k, v in sorted(counts.items())},
            'atrasados': sum(1 for r in state['requests'].values() if r['state'] in ('sent', 'acknowledged', 'answered') and r['due_at'] and r['due_at'] < clock.now()),
            'vendedores_de_contatos_profissionais': 'recebem cartas' if state.get('business') else 'não recebem cartas (rode "profissionais sim" para mudar)',
            'nota': 'Carta enviada não é exclusão. "Apagaram" quer dizer que a empresa disse isso.'}


def listing(state, text='', page=1, hide=False, size=50):
    """Every request on one line (issue 115): our reference, when it went, where it stands, the broker's own number for
    it once a reply gave one, and the company. By company, then by when the letter went. `hide` leaves the companies and
    their numbers out, for a list to share: the companies a person wrote to say a lot about that person."""
    want = str(text or '').strip().lower()
    company = lambda r: (state['brokers'].get(r['broker']) or {}).get('name', r['broker'])
    every = sorted(state['requests'].values(), key=lambda r: (company(r).lower(), r.get('sent_at') or 0, r['ref']))
    numbered = {key: n for n, key in enumerate(dict.fromkeys(r['broker'] for r in every), 1)}
    chosen = [r for r in every if want in company(r).lower()]
    pages = max(1, -(-len(chosen) // size))
    page = min(max(1, int(page or 1)), pages)
    rows = [{'ref': r['ref'], 'sent': clock.day(r['sent_at']) if r.get('sent_at') else '', 'state': STATE_WORDS.get(r['state'], r['state']),
             'theirs': ('registrado' if r.get('their_ref') else '') if hide else r.get('their_ref', ''),
             'company': 'empresa ' + str(numbered[r['broker']]) if hide else company(r)} for r in chosen[(page - 1) * size:page * size]]
    return {'requests': len(chosen), 'page': page, 'pages': pages, 'rows': rows}


def set_their_ref(state, ref, number):
    """The broker's own number for a request, given by hand: from a reply read somewhere else, or one the reader missed."""
    request = state['requests'].get(str(ref).strip())
    if not request:
        raise errors.Oops('Nenhum pedido com a referência ' + str(ref) + '. "lista" mostra todos.')
    number = ' '.join(str(number).split())
    if not number or len(number) > 60:
        raise errors.Oops('Informe o protocolo como eles escreveram, com até 60 caracteres.')
    request['their_ref'] = number
    records.log(request, 'Protocolo deles, informado à mão: ' + number + '.')
    return request


def record_sent(state, refs):
    if [str(ref).lower() for ref in refs] in (['all'], ['todos'], ['todas']):
        drafts = [r['ref'] for r in state['requests'].values() if r['state'] == 'draft' and r.get('via') != 'form']
        return mark_sent(state, drafts) + records.clear_mail(state, lambda item: True)
    return mark_sent(state, refs)
