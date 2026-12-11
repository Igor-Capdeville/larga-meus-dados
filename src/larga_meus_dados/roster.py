"""Your copy of the broker list: who is on it, who you skip, and what changed since your copy was made."""

import json
import secrets

from . import addresses, clock, errors, person, records, registry, templates


def import_registry(state, text=None):
    """With text: read one California registry file (used by the tests). Without: fetch every source."""
    if text is None:
        return load_brokers(state)
    found = registry.read_registry(text)
    if len(found) < 20:
        raise errors.Oops('O registro devolveu quase nada, então nada foi importado.')
    return take(state, found)


def take(state, found):
    added = sum(1 for key in found if key not in state['brokers'])
    for key, broker in found.items():
        state['brokers'][key] = {**state['brokers'].get(key, {}), **broker}
    state['lists'] = registry.shipped()  # the lists this copy was brought up to date with: see keep_current
    # A company the list now reaches only through its own page gets each first letter still waiting for it as a form sheet,
    # so no letter is left addressed to nobody.
    for request in state['requests'].values():
        broker = found.get(request['broker'])
        if broker and not broker['email'] and addresses.form_url(broker) and request['state'] == 'draft' and request.get('via') != 'form':
            request.pop('draft', None)
            request.update(via='form', subject=templates.law_name(request['law'], broker) + ' [' + request['ref'] + ']', body=templates.form_text(person.need_profile(state), request['law'], request['ref'], broker))
            records.log(request, 'A lista agora traz só o formulário deles: escrito como texto para formulário.')
    return {'in_registry': len(found), 'new': added, 'with_email': sum(1 for b in found.values() if b['email'])}


def load_brokers(state):
    """Get the broker list: live from every registry, with the copy shipped with this tool standing in for any
    registry that cannot be reached."""
    shipped = json.loads(registry.BUNDLED_LIST.read_text(encoding='utf-8')) if registry.BUNDLED_LIST.exists() else {}
    data, problems = registry.gather(shipped, conditional=False)
    found = registry.usable(data['brokers'])
    if not found:
        raise errors.Oops('Nenhum registro respondeu e não há lista embutida. Verifique sua conexão e tente de novo.')
    live = [source for source in registry.SOURCES if source['url']]
    where = 'o registro online e a lista que acompanha a ferramenta' if len(problems) < len(live) else 'a lista que acompanha a ferramenta'
    taken = take(state, found)
    gone = {key: broker.get('same_as', '') for key, broker in data['brokers'].items() if broker.get('same_as')}
    gone.update({key: '' for key in registry.corrections().get('left_out', {}) if key not in gone})
    dropped = forget(state, gone)
    unwanted_business(state)  # a company the list now marks as a seller of work contacts: its unsent first letter goes, unless turned on
    return {**taken, 'dropped': dropped, 'from': where}


def keep_current(state):
    """Issue 104: your copy of the list is what letters are written from and sent to, and only "brokers" and "auto" used
    to bring it up to date. Someone who updated the tool and went on with "letters" and "send" kept writing to addresses
    the new lists had found dead. Now the copy is brought up to date first, whenever outdated() says so."""
    if outdated(state):
        try:
            load_brokers(state)
        except Exception:  # the copy you have still works, and the next run tries again
            pass
    return state


def outdated(state):
    """Whether your copy of the list must be brought up to date before this run uses it. Bringing it up to date
    downloads California's registry again (the other lists come with the tool), so it costs a few seconds and a
    connection. state['lists'] is registry.shipped() as it was when the copy was last brought up to date, if ever:
    a copy made by a version older than this fix has none. state['brokers'] is empty before the first list, and holds
    only keys starting 'me-' when the person added brokers by hand ("add") and never loaded the list."""
    # After a change of lists only, never on a timer: corrections (a dead address and its replacement, a company left out)
    # live in more_brokers.json and arrive only with the tool, and "brokers" or "auto" fetch California's registry whenever asked.
    return any(not key.startswith('me-') for key in state['brokers']) and state.get('lists') != registry.shipped()


def forget(state, gone):
    """A company found to be one already listed, or left out on purpose, after your copy of the list was made leaves
    your copy too, so it is not written to twice. A letter for it not yet sent is thrown away. One that already went out
    keeps the broker's record, for its replies, and marks the company it is one with as asked."""
    dropped = 0
    for key, same in sorted(gone.items()):
        if key not in state['brokers']:
            continue
        for ref in [ref for ref, r in state['requests'].items() if r['broker'] == key and r['state'] == 'draft' and not r['sent_at']]:
            del state['requests'][ref]
        if any(r['broker'] == key for r in state['requests'].values()):
            if same:
                state['brokers'][key]['same_as'] = same
        else:
            del state['brokers'][key]
            dropped += 1
    return dropped


def add_broker(state, name, email, website='', by_assistant=False):
    """A company on no list. One an AI assistant adds is `unseen`: its letter carries your name, email and city to an address
    nobody has checked, so the tool never sends it on its own. It waits on your send page, where you see the address and
    press send yourself; adding the same address yourself ("add") says you have seen it."""
    name, email = ' '.join(addresses.printable(name).split())[:200], addresses.clean_email(email)
    if not name or not email:
        raise errors.Oops('Uma empresa precisa de um nome e de um e-mail de privacidade.')
    if not by_assistant:
        for key, broker in state['brokers'].items():
            if broker.get('unseen') and broker.get('email') == email:
                del broker['unseen']
                return key
    key = 'me-' + secrets.token_hex(4)
    state['brokers'][key] = {'name': name, 'email': email, 'website': str(website).strip(), 'rights_url': '', 'source': 'adicionada por um assistente' if by_assistant else 'adicionada por você', **({'unseen': True} if by_assistant else {})}
    return key


