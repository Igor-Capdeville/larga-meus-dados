"""Você: os dados que a carta leva e os passos oficiais gratuitos para onde você mora."""

import re

from . import errors, laws


def set_profile(state, name, email, city, region, country, place, email2='', reply_only=False, alias_domain=''):
    """reply_only: `email` is a mailbox made only for these requests, so no broker can hold it. Letters then give
    brokers only the addresses in `email2` to find you by, and ask them not to add the new address to your records.
    alias_domain: your own catch-all domain; each broker is then written from an address of its own there."""
    name = ' '.join(name.split()) if isinstance(name, str) else ''
    email, reply_only, alias_domain = str(email).strip(), reply_only is True, str(alias_domain or '').strip().lower().lstrip('@')
    others = [address.strip() for address in str(email2 or '').split(',') if address.strip()]  # brokers may hold several
    email2 = ', '.join(others)
    checks = [(any(c.isalpha() for c in name), 'Digite seu nome completo, como você o usa.'), (all(re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', address) for address in [email] + others), 'Isso não parece um endereço de e-mail.'),
              (email.lower() not in (address.lower() for address in others), 'O outro e-mail precisa ser diferente do primeiro.'), (place in laws.PLACES, 'Onde você mora precisa ser um destes: ' + ', '.join(laws.PLACES)),
              (email2 or not reply_only, 'Um endereço usado só para pedidos de privacidade precisa do endereço que as empresas conhecem como o outro e-mail, para que elas encontrem você.'),
              (not alias_domain or re.fullmatch(r'([a-z0-9-]+\.)+[a-z]{2,}', alias_domain), 'Isso não parece um domínio, como optout.example.com.')]
    if not all(fine for fine, _ in checks):
        raise errors.Oops(next(why for fine, why in checks if not fine))
    state['profile'] = {'name': name, 'email': email, **({'email2': email2} if email2 else {}), **({'alias_domain': alias_domain} if alias_domain else {}), 'city': ' '.join(str(city).split()), 'region': ' '.join(str(region).split()), 'country': ' '.join(str(country).split()), 'place': place, **({'reply_only': True} if reply_only else {})}
    return state['profile']


def own_emails(profile):
    return [address.strip() for address in [profile.get('email') or ''] + str(profile.get('email2') or '').split(',') if address.strip()]


LEGAL = {'inc', 'llc', 'ltd', 'pty', 'limited', 'co', 'corp', 'corporation', 'lp', 'llp', 'plc', 'gmbh', 'bv', 'sa', 'and', 'its', 'the', 'of', 'subsidiaries', 'affiliates', 'formerly'}


def for_broker(profile, broker):
    """With your own catch-all domain, each broker gets an address of its own, such as spokeo@optout.example.com, named after it: mail
    sold on from it names the broker that sold it. It is reply-only: the letter still finds you by the addresses brokers know."""
    if not profile.get('alias_domain'):
        return profile
    words = [w for w in re.findall(r'[a-z0-9]+', str(broker.get('name', '')).lower().replace('.', '')) if w not in LEGAL]
    local = '-'.join(words[:3])[:40].strip('-') or 'broker'
    return {**profile, 'email': local + '@' + profile['alias_domain'], 'email2': ', '.join(lookup_emails(profile)), 'reply_only': True}


def lookup_emails(profile):
    """The addresses a broker is given to find you by. A mailbox made only for these requests is never one of them:
    no broker can hold it, and listing it would hand them a new address tied to your name."""
    return own_emails({'email2': profile['email2']}) if profile.get('reply_only') and profile.get('email2') else own_emails(profile)


def reply_only_note(profile, pt=False):
    if not profile.get('reply_only'):
        return ''
    if pt:
        return ('Escrevo de ' + profile['email'] + ', um endereço que uso só para pedidos de privacidade. Ele não está nos registros de vocês; '
                'não o adicionem a eles nem o vinculem a mim, e usem-no apenas para responder a este pedido.')
    return ('I am writing from ' + profile['email'] + ', an address I use only for privacy requests. It is not in your records; '
            'please do not add it to them or link it to me, and use it only to reply to this request.')


DROP_TIP = ('Você mora na Califórnia, então use também o serviço gratuito do próprio estado: o DROP, em https://privacy.ca.gov/drop/ . Um único pedido ali chega a todos os data brokers '
            'registrados na Califórnia, e eles precisam verificá-lo de novo pelo menos a cada 45 dias. Ele pede seu nome, data de nascimento e CEP. '
            'Esta ferramenta continua cobrindo as empresas registradas em outros lugares, e lê e responde o que as empresas escrevem de volta.')


MORE = [  # além dos data brokers: cada passo é gratuito, e cada linha foi lida na página oficial indicada
        (('brazil',), 'Corte o telemarketing: cadastre seu número no Não Me Perturbe, em https://www.naomeperturbe.com.br . É gratuito e bloqueia ofertas por telefone das operadoras de telefonia, TV e internet e dos bancos de crédito consignado; desde setembro de 2025 a Anatel obriga todas as operadoras a respeitá-lo. O bloqueio pode levar até 30 dias, e cobranças, suporte e golpistas não são bloqueados.'),
        (('brazil',), 'Saia do Cadastro Positivo, se quiser: a Lei nº 12.414/2011 (art. 5º, I) garante o direito ao cancelamento. Peça em cada gestor de banco de dados (Serasa, Boa Vista/Equifax, Quod, SPC Brasil e TransUnion). As cartas desta ferramenta para esses birôs já incluem o pedido. Atenção: sem o cadastro, alguns bancos podem oferecer menos crédito. Na Serasa: https://www.serasa.com.br/cadastro-positivo/'),
        (('brazil',), 'Veja o que o sistema financeiro tem em seu nome: o Registrato, do Banco Central, é gratuito com conta gov.br e mostra empréstimos, contas bancárias e chaves Pix abertas no seu CPF. É o jeito mais rápido de descobrir fraude. https://www.gov.br/pt-br/servicos/emitir-relatorio-de-chaves-pix'),
        (('brazil',), 'Uma empresa ignorou ou recusou o pedido? Além da petição à ANPD, registre a reclamação em https://www.consumidor.gov.br , onde a empresa tem prazo para responder, ou no Procon do seu estado. Anexe a carta e as respostas.'),
        (('california',), DROP_TIP),
        (('california',), 'Ative o Global Privacy Control no seu navegador; Brave, DuckDuckGo e Firefox já trazem. A Califórnia diz que as empresas cobertas precisam respeitá-lo como seu pedido para não vender nem compartilhar seus dados. https://oag.ca.gov/privacy/ccpa/gpc'),
        (('new_jersey',), 'Ative o Global Privacy Control no seu navegador; Brave, DuckDuckGo e Firefox já trazem. Desde 15 de julho de 2025, uma empresa que vende dados pessoais ou os usa para publicidade direcionada precisa deixar os consumidores de Nova Jersey recusarem por um mecanismo universal escolhido pelo usuário (N.J.S.A. 56:8-166.11(b)(1)). https://pub.njleg.gov/bills/2022/PL23/266_.HTM'),
        (laws.US_PLACES, 'Pare as ligações de vendas: o National Do Not Call Registry é gratuito e não expira. Cadastre-se online, ou por telefone a partir do número que quer incluir. Ele não para golpistas. https://consumer.ftc.gov/articles/national-do-not-call-registry-faqs'),
        (laws.US_PLACES, 'Congele seu crédito: é gratuito na Equifax, na Experian e na TransUnion, em cada uma separadamente. Ninguém consegue abrir crédito novo em seu nome até você descongelar. https://consumer.ftc.gov/articles/credit-freezes-and-fraud-alerts'),
        (laws.US_PLACES, 'Teve a identidade roubada? Comunique à FTC e receba um plano de recuperação gratuito, com as cartas já preenchidas. https://consumer.ftc.gov/articles/what-know-about-identity-theft'),
        (('quebec', 'canada_other'), 'Pare as ligações de vendas: a National Do Not Call List é gratuita e seu número fica nela para sempre. As empresas de telemarketing têm 31 dias para cumprir; instituições de caridade, partidos e institutos de pesquisa estão isentos. https://lnnte-dncl.gc.ca/en'),
        (('quebec', 'canada_other'), 'Veja o que os birôs de crédito têm sobre você: o relatório é gratuito na Equifax e na TransUnion. https://www.canada.ca/en/financial-consumer-agency/services/credit-reports-score/order-credit-report.html'),
        (('uk',), 'Pare as ligações de vendas: cadastre seu fixo ou celular no Telephone Preference Service, de graça. https://ico.org.uk/for-the-public/nuisance-calls/'),
        (('uk',), 'Pare a mala direta endereçada: o Mailing Preference Service é gratuito e leva até três meses para funcionar por completo. Não cobre correspondência para "The Occupier". https://www.mpsonline.org.uk/'),
        (('australia',), 'Pare o telemarketing: cadastre seu telefone, celular ou fax no Do Not Call Register. É gratuito, e as empresas têm 30 dias para parar. Instituições de caridade registradas ainda podem ligar, e ele não para golpes nem SMS de marketing. https://www.donotcall.gov.au/consumers/faqs-for-consumers/'),
        (('australia',), 'Veja o que os birôs de crédito têm sobre você: cada um precisa lhe dar o relatório de crédito de graça uma vez a cada 3 meses. https://www.oaic.gov.au/privacy/your-privacy-rights/credit-reporting/access-your-credit-report'),
        (('australia',), 'Vítima de fraude, ou com risco de ser? Peça a um birô de crédito que bloqueie seu relatório. O bloqueio dura 21 dias e pode ser prorrogado. https://www.oaic.gov.au/privacy/your-privacy-rights/credit-reporting/fraud-and-your-credit-report'),
        (('australia',), 'Teve a identidade roubada? O IDCARE, serviço nacional de apoio, ajuda pessoas gratuitamente. https://www.idcare.org/'),
        (('india',), 'Escolha quais ligações e mensagens de vendas podem chegar a você: registre sua preferência no Customer Preference Registration Facility da TRAI por SMS ou ligando para 1909, ou por um aplicativo aprovado pela TRAI. https://trai.gov.in/preference-registration'),
        (('india',), 'Veja o que os birôs de crédito têm sobre você: pelas diretrizes do Reserve Bank of India, cada uma das quatro empresas de informação de crédito (CRIF, Equifax, Experian e TransUnion CIBIL) precisa lhe dar um relatório completo gratuito, com o score, uma vez por ano. https://rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12926'),
        (('turkey',), 'Pensa em levar uma recusa ao Conselho? Pelo Comunicado sobre requerimentos ao controlador (art. 5), um e-mail só vale se vier de um endereço que você já deu à empresa e que ela tem registrado; caso contrário, envie por escrito, por e-mail registrado (KEP) ou com assinatura eletrônica. O art. 5(2) também pede seu número de identidade T.C. e um endereço para notificações, que as cartas desta ferramenta omitem. https://www.resmigazete.gov.tr/eskiler/2018/03/20180310-6.htm'),
        (('eu',), 'Qualquer organização, não só um data broker, tem um mês para responder a um pedido de exclusão (mais dois em casos complexos) e não pode cobrar por um pedido comum. Sem resposta? Reclame à autoridade de proteção de dados do seu país: https://www.edpb.europa.eu/about-edpb/about-edpb/members_en')]

def more(state):
    return [text for places, text in MORE if need_profile(state)['place'] in places]


def need_profile(state):
    if not state.get('profile'):
        raise errors.Oops('Primeiro diga quem você é: rode "configurar".')
    return state['profile']


def law_of(state):
    return laws.PLACES[need_profile(state)['place']][1]
