"""As cartas: primeiros pedidos, lembretes, respostas às desculpas e o aviso final.

Uma empresa brasileira recebe tudo em português, citando a LGPD. Uma empresa de fora recebe a carta em inglês, como
na ferramenta original, citando a lei de onde você mora."""

from . import addresses, clock, errors, laws, person


def portuguese(broker, law):
    """A carta vai em português quando quem mora no Brasil escreve a uma empresa brasileira."""
    if law != 'lgpd' or not broker:
        return False
    if 'brazil' in (broker.get('only') or ()):
        return True
    domain = addresses.email_domain(broker.get('email') or '') or str(broker.get('website') or '').lower()
    return domain.rstrip('/').endswith('.br') or '.br/' in domain


def law_name(law, broker=None):
    return laws.LAW_NAME_PT if portuguese(broker, law) else laws.LAW_NAME[law]


def law_text(law, broker=None):
    if not portuguese(broker, law):
        return laws.LAW_TEXT[law]
    return laws.LAW_TEXT_PT + (' ' + laws.POSITIVO_PT if broker.get('positivo') else '')


def details(profile, pt=False):
    location = where(profile)
    emails = person.lookup_emails(profile)
    if pt:
        return ['  Nome completo: ' + profile['name'], '  E-mail: ' + emails[0]] + ['  Outro e-mail: ' + address for address in emails[1:]] + ['  Localidade (sem endereço): ' + location] * bool(location)
    return ['  Full legal name: ' + profile['name'], '  Email address: ' + emails[0]] + ['  Other email address: ' + address for address in emails[1:]] + ['  Location (no street address): ' + location] * bool(location)


def where(profile):
    return ', '.join(profile[key] for key in ('city', 'region', 'country') if profile.get(key))


BROKER_ASK = 'This request covers all records you hold about me, not just a single listing. Please locate only records matching me and the details below; do not affect people who share my name. Delete matching personal information, opt me out of its sale or sharing, and keep only the minimum suppression record needed to prevent re-listing. If you hold no matching record, please confirm that.'
BROKER_ASK_PT = ('Este pedido abrange todos os registros que vocês mantêm sobre mim, não apenas um cadastro ou uma página. Localizem somente os registros que correspondem a mim e aos dados abaixo; '
                 'não afetem pessoas com o mesmo nome. Eliminem os dados correspondentes, deixem de vendê-los, compartilhá-los ou exibi-los em consultas, e mantenham apenas o registro mínimo '
                 'necessário para que eu não volte a ser incluído. Se não houver nenhum registro meu, por favor confirmem.')
# Uma plataforma não é um data broker: você provavelmente tem conta nela. Por padrão, a carta preserva a conta.
APP_KEEP = 'I am limiting this request. I hold or may hold an account with you, and I am not asking you to close it or to delete what I keep in it. Please apply the request above to the personal information you hold about me outside that account, such as information obtained from other companies, from other websites and apps, or from other people, and to any sale, sharing or use of my personal information for targeted advertising. If you hold nothing of that kind, please confirm that.'
APP_ALL = 'This request covers everything: any account registered to the email address below, everything in it, and any other personal information you hold about me. I understand that this closes the account and cannot be undone. If you need me to confirm it from inside the account, tell me how.'
APP_KEEP_PT = ('Estou limitando este pedido. Tenho ou posso ter uma conta com vocês, e não estou pedindo que a encerrem nem que apaguem o que guardo nela. Apliquem o pedido acima aos dados pessoais '
               'sobre mim que vocês mantêm fora dessa conta, como dados obtidos de outras empresas, de outros sites e aplicativos ou de outras pessoas, e a qualquer venda, compartilhamento ou uso '
               'dos meus dados para publicidade direcionada. Se não houver nada desse tipo, por favor confirmem.')
APP_ALL_PT = ('Este pedido abrange tudo: qualquer conta registrada no e-mail abaixo, tudo o que há nela e quaisquer outros dados pessoais que vocês mantêm sobre mim. Entendo que isso encerra a conta '
              'e não pode ser desfeito. Se precisarem que eu confirme de dentro da conta, digam como.')


