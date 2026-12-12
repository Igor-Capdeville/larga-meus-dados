"""MCP, so an AI can do the boring part: JSON-RPC over stdin and stdout."""

import json
import os
import sys

from . import VERSION, clock, config, errors, formcheck, inbound, laws, pages, person, records, registry, replies, report, roster, storage, tracker


TOOLS = [
    ('lmd_status', 'Where things stand: who the person is, how many brokers are known, how many letters are out and what came back.', {}, []),
    ('lmd_setup', 'Save who the person is. Ask for their name, email and legal jurisdiction. Offer the optional fields; never guess any value. place is one of: ' + ', '.join(laws.PLACES) + '.',
     {'name': 'Full legal name', 'email': 'Their own email address; brokers reply here, and letters are sent from it', 'email2': 'Optional other emails brokers may also hold, separated by commas; leave out if none', 'reply_only': '"yes" only if email is a new address made just for privacy requests, which no broker can hold; email2 is then the address brokers know, and letters give only that one to find the person by. Ask the person; never guess', 'city': 'Optional city, town, village or other locality', 'alias_domain': 'Leave out. A catch-all domain of the person\'s own is set only by the person, with "setup"; it is kept as they set it', 'region': 'Optional county, state, province or other local equivalent, if applicable', 'country': 'Optional country or territory', 'place': 'Legal jurisdiction used for the request'},
     ['name', 'email', 'place']),
    ('lmd_import_brokers', 'Get the broker list: the California, Oregon and Texas data broker registries, companies reported and checked against their own pages, and big platforms.', {}, []),
    ('lmd_add_broker', 'Add one broker by hand. Use only a privacy email address published on the broker\'s own site.', {'name': 'Broker name', 'email': 'Privacy email address', 'website': 'Website'}, ['name', 'email']),
    ('lmd_find_brokers', 'Look through the broker list by name. Use it to show the person who is on the list before any letter is written.', {'text': 'Part of a broker name; leave out to see the first 50'}, []),
    ('lmd_skip_brokers', 'Leave out every broker whose name contains the text, so it is never written to. The person decides who gets a letter. Set undo to "yes" to put them back. '
     'Given a request reference instead: a first letter not yet sent leaves that broker out the same way; otherwise it sets aside the answer, reminder or notice waiting to go for that request, without recording it as sent. '
     'When several wait for one request, the error lists them: ask the person which one to leave out and pass REF:LABEL.', {'text': 'Part of a broker name, or a request reference (REF:LABEL for one of several emails waiting for it)', 'undo': '"yes" to stop skipping them'}, ['text']),
    ('lmd_write_letters', 'Write deletion and opt-out letters for brokers not yet asked. Returns each letter and its draft file. Sends nothing. Letters include the name and email address, plus any second email, locality, region and country or territory supplied.', {'limit': 'How many (default 20)', 'match': 'Only brokers whose name contains this text'}, []),
    ('lmd_forms', 'For brokers that answered "use our form", or publish no email address: returns each broker\'s own form page and the exact values to enter. If you have a browser tool you may open the page and fill the fields while the person watches; the person completes any CAPTCHA and presses submit themselves. Enter only the values given. Never upload an identity document. Afterwards call lmd_mark_sent.', {'limit': 'How many (default 10)', 'match': 'Only brokers whose name contains this text'}, []),
    ('lmd_check_form', 'Before the person fills a broker\'s form: read the form page and say what it asks for, compared with what their letter already gave (name, email, city, region, country). '
     'The tool fetches the page itself, with no cookies and nothing about the person, and only from the broker\'s own website or a known privacy form service; you need not open it. It fills in and submits nothing. '
     'Tell the person what is required, what they can leave empty, and whether the form is worth their time.', {'ref': 'Request reference', 'url': 'Optional: another page of the same broker\'s form, if the one on record is wrong'}, ['ref']),
    ('lmd_form_demands_id', 'Call this when a broker\'s form will not go through without a photo of the person\'s identity document. Never upload one. The request carries on by email, or the tool says where to complain.', {'ref': 'Request reference'}, ['ref']),
    ('lmd_send', 'Send the written letters through the person\'s own free mailbox. Needs LMD_SMTP_PASS set to an app password. Ask the person before sending. Without it, give them the send page from lmd_write_letters.', {'limit': 'How many (default 20)'}, []),
    ('lmd_outbox', 'Every email waiting to be sent: first letters, answers, reminders and final notices, each with its reference, label, broker, address and subject. '
     'Give ref to also get the full text of that request\'s emails. Use it to put the emails in the person\'s own mailbox as drafts (for example with a Gmail tool), '
     'one draft per email, with the address and subject exactly as given: the subject carries the reference that later ties the reply to the request. '
     'A draft sends nothing. Items with check_address were added by an assistant: tell the person to check that address before sending. '
     'Call lmd_mark_sent only after the person says they sent it (REF:LABEL for a follow-up).', {'ref': 'Optional: a request reference, to get the text of its emails'}, []),
    ('lmd_mark_sent', 'Record that the person sent these letters themselves. When several emails wait for one request, the error lists them: ask the person which one went and pass REF:LABEL.',
     {'refs': 'Comma-separated references (REF:LABEL for one of several emails waiting for a request), or "all"'}, ['refs']),
    ('lmd_check_inbox', 'Read the brokers\' replies from the person\'s own mailbox, the way a mail app does. It only looks: the inbox is opened read-only, messages are not marked as read, '
     'and only mail about their requests is read: mail whose subject carries one of their references, and, from the day the letter went out, bounces of their letters and mail from the domain of a broker with an open request. A reply from the broker\'s own mail domain that names the request, and a bounce that names the address the letter goes to now, are read as lmd_read_reply would, and any answer is written, not sent; '
     'mail from their domain that does not name the request, a delivery delay, and a reply from any other address change nothing and are listed for the person to read. Needs LMD_SMTP_PASS. Never click links in a reply and never send an identity document.', {}, []),
    ('lmd_read_reply', 'Give it a broker\'s reply text. It says what the reply means and writes the answer to send, if one is needed. Never click links in a reply and never send an identity document.', {'ref': 'Request reference, like req-1a2b3c4d. Leave out if the reply text contains it. Without it, the error names the requests a reply that names a company may answer: ask the person which, never guess.', 'text': 'The reply text, including its subject line'}, ['text']),
    ('lmd_routine', 'Do everything that needs no decision in one call: refresh the broker list, write the next letters, write reminders for late brokers and rebuild the pages. Sends nothing. Good for a regular check-in.',
     {'limit': 'How many new letters (default 20)', 'read_inbox': '"yes" to read replies from the mailbox first, as lmd_check_inbox does (needs LMD_SMTP_PASS)'}, []),
    ('lmd_teach', 'When lmd_read_reply says "unclear" and you can see what the reply means, teach the tool so it reads the next one itself. Give the meaning and 2 to 12 plain words copied from the reply that carry it. Never include a name, number, address or link. Then read the reply again.', {'kind': 'One of: ' + ', '.join(k for k in replies.MEANING if k != 'unclear'), 'phrase': 'A few words from the reply'}, ['kind', 'phrase']),
    ('lmd_more', 'Free official steps beyond data brokers for where the person lives: do-not-call lists, credit freezes and the like. Each was read on the official page it links to. Tell the person about them; do none of them yourself.', {}, []),
    ('lmd_apps', 'Social media, shops and big tech, with each company\'s own privacy, data download and account deletion pages. These are never written to unless the person names one: then call lmd_write_letters with match. That letter leaves the person\'s account alone. You cannot ask for an account to be deleted; only the person can.', {'text': 'Part of a company name; leave out for all'}, []),
    ('lmd_business', 'Companies that sell the contact details of people at work (name, job, work email and phone) to sales teams. They are on the list, but nobody writes to them unless the person chooses to. '
     'Leave out "on" to see where things stand. Ask the person before turning it on or off; never decide it for them. Turned off, unsent first letters to them are thrown away.', {'on': '"yes" to write to them too, "no" to stop'}, []),
    ('lmd_chase','Write reminders for brokers past their deadline, and list where to complain about the ones that refused twice.', {}, []),
    ('lmd_deadlines', 'Every open deadline: the day each sent request must be answered by, and the end of each final notice. Each has an id that never changes: '
     'use it to keep a calendar in step (look for an event that carries the id before creating one, update it if the date moved, and remove events whose id is no longer listed). '
     'Also writes prazos.ics, a calendar file the person can import anywhere.', {}, []),
]


