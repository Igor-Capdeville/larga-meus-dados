"""A página de envio e a página de formulários: HTML simples com botões de copiar, sem configuração."""

import html
import urllib.parse

from . import formcheck, person, records, storage


def refresh_pages(state):
    """A page that was written once is written again whenever what it shows changes, so it never offers a letter
    that already went out, or one with details you have since changed."""
    if state.get('profile'):
        for name, write in (('send.html', write_send_page), ('forms.html', write_forms_page)):
            if (storage.home() / 'outbox' / name).exists():
                write(state)


# The copy buttons. Browsers differ: the modern clipboard can be missing or refused, so there is an older method
# behind it, and if both fail the button says so and the letter is right there to select by hand.
COPY_SCRIPT = ('<script>document.addEventListener("click",function(e){var b=e.target,v=b.getAttribute&&b.getAttribute("data-copy");if(v===null||v===undefined)return;'
               'function done(){b.textContent="Copiado"}'
               'function old(){var t=document.createElement("textarea");t.value=v;t.setAttribute("readonly","");t.style.position="fixed";t.style.top="0";t.style.opacity="0";'
               'document.body.appendChild(t);t.select();var ok=false;try{ok=document.execCommand("copy")}catch(x){}document.body.removeChild(t);'
               'if(ok)done();else b.textContent="Não deu para copiar. Selecione o texto abaixo."}'
               'if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(v).then(done,old);else old();});</script>')


def gmail_link(to, subject, body):
    return 'https://mail.google.com/mail/?view=cm&fs=1&to=' + urllib.parse.quote(to) + '&su=' + urllib.parse.quote(subject) + '&body=' + urllib.parse.quote(body)


def write_send_page(state):
    """One page with every unsent email: a button that opens it in your mail program, and copy buttons if that fails.
    Free, works with any mailbox, needs no password and no setup."""
    cards, e, items = [], html.escape, records.unsent(state)
    follow_ups = [item['ref'] for item in items if item['label'] != 'request']
    for item in items:
        to, subject, body = item['to'], item['subject'], item['body']
        link, paste = mail_link(to, subject, body)
        # A mail link cannot choose the From address, and the letter says which one it is written from
        sender = person.for_broker(state['profile'], state['brokers'][state['requests'][item['ref']]['broker']])['email']
        own = '' if sender == state['profile']['email'] else '<p><b>De:</b> ' + e(sender) + ' <button data-copy="' + e(sender) + '">Copiar remetente</button></p>'
        kind = '' if item['label'] == 'request' else ' <small>' + e(records.mail_label(item['label'])) + '</small>'
        # Several emails for one request: REF:LABEL is what sent and skip take for this one.
        name = item['ref'] + (':' + item['label'] if follow_ups.count(item['ref']) > 1 and item['label'] != 'request' else '')
        cards.append('<section><h2>' + e(item['broker']) + ' <small>' + e(name) + '</small>' + kind + '</h2>'
                     + own + '<p><a class="go" href="' + e(link) + '">Abrir no meu app de e-mail</a> '
                     '<a class="go" href="' + e(gmail_link(to, subject, body)) + '" target="_blank" rel="noopener">Abrir no Gmail</a></p>'
                     + ('<p><strong>Esta carta é longa demais para alguns apps de e-mail abrirem de uma vez.</strong> Se abrir vazia, aperte Copiar carta e cole.</p>' if paste else '') +
                     '<p>Ou copie e cole: <button data-copy="' + e(to) + '">Copiar endereço</button> <button data-copy="' + e(subject) + '">Copiar assunto</button> '
                     '<button data-copy="' + e(body) + '">Copiar carta</button></p><pre>' + e(body) + '</pre></section>')
    return write_page('send.html', 'Cartas para enviar', 'cartas para enviar', 'Cada botão abre uma carta pronta no seu próprio e-mail. Clique em enviar e volte para a próxima. '
                      'Se "Abrir no meu app de e-mail" não fizer nada, use os botões de copiar e cole a carta no e-mail que você usa no navegador. '
                      'Quando terminar, rode <code>enviados todos</code> para o prazo começar a correr (no menu: &quot;' + MENU_SEND + '&quot;, depois sim). Para deixar uma de fora, rode antes <code>pular</code> com a referência dela.', cards)