def apps(state, text=''):
    """Social media, shops and big tech. Nothing is ever written to one of these unless you name it: letters --match NAME.
    That letter leaves your account alone. With --everything it asks for all of it, account included; download your data first."""
    return [{'nome': b['name'], 'carta': 'cartas --match "' + b['name'] + '"' if b.get('email') else 'não divulgam e-mail de privacidade; use a página deles', 'pagina_de_privacidade': addresses.form_url(b),
             'baixe_seus_dados_antes': b.get('export_url', ''), 'encerre_a_conta_voce_mesmo': b.get('delete_url', '')}
            for key, b in sorted(state['brokers'].items(), key=lambda item: item[1]['name'].lower()) if key.startswith('app-') and str(text).strip().lower() in b['name'].lower()]


def find_brokers(state, text='', limit=50):
    """Look through the list by name, so you can see who is on it before you write to anyone."""
    skipped, want = set(state.get('skip', [])), str(text).strip().lower()
    went = lambda r: r['state'] != 'draft' or bool(r['sent_at'])
    # A first letter or form sheet only written still waits on your send or forms page. Sorted, so that a request that
    # went out has the last word for its broker.
    asked = {r['broker']: 'já recebeu pedido' if went(r) else 'texto para formulário escrito, não enviado' if r.get('via') == 'form' else 'carta escrita, não enviada'
             for r in sorted(state['requests'].values(), key=went)}
    later = 'ainda sem pedido' if state.get('business') else 'vende contatos profissionais; só recebe carta depois de "profissionais sim"'
    letters = {}  # issue 115: the reference a reply needs, when the broker rewrote the subject line
    for r in sorted(state['requests'].values(), key=lambda r: r.get('sent_at') or 0):
        letters.setdefault(r['broker'], []).append({'ref': r['ref'], 'state': r['state'], 'sent': clock.day(r['sent_at']) if r.get('sent_at') else '', 'theirs': r.get('their_ref', '')})
    found = [{'name': b['name'], 'email': b.get('email', ''), 'website': b.get('website', ''), 'from': b.get('source', ''),
              'status': 'pulada por você' if key in skipped else asked.get(key, later if b.get('business') else 'ainda sem pedido'), 'requests': letters.get(key, [])}
             for key, b in sorted(state['brokers'].items(), key=lambda item: item[1]['name'].lower()) if want in b['name'].lower()]
    return {'matching': len(found), 'brokers': found[:limit]}


WORK_CONTACTS = ('Algumas empresas vendem dados de contato profissional (nome, cargo, e-mail e telefone do trabalho) para equipes de vendas. '
                 'Elas estão na lista, mas ninguém escreve para elas sem escolher. Ligue se um endereço de trabalho seu pode estar numa lista dessas.')


def business(state, on=None):
    """Companies that sell work contacts (issue #94): say where things stand, or turn letters to them on or off.
    Turned off, a first letter written for one of them and not yet sent is thrown away, as skip does; one that went out carries on."""
    if on is not None:
        state['business'] = bool(on)
    if on is False:
        unwanted_business(state)
    return {'written_to': bool(state.get('business')), 'companies': sum(1 for b in state['brokers'].values() if b.get('business') and not b.get('same_as')), 'what': WORK_CONTACTS}


def unwanted_business(state):
    """Unless the person turned work-contact sellers on, a first letter to one that nobody has seen yet is thrown away:
    after "business off", and after a list update marks a company already on their list as one. Returns how many."""
    if state.get('business'):
        return 0
    gone = [ref for ref, r in state['requests'].items() if state['brokers'].get(r['broker'], {}).get('business') and r['state'] == 'draft' and not r['sent_at']]
    for ref in gone:
        del state['requests'][ref]
    return len(gone)


def skip_brokers(state, text, undo=False):
    """Leave brokers out. You decide who gets a letter: a broker you skip is never written to, and a letter
    already written for it but not yet sent is thrown away. Given a request's reference instead: a first letter not yet
    sent leaves that one broker out the same way; after that, it sets aside only the answer, reminder or notice written
    for that request and not yet sent, and does not count it as sent. REF:LABEL sets aside one of several."""
    want = str(text).strip().lower()
    ref, label = want.partition(':')[::2]
    request = state['requests'].get(ref)
    if request and (label or request['state'] != 'draft' or request['sent_at']):
        return {'set_aside': records.clear_mail(state, records.follow_up(state, ref, label, 'pular'), sent=False)}
    if not want:
        raise errors.Oops('Diga quais empresas: uma palavra do nome delas.')
    keys = [request['broker']] if request else [key for key, b in state['brokers'].items() if want in b['name'].lower()]
    skipped = set(state.get('skip', []))
    skipped = skipped - set(keys) if undo else skipped | set(keys)
    state['skip'] = sorted(skipped)
    if not undo:
        for ref in [ref for ref, r in state['requests'].items() if r['broker'] in keys and r['state'] == 'draft' and not r['sent_at']]:
            del state['requests'][ref]
        records.clear_mail(state, lambda item: item['ref'] in state['requests'] and state['requests'][item['ref']]['broker'] in keys, sent=False)
    return {'brokers': sorted(state['brokers'][key]['name'] for key in keys), 'skipped_now': not undo}