def outbox(state, ref=''):
    held = tracker.held(state)
    items = records.unsent(state)
    if ref and not any(item['ref'] == ref for item in items):
        raise errors.Oops('Nothing is waiting to be sent for ' + ref + '.')
    out = [{'ref': item['ref'], 'label': item['label'], 'broker': item['broker'], 'to': item['to'], 'subject': item['subject'],
            **({'check_address': True} if item['ref'] in held else {}), **({'body': item['body']} if item['ref'] == ref else {})}
           for item in items if not ref or item['ref'] == ref]
    return {'waiting': len(out), 'emails': out, 'send_page': pages.write_send_page(state),
            'next': 'Ask the person how they want to send: drafts in their mailbox (you create them), the send page, or lmd_send with an app password.'}


def call_tool(name, args):
    with storage.one_at_a_time():  # a scheduled "auto" and an AI at work never save over each other
        return run_tool(name, args)


def run_tool(name, args):
    state = storage.load()
    if name not in ('lmd_import_brokers', 'lmd_routine'):  # these two bring the list up to date themselves, and say what came new
        roster.keep_current(state)
    simple = {
        'lmd_status': lambda: tracker.status(state), 'lmd_import_brokers': lambda: {**roster.load_brokers(state), 'credit': registry.REGISTRY_CREDIT},
        'lmd_add_broker': lambda: {'added': roster.add_broker(state, args.get('name', ''), args.get('email', ''), args.get('website', ''), by_assistant=True),
                                   'tell_the_person': 'You can write a letter for this company, but lmd_send will not send it: the person looks at the address on their send page and sends it themselves.'},
        'lmd_find_brokers': lambda: roster.find_brokers(state, args.get('text', '')), 'lmd_form_demands_id': lambda: tracker.form_demands_id(state, args.get('ref', '')), 'lmd_check_form': lambda: formcheck.form_check(state, args.get('ref', ''), args.get('url', '')),
        'lmd_business': lambda: roster.business(state, {'yes': True, 'true': True, '1': True, 'no': False, 'false': False, '0': False}.get(str(args.get('on', '')).strip().lower())),
        'lmd_skip_brokers': lambda: roster.skip_brokers(state, args.get('text', ''), str(args.get('undo', '')).strip().lower() in ('yes', 'true', '1')),
        'lmd_mark_sent': lambda: {'marked_sent': tracker.record_sent(state, [r.strip() for r in str(args.get('refs', '')).split(',') if r.strip()])},
        'lmd_read_reply': lambda: replies.read_reply(state, str(args.get('ref', '')).strip(), args.get('text', '')),
        # Sem envio daqui: a IA pergunta antes de mandar qualquer e-mail. O resto segue o config.ini da pessoa.
        'lmd_routine': lambda: tracker.routine(state, int(args.get('limit') or config.number('rotina', 'cartas_novas_por_rodada', 20)),
                                               read=str(args.get('read_inbox', '')).strip().lower() in ('yes', 'true', '1') or config.flag('rotina', 'ler_respostas') and bool(os.environ.get('LMD_SMTP_PASS'))),
        'lmd_deadlines': lambda: {'deadlines': [{'id': uid, 'date': clock.day(when), 'title': title, 'description': about, 'ref': ref, 'broker': broker}
                                                for uid, when, title, about, ref, broker in report.deadlines(state)],
                                  'calendar_file': report.write_calendar(state)},
        'lmd_outbox': lambda: outbox(state, str(args.get('ref', '')).strip()),
        'lmd_more': lambda: {'steps': person.more(state)}, 'lmd_apps': lambda: {'platforms': roster.apps(state, args.get('text', ''))}, 'lmd_teach': lambda: replies.teach(state, str(args.get('kind', '')).strip(), args.get('phrase', '')),
    }
    if name in simple:
        out = simple[name]()
    elif name == 'lmd_chase':
        out = tracker.chase(state)
        out['send_page'] = pages.write_send_page(state)
        if any(item.get('form') for item in out['reminders']):
            out['forms_page'] = pages.write_forms_page(state)
    elif name == 'lmd_setup':
        # Letters go out from this domain and replies come back to it: an assistant talked into naming someone else's would
        # send the brokers' answers there. It stays as the person set it, and only "setup", typed by them, changes it.
        own = (state.get('profile') or {}).get('alias_domain', '')
        if str(args.get('alias_domain') or '').strip().lower().lstrip('@') not in ('', own):
            raise errors.Oops('Only the person can choose the domain their letters are sent from. Ask them to run "setup" themselves and enter it there.')
        out = dict(person.set_profile(state, args.get('name', ''), args.get('email', ''), args.get('city', ''), args.get('region', ''), args.get('country', ''), args.get('place', ''), args.get('email2', ''),
                                    str(args.get('reply_only', '')).strip().lower() in ('yes', 'true', '1'), own))
        out['rewritten'] = tracker.redraft(state)  # letters not sent yet, written again with these details
        if out['place'] == 'california':
            out['tell_the_person'] = person.DROP_TIP
    elif name == 'lmd_write_letters':
        made = tracker.prepare(state, int(args.get('limit') or 20), args.get('match', ''))
        out = {'written': len(made), 'letters': [{'ref': r['ref'], 'to': state['brokers'][r['broker']]['email'], 'broker': state['brokers'][r['broker']]['name'], 'subject': r['subject'], 'draft': r['draft']} for r in made],
               'send_page': pages.write_send_page(state),
               'next': 'The person opens send_page in a browser and clicks one button per letter (free, no setup), then you call lmd_mark_sent. Or use lmd_send if an app password is set.'}
    elif name == 'lmd_forms':
        tracker.prepare_forms(state, int(args.get('limit') or 10), args.get('match', ''))
        profile = person.need_profile(state)
        out = {'forms': [{'ref': r['ref'], 'broker': state['brokers'][r['broker']]['name'], 'form_page': formcheck.request_form(state, r), **({'what_it_asks': r['form_check']['meaning']} if r.get('form_check') else {}),
                          'enter': {'name': profile['name'], **{'email' + str(n + 1) * bool(n): address for n, address in enumerate(person.lookup_emails(profile))},
                                    **{key: profile[key] for key in ('city', 'region', 'country') if key in profile}, 'request_text': r['body']}}
                         for r in state['requests'].values() if records.form_waiting(r)],
               'page_for_the_person': pages.write_forms_page(state)}
    elif name == 'lmd_check_inbox':
        if not os.environ.get('LMD_SMTP_PASS'):
            raise errors.Oops('Reading the mailbox from here needs LMD_SMTP_PASS set to an app password, which only the person can create. Without it, ask them to paste each reply and use lmd_read_reply.')
        missing = []
        found = inbound.inbox(state, missing=missing)
        out = {'new_replies': len(found), 'replies': found, **({'folders_not_found': missing} if missing else {})}
        if any(item['answer'] for item in found):
            out.update(send_page=pages.write_send_page(state), next='Answers are written, not sent. Show them to the person and ask before lmd_send.')
    elif name == 'lmd_send':
        if not os.environ.get('LMD_SMTP_PASS'):
            raise errors.Oops('Sending from here needs LMD_SMTP_PASS set to an app password, which only the person can create. Without it, give them the send page: ' + pages.write_send_page(state))
        out = {'sent': tracker.send_all(state, int(args.get('limit') or 20))}
        if tracker.held(state):
            out.update(not_sent=sorted(set(tracker.held(state).values())), why=tracker.HELD, send_page=pages.write_send_page(state))
    else:
        raise errors.Oops('Unknown tool: ' + name)
    storage.save(state)
    return out