PAGE = ('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s</title>'
        '<style>html{background:#fff;color-scheme:light}body{background:#fff;color:#000;font:16px/1.5 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem}section{border-top:2px solid #000;padding:1rem 0}'
        'pre{white-space:pre-wrap;background:#f4f4f4;padding:1rem}small{font-weight:400;color:#555}.go,button{display:inline-block;margin:.2rem .3rem .2rem 0;padding:.5rem .8rem;'
        'border:2px solid #000;background:#fff;color:#000;text-decoration:none;font:inherit;cursor:pointer}.go{background:#000;color:#fff}</style><h1>%d %s</h1><p>%s</p>%s')


def write_page(name, title, heading, intro, cards):
    storage.outbox(name).write_text(PAGE % (title, len(cards), heading, intro, ''.join(cards)) + COPY_SCRIPT, encoding='utf-8')
    return str(storage.outbox(name))


def mailto(to, subject, body):
    return 'mailto:' + urllib.parse.quote(to) + '?subject=' + urllib.parse.quote(subject) + '&body=' + urllib.parse.quote(body)


MAILTO_LIMIT = 1900  # some mail programs cut a longer link short, and a letter cut in half is worse than none
# O item do menu que registra o que você enviou por estas páginas; quem está no menu não digita "enviados" (issue #96).
MENU_SEND = 'Enviar as cartas revisadas por e-mail'


def mail_link(to, subject, body):
    """The link behind "Open in my mail app". Returns it and whether the letter has to be pasted in by hand."""
    full = mailto(to, subject, body)
    if len(full) <= MAILTO_LIMIT:
        return full, False
    return 'mailto:' + urllib.parse.quote(to) + '?subject=' + urllib.parse.quote(subject), True


def write_forms_page(state):
    profile, cards, e = person.need_profile(state), [], html.escape
    location_buttons = ''.join('<button data-copy="' + e(profile[key]) + '">Copiar ' + label + '</button> '
                               for key, label in (('city', 'cidade'), ('region', 'estado'), ('country', 'país'))
                               if profile.get(key))
    for request in state['requests'].values():
        if not records.form_waiting(request):
            continue
        broker = state['brokers'][request['broker']]
        kind = ' <small>lembrete</small>' if request.get('reminded') else ''
        cards.append('<section><h2>' + e(broker['name']) + ' <small>' + e(request['ref']) + '</small>' + kind + '</h2>'
                     '<p><a class="go" href="' + e(formcheck.request_form(state, request)) + '" target="_blank" rel="noopener noreferrer">Abrir o formulário deles</a></p>'
                     + ('<p><b>O que ele pede:</b> ' + e(request['form_check']['meaning']) + '</p>' if request.get('form_check') else '') +
                     '<p>Cole o que precisar: <button data-copy="' + e(profile['name']) + '">Copiar nome</button> '
                     + ''.join('<button data-copy="' + e(address) + '">Copiar ' + 'outro ' * bool(n) + 'e-mail</button> ' for n, address in enumerate(person.lookup_emails(profile)))
                     + location_buttons + '<button data-copy="' + e(request['body']) + '">Copiar texto do pedido</button></p>'
                     '<pre>' + e(request['body']) + '</pre></section>')
    return write_page('forms.html', 'Formulários para preencher', 'empresas que se escondem atrás de um formulário', 'Estas não atendem por e-mail, então você preenche o formulário delas. Abra, escolha "excluir" e "não vender nem compartilhar" (ou "eliminação" e "oposição"), '
                      'cole seus dados, resolva o CAPTCHA e envie. Dê a elas só o que está nesta página. Se um formulário exigir foto do seu documento, feche a aba '
                      'e rode <code>semdoc</code> com aquela referência: o pedido segue sem o formulário. '
                      'Quando terminar, rode <code>enviados</code> com as referências que você enviou (no menu: &quot;' + MENU_SEND + '&quot;, depois sim).', cards)