def first_letter(profile, broker, law, ref, everything=None):
    if portuguese(broker, law):
        subject = laws.LAW_NAME_PT + ' - ' + profile['name'] + ' [' + ref + ']'
        body = '\n\n'.join([
            'Ao(À) Encarregado(a) pelo Tratamento de Dados Pessoais da ' + broker['name'] + ',',
            'Eu sou ' + profile['name'] + '. Este é um pedido meu, sobre os meus próprios dados pessoais, na condição de titular.',
            law_text(law, broker),
            BROKER_ASK_PT if everything is None else APP_ALL_PT if everything else APP_KEEP_PT,
            'Dados informados apenas para que vocês localizem os meus registros:\n' + '\n'.join(details(profile, pt=True)),
            *filter(None, [person.reply_only_note(profile, pt=True)]),
            'Respondam a este endereço confirmando a providência adotada e a data em que foi concluída, ou indicando o motivo específico pelo qual alguma parte do pedido não será atendida. '
            'Não usem estes dados para nenhuma finalidade além de atender este pedido.',
            'Referência ' + ref + '.',
            profile['name'],
        ])
        return subject, body
    subject = laws.LAW_NAME[law] + ' from ' + profile['name'] + ' [' + ref + ']'
    body = '\n\n'.join([
        'To the privacy contact at ' + broker['name'] + ',',
        'I am ' + profile['name'] + '. This is my own request about my own personal information.',
        laws.LAW_TEXT[law],
        BROKER_ASK if everything is None else APP_ALL if everything else APP_KEEP,
        'Details, provided only so that you can locate my records:\n' + '\n'.join(details(profile)),
        *filter(None, [person.reply_only_note(profile)]),
        'Please reply to this address with confirmation of the action taken and the date it was completed, or the specific reason any part of this request is declined. Please do not use these details for any purpose other than processing this request.',
        'Reference ' + ref + '.',
        profile['name'],
    ])
    return subject, body