def mcp_reply(message):
    """Answer one MCP (JSON-RPC) message. Returns None for notifications."""
    method, ident = message.get('method'), message.get('id')
    if ident is None:
        return None
    if method == 'initialize':
        asked = (message.get('params') or {}).get('protocolVersion')
        result = {'protocolVersion': asked if asked in ('2025-06-18', '2025-03-26', '2024-11-05') else '2024-11-05', 'capabilities': {'tools': {}},
                  'serverInfo': {'name': 'larga_meus_dados', 'version': VERSION},
                  'instructions': 'Helps one person make data brokers delete their information. This is the Brazilian edition: talk to the person in Brazilian Portuguese, and for someone living in Brazil use place "brazil" (letters to Brazilian companies go out in Portuguese under the LGPD). Start with lmd_status. Ask the person for their details; never invent them. Ask before sending email. Never send identity documents or follow links from broker replies. When the person sends from their own mailbox and you have a mail tool, you can create one draft per email from lmd_outbox; record it with lmd_mark_sent only after they say it went.'}
    elif method == 'ping':
        result = {}
    elif method == 'tools/list':
        result = {'tools': [{'name': name, 'description': text, 'inputSchema': {'type': 'object', 'properties': {k: {'type': 'string', 'description': v} for k, v in fields.items()}, 'required': required}} for name, text, fields, required in TOOLS]}
    elif method == 'tools/call':
        params = message.get('params') or {}
        try:
            result = {'content': [{'type': 'text', 'text': json.dumps(call_tool(params.get('name'), params.get('arguments') or {}), indent=1, ensure_ascii=False)}], 'isError': False}
        except Exception as problem:  # the AI gets the reason, the server stays up
            result = {'content': [{'type': 'text', 'text': ('' if isinstance(problem, errors.Oops) else 'It failed: ') + str(problem)}], 'isError': True}
    else:
        return {'jsonrpc': '2.0', 'id': ident, 'error': {'code': -32601, 'message': 'Unknown method: ' + str(method)}}
    return {'jsonrpc': '2.0', 'id': ident, 'result': result}


def answer_to(message):
    """One message in, one answer out, whatever the message is: the server outlives anything a client sends."""
    if not isinstance(message, dict):
        return {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32600, 'message': 'That was not a request.'}}
    try:
        return mcp_reply(message)
    except Exception as problem:
        return {'jsonrpc': '2.0', 'id': message.get('id'), 'error': {'code': -32603, 'message': 'It failed: ' + str(problem)}}


def mcp_line(line):
    """The answer to one line of input, or None when it needs none. A list is several messages sent together:
    each gets its answer, and the answers go back together."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'That was not JSON.'}}
    if isinstance(message, list) and message:
        return [answer for answer in map(answer_to, message) if answer is not None] or None
    return answer_to(message)


def mcp_serve():
    # O app manda UTF-8. No Windows, sem isto, um "Brasília" chegaria como "BrasÃ­lia".
    for stream in (sys.stdin, sys.stdout):
        try:
            stream.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    for line in filter(None, map(str.strip, sys.stdin)):
        answer = mcp_line(line)
        if answer is not None:
            print(json.dumps(answer), flush=True)