def days_since(request):
    return str(max(1, (clock.now() - request['sent_at']) // clock.DAY))


def reminder_letter(profile, broker, law, request):
    if portuguese(broker, law):
        return 'Re: ' + request['subject'], '\n\n'.join([
            'Ao(À) Encarregado(a) pelo Tratamento de Dados Pessoais da ' + broker['name'] + ',',
            'Enviei a vocês uma requisição de titular em ' + clock.day(request['sent_at']) + ' (referência ' + request['ref'] + '). Já se passaram ' + days_since(request) + ' dias'
            + (' e não recebi resposta.' if request['state'] == 'sent' else ', e vocês não confirmaram que ela foi atendida.'),
            'Atendam o pedido agora e confirmem a providência adotada e a data, ou indiquem o motivo específico pelo qual alguma parte não será atendida. '
            'Se não houver nenhum registro correspondente aos dados daquele pedido, basta uma resposta dizendo isso.',
            profile['name'],
        ])
    return 'Re: ' + request['subject'], '\n\n'.join([
        'To the privacy contact at ' + broker['name'] + ',',
        'I sent you a privacy request on ' + clock.day(request['sent_at']) + ' (reference ' + request['ref'] + '). That was ' + days_since(request) + ' days ago' + (' and I have no answer.' if request['state'] == 'sent' else ', and you have not confirmed that it was carried out.'),
        'Please act on it now and confirm the action taken and the date, or state the specific reason any part is declined. If you hold no record matching the details in that request, a reply saying so settles it.',
        profile['name'],
    ])


ANSWERS = {
    'use_form': 'You have directed this request to your web form or portal. I made it in writing to this address, which you publish for privacy matters. Please act on it using the details in my original request and the information you hold. If you will not accept a request by email, reply stating the legal requirement you rely on.',
    'wants_id': 'You have asked for an identity document. I do not agree to send one. Please verify this request from the details already provided and the information you hold. At the least, act on it as a request to stop publishing, selling and sharing the personal information that matches those details; that part discloses nothing to the requester. If you will not act without a document, reply stating the specific legal requirement you rely on.',
    'wants_details': 'You have asked for more details. The details in my original request are the ones I am providing. Please act on them, or reply stating which single further detail is strictly necessary and why.',
    'refused': 'You have declined this request. Please act on it at least as a request to stop publishing, selling and sharing the personal information that matches the details I provided. If you will not, reply stating the specific legal requirement you rely on.',
}
ANSWERS_PT = {
    'use_form': ('Vocês direcionaram este pedido para um formulário ou portal. Fiz o pedido por escrito a este endereço, que vocês divulgam para assuntos de privacidade, e o art. 18, § 3º, da LGPD '
                 'diz que os direitos são exercidos mediante requerimento expresso do titular, sem exigir um canal específico. Atendam o pedido com os dados que enviei e as informações que já possuem. '
                 'Se não aceitarem um pedido por e-mail, respondam indicando a exigência legal em que se baseiam.'),
    'wants_id': ('Vocês pediram um documento de identidade. Não concordo em enviá-lo. Verifiquem este pedido com os dados já informados e as informações que vocês possuem. '
                 'No mínimo, atendam-no como pedido para deixar de exibir, vender e compartilhar os dados que correspondem a esses dados; essa parte não revela nada a quem pede. '
                 'Se não forem agir sem um documento, respondam indicando a exigência legal específica em que se baseiam.'),
    'wants_details': ('Vocês pediram mais dados. Os dados do meu pedido original são os que estou fornecendo. Atendam o pedido com eles, ou respondam indicando qual dado adicional, '
                      'um só, é estritamente necessário e por quê.'),
    'refused': ('Vocês recusaram este pedido. Atendam-no ao menos como pedido para deixar de exibir, vender e compartilhar os dados que correspondem aos dados que informei, '
                'e lembro que o art. 18, § 2º, da LGPD me dá o direito de me opor ao tratamento feito em desconformidade com a Lei. Se não forem atender, indiquem a base legal específica em que se baseiam.'),
}
CCPA_OPT_OUT = 'California\'s regulations (11 CCR section 7026) do not allow a business to require a verifiable consumer request for an opt-out of sale or sharing.'


def answer_letter(profile, broker, law, request, kind):
    if portuguese(broker, law):
        parts = ['Ao(À) Encarregado(a) pelo Tratamento de Dados Pessoais da ' + broker['name'] + ',', '', 'Escrevo sobre a minha requisição ' + request['ref'] + ' de ' + clock.day(request['sent_at']) + '.', '', ANSWERS_PT[kind]]
        return 'Re: ' + request['subject'], '\n'.join(parts + ['', profile['name']])
    parts = ['To the privacy contact at ' + broker['name'] + ',', '', 'This concerns my privacy request ' + request['ref'] + ' of ' + clock.day(request['sent_at']) + '.', '', ANSWERS[kind]]
    if law == 'ccpa' and kind in ('wants_id', 'refused'):
        parts += ['', CCPA_OPT_OUT]
    return 'Re: ' + request['subject'], '\n'.join(parts + ['', profile['name']])


def final_notice(profile, broker, law, request):
    regulator = laws.REGULATOR[law][0]
    if not regulator:
        raise errors.Oops(laws.REGULATOR[law][1])
    deadline = clock.day(clock.now() + laws.NOTICE_DAYS * clock.DAY)
    if portuguese(broker, law):
        return 'Re: ' + request['subject'], '\n\n'.join([
            'Ao(À) Encarregado(a) pelo Tratamento de Dados Pessoais da ' + broker['name'] + ',',
            'Escrevo sobre a minha requisição ' + request['ref'] + ' de ' + clock.day(request['sent_at']) + '. Vocês a recusaram novamente.',
            'Gostaria de resolver isto diretamente com vocês. Atendam o pedido, ou respondam com uma forma de verificá-lo que eu possa concluir por e-mail, até ' + deadline + '.',
            'Se o pedido continuar recusado depois dessa data, vou registrar uma petição sobre esta recusa junto à ' + laws.regulator_name(law) + ', anexando este pedido e as respostas de vocês.',
            'Se não houver nenhum registro correspondente aos dados que informei, basta uma resposta dizendo isso.',
            profile['name'],
        ])
    return 'Re: ' + request['subject'], '\n\n'.join([
        'To the privacy contact at ' + broker['name'] + ',',
        'This concerns my privacy request ' + request['ref'] + ' of ' + clock.day(request['sent_at']) + '. You have declined it again.',
        'I would like to settle this with you directly. Please act on the request, or reply with a way to verify it that I can complete by email, by ' + deadline + '.',
        'If the request is still refused after that date, I will file a complaint about this refusal with ' + regulator + ' and will include this request and your replies.',
        'If you hold no record matching the details I provided, a reply saying so settles this request.',
        profile['name'],
    ])


def form_text(profile, law, ref, broker=None):
    if portuguese(broker, law):
        return law_text(law, broker) + ' Localizem somente os registros que correspondem a mim; não afetem pessoas com o mesmo nome. Referência ' + ref + '. ' + profile['name']
    return laws.LAW_TEXT[law] + ' Please locate only records matching me; do not affect people who share my name. Reference ' + ref + '. ' + profile['name']


ID_WALL = 'Your web form will not accept this request without a government identity document, which I do not agree to provide. This letter is my request, made in writing to the address you publish for privacy matters.'
ID_WALL_PT = 'O formulário de vocês não aceita este pedido sem um documento de identidade, que não concordo em fornecer. Esta carta é o meu pedido, feito por escrito ao endereço que vocês divulgam para assuntos de privacidade.'


def with_id_wall(body, ref):
    """Uma primeira carta que vai por e-mail porque o formulário exigiu documento diz por quê, logo antes da referência."""
    if '\n\nReferência ' + ref + '.' in body:
        return body.replace('\n\nReferência ' + ref + '.', '\n\n' + ID_WALL_PT + '\n\nReferência ' + ref + '.')
    return body.replace('\n\nReference ' + ref + '.', '\n\n' + ID_WALL + '\n\nReference ' + ref + '.')
