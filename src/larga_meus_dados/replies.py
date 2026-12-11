"""Ler o que a empresa respondeu: o que a desculpa quer dizer e o que responder.

As regras em inglês do projeto original leem respostas de empresas de fora; as regras em português (PT_RULES) leem as
respostas das empresas brasileiras."""

import json
import re

from . import addresses, clock, errors, formcheck, inbound, laws, outbound, person, records, registry, storage, templates, tracker


# What a broker's reply usually means. Checked in this order; the first match wins.
REPLY_RULES = [
    ('bounced', r'\b(?:undeliverable|delivery (?:status notification|has failed|failed|incomplete)|could ?n[o\']t be delivered|undelivered mail returned|failed permanently|host or domain name not found|address (?:not found|couldn\'?t be found)|mailbox (?:unavailable|not found|is full)|user unknown|no such (?:user|recipient|address)|recipient address rejected|mailer-daemon)\b'),
    ('done', r'\b(?:has|have) (?:now |since |already )?been (?:deleted|removed|erased|suppressed|opted out|processed|completed)\b|\b(?:we have|we\'ve) (?:now |since |already )?(?:deleted|removed|erased|suppressed|completed|processed|opted you out)\b|\bwe (?:deleted|removed|erased|suppressed)\b|\b(?:was|were) (?:deleted|removed|erased|suppressed)\b|\bsuccessfully (?:deleted|removed|opted|processed)\b|\brequest (?:is|has been) complete'),
    ('click_link', r'\b(?:click|follow|open|use) (?:on )?(?:the|this) (?:link|button)\b|\bverification (?:link|code)\b|\b(?:verify|confirm) your e-?mail\b|\b(?:verify|confirm)\b[^.!?]{0,60}\b(?:link|button)\b'),
    ('wants_id', r'\b(?:government[- ]issued|photo id|driver\'?s licen[cs]e|passport|identity document|proof of identity|copy of (?:your )?id|notari[sz]ed|power of attorney)\b'),
    ('wants_details', r'\b(?:additional|more|further) (?:information|details|identifiers)\b|\b(?:insufficient|not (?:have )?(?:sufficient|enough)|(?:do|does) not have (?:sufficient|enough)) information\b|\bplease (?:provide|reply with|send)\b[^.!?]{0,80}\b(?:date of birth|address|phone|full name)\b'
                      r'|\bwe(?: will|[\'’]ll)? (?:need|require) (?:your|the|you to provide)\b[^.!?]{0,40}?\b(?:date of birth|address|phone|full name)\b'),
    ('no_record', r'\b(?:found no|did not (?:locate|find)|(?:were|are) unable to (?:locate|find)|could not (?:find|locate)|no records? (?:matching|found|were found|was found))\b[^.!?]{0,120}\b(?:records?|information|data|match)|\b(?:have|has|hold|holds) no (?:personal )?(?:records?|data|information)\b|\b(?:provided|returned|produced) no (?:results|matches)\b|\bnot (?:found|located) (?:in|on|within) our (?:systems?|records|databases?|files|platforms?|(?:web)?sites?|services?)\b|\bnothing (?:matched|was found)\b|\b(?:do|does) not (?:have|hold) (?:any )?(?:of your )?(?:records?|data|(?:personal )?information)\b[^.!?]{0,60}\b(?:about|on|for|matching|associated)\b'
                  # Only your address, name or data "does not exist": a reference number or a mailbox that does not exist says nothing
                  # about what they hold. "We don't see any account" is left out: a listing needs no account, and "no account, so we
                  # cannot verify you" is a refusal. "If you don't see any records about you" asks you to look; it says nothing is held.
                  r'|\b(?:e-?mail(?: address)?|address|name|data|information|details|records?|profile)\b[^.!?]{0,60}?\b(?:does|do) not exist in our (?:systems?|records|databases?|files)\b'
                  r'|(?<!\bif you )(?<!\bif we )\b(?:do not|don[\'’]?t|did not|didn[\'’]?t) (?:see|find|locate) any (?:records?|data|information|profiles?)\b'),
    ('moved', r'\b(?:instead|no longer (?:monitored|used|in use|active)|not monitored|new (?:e-?mail )?address|(?:send|direct|forward|submit|resubmit) (?:your|this|the|all|any|such)\b[^.!?]{0,60}\bto)\b[^!?]{0,260}?[\w.+-]+@[\w-]+\.\w'),
    # "Complete the Data Subject Rights Request Form here" opens a sentence or a step and tells you to; "we will complete the
    # removal from our portal" is a receipt, so words between "complete the" and "form" count only at the start.
    ('use_form', r'\b(?:web ?form|online form|our form|privacy (?:portal|center|request page)|opt[- ]?out (?:form|page|portal)|submit (?:your|the|a) request (?:through|via|using|at|on)|complete (?:the|our) (?:form|portal)|(?:^|(?<=[.!?:;)] ))complete (?:the|our) (?:[\w-]+ ){1,5}?(?:form|portal)|(?:do|does) not (?:accept|process)[^.!?]{0,60}(?:by|via|through|over) e-?mail|(?:sent|submitted|received) (?:by|via|through) e-?mail (?:are|is) not (?:processed|accepted)|not intended for privacy[- ]related requests|not monitored)\b|\b(?:this|the|our) (?:e-?mail address|address|inbox|mailbox)\b[^.!?]{0,40}\b(?:does not|cannot|will not) (?:accept|process|take)\b|\b(?:please|you (?:must|need to|will need to|have to))\b[^.!?]{0,80}\b(?:use|complete|submit|fill (?:in|out))\b[^.!?]{0,60}\b(?<!contact )(?:form|portal|privacy (?:choices|cent(?:er|re)))\b|\b(?:to|can|may) (?:opt[- ]?out|submit (?:a|your) request|exercise your (?:privacy )?rights)\b[^.!?]{0,80}\b(?:visit|go to|use|using)\b|\bplease visit\b[^.!?]{0,80}\b(?:opt[- ]?out|privacy|request)'),
    ('refused', r'\b(?:unable to (?:process|verify|honou?r|complete|fulfil)|cannot (?:process|verify|honou?r|complete|fulfil)|can\'?t (?:process|verify)|(?:is|has been|are) (?:denied|declined|rejected)|we (?:deny|decline)|not (?:subject to|covered by|applicable)|does not apply|exempt|(?:only|solely) (?:to|for) residents|will not be (?:taking action|acting) on)\b|\b(?:have|has) not (?:been )?(?:deleted|removed|erased|processed)\b|\bcannot be (?:deleted|removed|erased|processed|completed|honou?red)\b'),
    ('received', r'\b(?:received|receipt of|acknowledge|thank you for (?:contacting|your)|ticket|case (?:number|id)|(?:will|\'ll) (?:respond|review|process|get back|delete|remove|erase)|will be (?:deleted|removed|erased|suppressed|processed|completed)|(?:aim|try|strive) to (?:respond|reply|get back)|request has been (?:successfully )?(?:submitted|logged|created))\b'
                 r'|\b(?:not (?:been )?(?:completed|processed|finished) yet|(?:stays?|remains?) open|on file|in progress|pending|under review|being (?:processed|reviewed)|will (?:email|contact|notify|update|reach out to) you|will be in touch)\b'),
]

MEANING = {
    'done': 'Eles dizem que está feito. Uma empresa dizer isso é uma afirmação, não uma prova, mas é a resposta que você queria.',
    'no_record': 'Eles dizem que não têm nada sobre você. Ótimo. Uma a menos.',
    'click_link': 'Eles querem que você clique num link para confirmar. Esta ferramenta nunca clica em links por você. Veja para onde o link vai: se for no site da própria empresa, clique você mesmo. Se for para qualquer outro lugar, ignore. Decida logo: esses links expiram, alguns em uma hora, e um pedido que ninguém confirma costuma ser cancelado.',
    'wants_id': 'Eles querem seu documento. Uma empresa que vende dados pessoais quer mais dados pessoais. Não.',
    'use_form': 'Eles querem que você use o formulário deles. Você já pediu por escrito; eles só preferem um formulário com CAPTCHA.',
    'wants_details': 'Eles querem mais dados sobre você antes de apagar os dados que têm sobre você. (Empresas brasileiras quase sempre pedem o CPF para localizar o cadastro; avalie se vale informar só o CPF.)',
    'refused': 'Eles recusaram. Responda uma vez; se recusarem de novo, envie o aviso final.',
    'received': 'Um "recebemos" automático. Ainda não quer dizer nada. O prazo continua correndo.',
    'bounced': 'Sua carta voltou: esse endereço não existe e nada chegou a eles. Procure no site deles um e-mail de privacidade ou um formulário.',
    'moved': 'Eles querem o pedido em outro endereço. Só acredito em endereço do próprio domínio da empresa; confira qualquer outro no site deles antes de usar.',
    'unclear': 'Não consigo dizer o que isto significa. Leia você; se pedirem para clicar num link ou mandar documento, não faça.',
}

# As respostas das empresas brasileiras. Cada regra lê a resposta já sem as negações e condições abaixo, como as regras
# em inglês fazem com as delas. A ordem é a mesma de REPLY_RULES.
PT_RULES = {
    'bounced': r'\b(?:não (?:foi possível|pôde ser) entregue|mensagem não entregue|falha (?:na|de) entrega|endereço (?:não encontrado|inexistente)|caixa postal (?:cheia|inexistente)|destinatário (?:desconhecido|inexistente))',
    'done': r'(?<!não )(?<!nunca )\b(?:(?:foram|foi|já foram|já foi|foram devidamente|foi devidamente) (?:excluíd|eliminad|removid|apagad|anonimizad|bloquead)[oa]s?'
            r'|(?:excluímos|eliminamos|removemos|apagamos|anonimizamos|concluímos o atendimento)'
            r'|(?:pedido|requisição) (?:foi )?(?:atendid|concluíd|finalizad)o|solicitação (?:foi )?(?:atendida|concluída|finalizada))\b',
    'click_link': r'\b(?:clique (?:no|neste|nesse|aqui no|em) (?:link|botão)|link de (?:confirmação|verificação|validação)|código de (?:verificação|confirmação)|confirme (?:o )?seu e-?mail)\b',
    'wants_id': r'\b(?:documento (?:de identidade|oficial|com foto|de identificação)|cópia (?:d[oa] )?(?:seu |sua )?(?:rg|cnh|documento|identidade)|\brg\b|\bcnh\b|selfie|procuração|firma reconhecida|comprovante de (?:residência|endereço))',
    'wants_details': r'\b(?:(?:informe|informar|envie|enviar|encaminhe|encaminhar|forneça|fornecer|precisamos d[oe]s?|solicitamos (?:o|a|os|as))\b[^.!?]{0,80}?\b(?:cpf|data de nascimento|nome da mãe|telefone|nome completo)'
                     r'|informações (?:adicionais|complementares)|dados (?:adicionais|complementares))\b',
    'no_record': r'\b(?:não (?:encontramos|localizamos|identificamos|constam?) (?:nenhum |qualquer )?(?:registros?|dados|informaç(?:ão|ões)|cadastros?)'
                 r'|não (?:possuímos|temos|mantemos|tratamos) (?:nenhum |quaisquer |qualquer )?(?:registros?|dados|informaç(?:ão|ões)|cadastros?)\b(?! para| que)'
                 r'|nenhum (?:registro|dado|cadastro) (?:foi )?(?:encontrado|localizado))',
    'moved': r'\b(?:em vez disso|não é (?:mais )?monitorad[oa]|novo (?:e-?mail|endereço)|(?:envie|encaminhe|direcione|reenvie|encaminhar|enviar) (?:sua|a|esta|o seu|seu|o)\b[^.!?]{0,60}\b(?:para|ao))[^!?]{0,260}?[\w.+-]+@[\w-]+\.\w',
    'use_form': r'\b(?:(?:preencha|preencher|utilize|utilizar|use|acesse|acessar) (?:o |nosso |o nosso )?(?:formulário|portal|canal)'
                r'|(?:por meio|através) d[oe] (?:nosso )?(?:formulário|portal)|exclusivamente (?:pelo|por meio do|através do|no) (?:formulário|portal|site|canal|aplicativo)'
                r'|não (?:aceitamos|recebemos|processamos|atendemos) (?:solicitações|pedidos|requisições)\b[^.!?]{0,40}\b(?:por|via) e-?mail|portal (?:de privacidade|do titular)|central de privacidade)\b',
    'refused': r'\b(?:não (?:podemos|poderemos|é possível|será possível|foi possível|conseguimos) (?:atender|excluir|eliminar|processar|apagar|remover|dar andamento|cancelar)'
               r'|(?:pedido|requisição) (?:foi )?(?:negad|indeferid|recusad)o|solicitação (?:foi )?(?:negada|indeferida|recusada)'
               r'|(?:obrigação legal|exercício regular de direitos|proteção (?:do|ao) crédito|legítimo interesse|interesse legítimo)\b[^.!?]{0,120}\b(?:mant(?:er|idos?|emos)|conserva|armazena|base legal)'
               r'|base legal\b[^.!?]{0,80}\b(?:proteção (?:do|ao) crédito|obrigação legal|legítimo interesse|interesse legítimo)'
               r'|\bmant(?:idos?|emos|er|êm)\b[^.!?]{0,120}\b(?:proteção (?:do|ao) crédito|obrigação legal|exercício regular de direitos|legítimo interesse|interesse legítimo)'
               r'|(?<!ainda )\bnão (?:foram|foi|serão|será|podem ser|pode ser) (?:excluíd|eliminad|removid|apagad)[oa]s?\b(?! ainda))',
    'received': r'\b(?:recebemos (?:a |o |sua |seu )|(?:solicitação|requisição) (?:foi )?(?:recebida|registrada)|pedido (?:foi )?(?:recebido|registrado)|protocolo|em (?:análise|andamento)|'
                r'será (?:analisad|respondid|atendid)[oa]|(?:responderemos|retornaremos|daremos retorno)|prazo de \d+ dias|agradecemos (?:o |seu |pelo )?contato|resposta automática)',
}
# O que tira um trecho da leitura: "não é necessário enviar documento" não pede documento; "assim que forem excluídos" ainda não excluiu.
PT_NOT_ASKED = r'\bnão (?:é|será|seria) (?:necessári[oa]|preciso)\b[^.!?;,:]*|\bnão (?:precisa(?:mos)?|exigimos|solicitamos|pedimos|há necessidade)\b[^.!?;,:]*'
PT_NOT_YET = r'\b(?:assim que|quando|depois que|após|caso|se)\b[^,.!?;]*'
PT_DENIED = r'\bnão (?:foram|foi|serão|será|tiveram|teve) (?:ainda )?(?:excluíd|eliminad|removid|apagad)|\bnão (?:podemos|conseguimos) confirmar\b'
PT_SET_ASIDE = {'done': PT_NOT_YET, 'refused': PT_NOT_YET, 'wants_details': r'\bcaso (?:seja|haja) necessári[oa]\b[^.!?;]*|\bse (?:for|houver) necessári[oa]\b[^.!?;]*'}


# Words that mention something without saying it happened or is wanted. Each runs to the next comma or the end of the
# sentence, and is removed before the rules named for it are checked.
# "You do not need to fill in the opt-out form" is not a demand to use the form (checked for every rule).
NOT_NEEDED = r'\b(?:(?:do|does|did) not|don\'?t|doesn\'?t|no) need to\b[^.!?;]*'
# "We have not asked for any additional information" and "we do not require government identification" deny a demand;
# read as the demand, they got an answer about an ID or details nobody asked for. Set aside to the next comma or "but",
# so "we do not require ID, but please send your date of birth" is still a demand for details.
NOT_ASKED = (r'\b(?:(?:do|does|did|have|has|had) not|don[\'’]?t|doesn[\'’]?t|didn[\'’]?t|haven[\'’]?t|hasn[\'’]?t|never)'
             r' (?:ask(?:ed)?|request(?:ed)?|require[ds]?|need(?:ed)?|demand(?:ed)?)\b(?:(?!\bbut\b| - |[–—])[^.!?;,:])*'
             # "Your message states that we required an identity document" quotes our letter back to deny it
             r'|\b(?:states?|claims?|says|said|suggests?) that (?:we|[\w.\'’ -]{1,40}) (?:required|asked|demanded|requested)\b(?:(?! - |[–—])[^.!?;,:])*')
# A colon or a dash ends the denial as a comma does: "we do not require a notarized letter - please send a copy of your ID"
# still asks for the ID.
# "We will write once all actions have been completed" is not done; "after review, it has been deleted" still is.
NOT_YET = r'\b(?:once|when|after|until|as soon as|if)\b[^,.!?;]*'
# "We will be in touch if we need any additional information" is not a request for more details,
# and nor is "if you require further details ... please visit our privacy policy": that offers details and points to a page.
# "If you have any additional information to add, feel free to reply" invites more; it does not demand it.
# "If additional information is needed, we will contact you" says it in the passive (issue 97).
IF_WE_NEED = r'\bif (?:[^,.!?;]{0,60}?\bor )?(?:we|they|our team) (?:need|require)s?\b[^,.!?;]*|\bif (?:any )?(?:additional|more|further|other) (?:information|details|identifiers) (?:is|are) (?:needed|required|necessary)\b[^,.!?;]*|\bif you have (?:any )?(?:additional|more|further|other) (?:information|details|context)\b[^.!?;]{0,300}?\b(?:feel free|you (?:may|can)|(?:are|be) welcome)\b[^.!?;]*|\b(?:if you (?:need|require|want)|for) (?:any )?(?:additional|more|further) (?:information|details)\b[^.!?;]{0,300}?\b(?:see|visit|refer|consult|click|go to|please (?:review|view|read))\b'
# ("Please review our policy" points to a page; "please provide your address so we can review your request" does not.)
# ... and the same pointer the other way round: "please see our privacy policy for more information". Only where it ends
# the sentence: "please see the attached form for further details and reply with your date of birth" still asks.
IF_WE_NEED += (r'|\b(?:see|visit|refer to|consult|review|view|read) (?:our|the)\b[^.!?;]{0,80}?\bfor (?:any )?(?:additional|more|further) '
               r'(?:information|details)\b(?: (?:about|on|regarding|concerning)\b[^,.!?;:]*)?(?= *(?:[.!?;]|$))')
# "We have processed your request and were unable to find any data" is not a deletion: nothing was held.
NOTHING_FOUND = r'\b(?:processed|completed?)\b(?:(?!delet|remov|eras|suppress)[^!?]){0,80}?\b(?:(?:unable to|did not|could not|cannot) (?:find|locate)|found no)\b'
# "It has not been processed yet" and "we need an additional 45 days" are not refusals: a sentence that says the
# request is still open is set aside, and so is "if we are unable to verify it, we will write".
STILL_OPEN_WORDS = r'\b(?:yet|pending|in progress|under review|being (?:processed|reviewed)|additional (?:time|\d+ (?:calendar |business )?days))\b'
STILL_OPEN = r'[^.!?;]*' + STILL_OPEN_WORDS + r'[^.!?;]*'
# "Your request has been processed and your record will be removed within 30 days" is a promise, not a deletion:
# nothing is gone yet, so the request stays open and is chased like any other.
PROMISED = r'\b(?:processed|completed?)\b(?:(?!delet|remov|eras|suppress)[^!?]){0,120}?\b(?:if (?:present|found|it exists)|will be (?:deleted|removed|erased|suppressed)|(?:will|[\'’]ll|shall) (?:delete|remove|erase|suppress)|within \d+ (?:business |calendar |working )?days)\b'
# Issue 111: a deletion they cannot vouch for, that only may have happened, or that depends on whether they held anything
# says nothing happened. "We cannot confirm that your data has been deleted", "it may have been removed" and "if we hold
# any records, they have been deleted" are set aside to the end of their sentence; "we can confirm it has been deleted" stays.
NOT_SAID = (r'\b(?:cannot|can ?not|can[\'’]?t|could ?n[o\'’]?t|unable to|not able to)\b (?:confirm|verify|guarantee|say|tell|state|determine)\b[^.!?;]*'
            r'|\b(?:may|might|could|should) (?:already |now )?have been\b[^.!?;]*'
            r'|\bif (?:any|there (?:is|are|was|were)|you (?:were|are|appear\w*) (?:in|on|listed)|(?:we|they|it|our (?:company|systems?|records|databases?)) (?:holds?|held|have|has|had|maintain\w*|stores?|stored|possess\w*|keeps?|kept|retain\w*|finds?|found|locate[sd]?))\b[^.!?;]*')
# "No data was deleted", "it has not been removed": said anywhere in the reply, the deletion did not happen, whatever else it
# says was "processed". Checked over the whole reply, unlike what is set aside, which takes words out of one sentence.
DENIED = (r'\b(?:have|has|had|was|were|is|are) not (?:yet )?(?:been )?(?:deleted|removed|erased|suppressed)\b'
          r'|\b(?:no|none of (?:your|the|our)) (?:personal )?(?:data|information|records?|details)\b[^.!?;]{0,30}?\b(?:was|were|has been|have been|is being|will be) (?:deleted|removed|erased|suppressed)\b'
          r'|\bnothing (?:was|has been|will be) (?:deleted|removed|erased|suppressed)\b')
# "We cannot confirm whether we hold information under another email": a search they say may have missed you closes nothing.
HEDGED = r'\b(?:cannot|can ?not|can[\'’]?t|could ?n[o\'’]?t|unable to|not able to)\b (?:confirm|say|tell|determine|rule out|guarantee)\b (?:whether|if)\b'
# "We have no record of receiving your request" is about the letter, not the person; "if no records are found, there is
# nothing to delete" says what would happen. Neither says they hold nothing on you.
NO_RECORD_OF_US = r'\bno (?:records?|trace) of (?:(?:your|the|a|an|any|this|our) )?(?:receiv|request|e-?mail|letter|message|correspondence|previous|prior|earlier)\w*\b[^.!?;]*|\bif\b[^,.!?;]*'
# "Your data has been deleted. For any future request, please use our online form" says how to ask next time; the
# deletion is the answer (PR 105).
NEXT_TIME = r'\b(?:for|in|with) (?:any |all )?(?:future|further|other|new|subsequent|additional) (?:requests?|enquir\w*|inquir\w*|questions?|privacy matters)\b[^.!?;]*'
# "We will send you an email confirming that your record has been opted out" tells what a later email will say (issue 97).
# Set aside from the promise to the end of its sentence; "we can confirm it has been deleted" and "it has been deleted,
# and you will receive a confirmation" still say it happened.
WILL_TELL = r'\b(?:will|[\'’]ll|shall) (?:send|e-?mail|notify|write|confirm|let you know|receive)\b[^.!?;]*'
# An out-of-office note says "unable to respond" or "cannot process email" about the sender's week, not about the request.
AUTOMATIC = r'(?:(?:re|fwd?|aw|tr) ?: ?)*(?:auto(?:matic)?[- ]?(?:reply|response)|out of (?:the )?office) ?:'
SET_ASIDE = {'done': NOT_SAID + '|' + NOT_YET + '|' + NOTHING_FOUND + '|' + PROMISED + '|' + WILL_TELL, 'wants_details': IF_WE_NEED, 'refused': NOT_YET + '|' + STILL_OPEN,
             'no_record': NO_RECORD_OF_US, 'use_form': NEXT_TIME}
# What rules a reading out wherever it is said in the reply. Both close a request, and a wrong close costs far more than a
# reply left for you to read, so either one gives way to a denial or a hedge anywhere in it.
NOT_IF = {'done': DENIED + '|' + HEDGED, 'no_record': HEDGED}
# "Please reply within 15 days. If you do not, we will be unable to complete the request" warns of a refusal that has not
# happened. NOT_YET stops at the comma, so the warning after it is set aside too, to the end of its sentence.
# Only a missing answer from you or to them: "if you do not reside in California, we cannot" is a refusal and stays.
# "Without your reply" warns only where it opens the sentence: "it was closed without a response and cannot be completed"
# says it has already happened, and that is a refusal.
IF_NO_ANSWER = (r'\bif (?:you|we) (?:do not|don\'?t|does not|doesn\'?t|did not|didn\'?t)(?:,| (?:reply|respond|verify|confirm|answer|complete|provide|hear|receive)\w*\b)'
                r'|\bif we (?:receive|hear) no\b|(?:^|(?<=[.!?;:])) *without (?:a|your) (?:reply|response)\b')
IF_NO_ANSWER = '(?:' + IF_NO_ANSWER + r')[^.!?;]{0,200}'
# The local part of a mailbox meant for privacy requests, when a reply lists one per team.
PRIVACY_INBOX = r'(?:privacy|dpo|gdpr|ccpa|dsar|dsr|data[._-]?(?:protection|privacy|requests?)|opt-?out|removals?)[\w.+-]*@'


def set_aside(kind, flat):
    """The reply without the words set aside for a rule. For "refused" it gives exactly what
    re.sub(SET_ASIDE['refused'], ' ', flat) gives, in time that grows with the length of the reply and not with its
    square: that pattern looks ahead to the end of the sentence from every letter, so a long reply with no full stops
    (a table, a footer, a pasted log) held up everything behind it. Here each sentence is asked once where its last
    still-open word is; before that word the pattern always matches where it stands, and after it only a "once ..."
    clause can. A warning about a missing answer (IF_NO_ANSWER) is taken out first; it starts at a fixed phrase and
    stops within its sentence, so it adds no square time."""
    if kind != 'refused':
        return re.sub(SET_ASIDE[kind], ' ', flat)
    flat = re.sub(IF_NO_ANSWER, ' ', flat)
    either, not_yet, out = re.compile(SET_ASIDE['refused']), re.compile(NOT_YET), []
    for piece in re.split(r'([.!?;])', flat):
        last, at = max((found.start() for found in re.finditer(STILL_OPEN_WORDS, piece)), default=-1), 0
        while True:
            found = (either if at <= last else not_yet).search(piece, at)
            if not found:
                break
            out += [piece[at:found.start()], ' ']
            at = found.end()
        out.append(piece[at:])
    return ''.join(out)


# The tool rewrites its own rules. A reply it cannot read costs you one line: a few words from it and what they meant.
# From then on it reads that reply by itself. learned.json holds the rules people sent in, so everyone's copy gets smarter.
LEARNED = json.loads((storage.DATA / 'learned.json').read_text(encoding='utf-8')) if (storage.DATA / 'learned.json').exists() else []


def teach(state, kind, phrase):
    phrase = ' '.join(str(phrase).lower().split())
    if kind not in MEANING or kind == 'unclear':
        raise errors.Oops('O significado precisa ser um destes: ' + ', '.join(k for k in MEANING if k != 'unclear') + '.')
    if not 2 <= len(phrase.split()) <= 12:
        raise errors.Oops('Dê de 2 a 12 palavras da resposta; foram ' + str(len(phrase.split())) + '. Um trecho curto que carregue o sentido basta.')
    if re.search(r'[\d@/]', phrase):
        raise errors.Oops('Deixe de fora números, endereços e links: uma regra é feita para ser compartilhada, então não leva nada sobre ninguém.')
    state['learned'] = [rule for rule in state.get('learned', []) if rule[1] != phrase] + [[kind, phrase]]
    return {'rules_you_taught': len(state['learned']), 'share': share(state)}


def share(state):  # what you taught it, with nothing about you in it; post it as an issue and every copy learns it
    return [kind + ': ' + phrase for kind, phrase in state.get('learned', [])]


# What is read of one reply from a mailbox or a paste. A broker's answer is a page or two; a rule that looks ahead through
# a sentence costs more the longer the reply, so one made very long on purpose could hold a run, and every run behind it.
READ_LIMIT = 100000


def classify(text, learned=()):
    flat = re.sub(NOT_ASKED, ' ', re.sub(NOT_NEEDED, ' ', ' '.join(str(text).lower().split())))
    said = {}

    def words_for(kind):  # the reply as a rule for this meaning reads it, or None where something in it rules the meaning out
        if kind not in said:
            said[kind] = None if kind in NOT_IF and re.search(NOT_IF[kind], flat) else set_aside(kind, flat) if kind in SET_ASIDE else flat
        return said[kind]
    # A rule someone taught is checked first, against the same words as the built-in rule for its meaning: a taught
    # "has been deleted" must not bring back what the safeguards above took out (issue 111).
    for kind, phrase in list(learned) + LEARNED:
        if kind in MEANING and phrase in (words_for(kind) or ''):
            return kind
    plain = re.sub(PT_NOT_ASKED, ' ', flat)
    pt = lambda kind: None if kind == 'done' and re.search(PT_DENIED, plain) else re.sub(PT_SET_ASIDE[kind], ' ', plain) if kind in PT_SET_ASIDE else plain
    for kind, pattern in REPLY_RULES:
        if words_for(kind) is not None and re.search(pattern, words_for(kind)) or pt(kind) is not None and re.search(PT_RULES[kind], pt(kind)):
            automatic = re.match(AUTOMATIC, flat) or re.match(r'(?:(?:re|enc|fw) ?: ?)*resposta automática', flat)
            return 'received' if kind == 'refused' and automatic else kind  # uma resposta automática não recusa nada
    return 'unclear'


# The broker's own number for the request (issue 115): "Ticket #48213", "Case Number: 00123456", "your request ID is
# DSR-10447", "Your request (12345) has been received", "[#REQ-237981]". Quoting it in a follow-up or a complaint shows the request entered their system. A
# number has a digit and at least four characters; ours (req-...) and dates are not theirs. Not "confirmation" or
# "code": those are what a broker sends to verify you, not a number for the request.
THEIR_LABEL = r'\b(?:ticket|case|request|reference|ref|incident|inquiry|enquiry|submission|dsar|dsr|protocolo|chamado|atendimento)(?:\s*(?:number|no\.?|num|id|n[º°o]\.?|número))?(?:\s+(?:is|é))?\s*[:#]?\s*\(?#?\s*([A-Za-z0-9][\w-]{3,40})'
THEIR_STAMP = r'#([A-Za-z]{2,8}-\d{3,})\b|\b((?:DSAR|DSR|REQ|CASE|TKT|INC)-\d{4,})\b'


def their_ref(text, ours=''):
    """The first number a broker's reply gives its request, in its own spelling; '' if none. `ours` is the reply as the
    rules read it, with every sentence of our own letters taken out: a number only in what we wrote is not theirs."""
    for match in re.finditer(THEIR_LABEL + '|' + THEIR_STAMP, str(text), re.I):
        number = next(part for part in match.groups() if part).rstrip('-_')
        if (re.search(r'\d', number) and len(number) >= 4 and not re.fullmatch(r'req-[0-9a-f]{8}', number, re.I)
                and not re.fullmatch(r'\d{1,4}[-_]\d{1,2}[-_]\d{1,4}', number) and (not ours or number.lower() in ours)):
            return number
    return ''


def find_ref(state, text):
    """Replies quote the subject line, and the subject line carries the reference."""
    for ref in re.findall(r'req-[0-9a-f]{8}', str(text).lower()):
        if ref in state['requests']:
            return ref
    return ''


def maybe_refs(state, text, most=9):
    """Requests a reply with no reference could answer (issue 115). Brokers rewrite subject lines, and the reference goes
    with them; what stays is the broker: its mail domain on a pasted From line or in a signature, or its name in the letter
    it quotes. A mail provider's domain says nothing, and a name counts only as whole words, without its legal form.
    Nothing is recorded from this: the person picks. A name is the weaker sign, since footers and dates carry names too
    ("Follow us on LinkedIn", "Wednesday"), and some brokers are called that."""
    flat = ' '.join(str(text).lower().split())
    def sign(broker):
        """2 when the reply carries the broker's own mail domain, 1 when only its name, 0 when neither."""
        domain = addresses.email_domain(broker.get('email'))
        if domain and domain not in inbound.SHARED_MAIL and re.search(r'(?<![\w-])' + re.escape(domain) + r'(?![\w-])', flat):
            return 2
        words = registry.name_key(broker.get('name', '')).split()
        return int(len(''.join(words)) >= 4 and bool(re.search(r'(?<!\w)' + r'\W+'.join(map(re.escape, words)) + r'(?!\w)', flat)))
    found = [(sign(state['brokers'].get(request['broker']) or {}), request) for request in state['requests'].values()]
    found = [(how, request) for how, request in found if how]
    # The person types the first number in a hurry, so the likeliest comes first: the company's own mail domain, then a
    # name alone; a request still open, then a closed one (a broker can confirm a deletion after an earlier receipt);
    # the latest letter, then older ones, then letters never marked sent (issue 96). A name alone still counts when a
    # domain matched too: a broker can answer from a privacy service's domain, not the one the letter went to.
    found.sort(key=lambda pair: (-pair[0], pair[1]['state'] in inbound.CLOSED, -(pair[1].get('sent_at') or 0)))
    return [request['ref'] for _, request in found[:most]]


def about(state, ref):
    """One line that tells requests apart: the reference, the company, when the letter went, where it stands."""
    request = state['requests'][ref]
    company = (state['brokers'].get(request['broker']) or {}).get('name', request['broker'])
    went = 'enviado ' + clock.day(request['sent_at']) if request.get('sent_at') else ''
    theirs = 'protocolo ' + request['their_ref'] if request.get('their_ref') else ''
    return '  '.join(part for part in (ref, company, went, tracker.STATE_WORDS.get(request['state'], request['state']), theirs) if part)


# Replies quote the letter they answer, and our letters name the very outcomes the rules look for: "the specific reason
# any part of this request is declined", "if you hold no record matching the details", "you have asked for an identity
# document". Read as the broker's words, a quoted reminder closes a request that is still open and a quoted answer counts
# as a second refusal. So every sentence the tool writes on a request is taken out of the reply before it is read.
def our_letters(state, request):
    """Everything this tool writes on a request, in its current words, the way a broker would quote it back."""
    profile, broker, law, ref = person.for_broker(state['profile'], state['brokers'][request['broker']]), state['brokers'][request['broker']], request['law'], request['ref']
    letters = [request['subject'], request['body'], templates.form_text(profile, law, ref, broker), templates.ID_WALL, templates.ID_WALL_PT]
    letters += [templates.first_letter(profile, broker, law, ref, everything)[1] for everything in (None, True, False)]
    if request.get('sent_at'):
        letters += [templates.reminder_letter(profile, broker, law, request)[1]] + [templates.answer_letter(profile, broker, law, request, kind)[1] for kind in templates.ANSWERS]
        letters += [templates.final_notice(profile, broker, law, request)[1]] if laws.REGULATOR[law][0] else []
    return letters


def without_our_words(text, letters):
    """The reply with our sentences taken out, wherever they are quoted and however they are marked (>) or rewrapped.
    A sentence is matched word for word, whatever stands between the words: a helpdesk that re-spaces a quote ("above ,
    say so") or swaps its quote marks still quoted us, and what is left would read as the broker's own words (issue 111)."""
    def flat(words):
        return ' '.join(str(words).lower().replace('’', "'").split())
    reply = flat(re.sub(r'(?m)^[ \t]*(?:>[ \t]?)+', ' ', str(text)))
    for letter in letters:
        for sentence in {flat(part) for line in str(letter).splitlines() for part in re.split(r'(?<=[.!?])\s+', line)}:
            words = re.findall(r'\w+', sentence)
            if len(sentence.split()) >= 3 and words:  # whole sentences only, never a stray word that could be part of theirs
                reply = re.sub(r'(?<!\w)' + r'\W+'.join(map(re.escape, words)) + r'(?!\w)', ' ', reply)
    return reply


def read_reply(state, ref, text):
    """Record a broker's reply and say what to do. Returns the answer to send, if there is one."""
    profile = person.need_profile(state)
    if not str(text).strip():
        raise errors.Oops('Essa resposta está vazia. Cole o que a empresa escreveu.')
    given = str(ref or '').strip()
    ref = given or find_ref(state, text)
    if not ref:
        maybe = maybe_refs(state, text)
        raise errors.Oops('Não consigo dizer a qual pedido esta resposta se refere. Informe a referência: ela está no assunto e se parece com req-1a2b3c4d. '
                          + ('A resposta cita uma empresa para quem você escreveu, então pode ser sobre: ' + '; '.join(about(state, key) for key in maybe) + '.' if maybe else
                             'Buscar a empresa pelo nome mostra as referências das suas cartas para ela.'))
    request = state['requests'].get(ref)
    if not request:
        raise errors.Oops('Nenhum pedido com a referência ' + ref + '.')
    text = str(text)[:READ_LIMIT]  # the reference was looked for in all of it; the rules read the first pages
    # Issue 113: a reference given by hand, for a reply that names only another broker's requests, is a mix-up of files
    # that would close the wrong request. One of the same broker's other requests is its own business.
    company = lambda key: (state['brokers'].get(state['requests'][key]['broker']) or {}).get('name', state['requests'][key]['broker'])
    named = [key for key in dict.fromkeys(re.findall(r'req-[0-9a-f]{8}', str(text).lower())) if key in state['requests']]
    if given and named and given not in named and all(state['requests'][key]['broker'] != request['broker'] for key in named):
        raise errors.Oops('Esta resposta cita ' + ', '.join(key + ' (' + company(key) + ')' for key in named) + ', não ' + given + ' (' + company(given) + '). '
                          'Nada foi registrado. Confira se é a resposta certa; se ela responde mesmo ' + given + ', tire a outra referência dela e cole de novo.')
    noted = ''
    if request['state'] == 'draft':
        # Issue 96: the letter went from the send page and nobody told the tool, or it went once and was redrafted to a
        # new address the broker gave (sent_at is set then). A reply naming the request says it reached them, so it is
        # recorded as sent (an earlier sent_at is kept; the deadline counts from today) and read like any other reply.
        tracker.mark_sent(state, [ref])
        noted = ' (Ele ainda constava como não enviado. A resposta deles mostra que chegou, então agora está registrado como enviado.)'
    theirs = without_our_words(text, our_letters(state, request))
    broker, kind = state['brokers'][request['broker']], classify(theirs, state.get('learned', ()))
    result = {'ref': ref, 'broker': broker['name'], 'kind': kind, 'meaning': MEANING[kind] + noted, 'answer': None}
    records.log(request, 'Resposta: ' + kind + '.')
    number = their_ref(text, theirs)
    if number and number != request.get('their_ref'):  # the first one stays theirs; a later one is kept in the log
        records.log(request, 'Protocolo deles: ' + number + '.')
        request.setdefault('their_ref', number)
        result['their_ref'] = request['their_ref']
    if kind == 'unclear':
        result['meaning'] += ' Depois me ensine, para eu ler a próxima sozinha: ensinar TIPO "algumas palavras dela". TIPO é um destes: ' + ', '.join(k for k in MEANING if k != 'unclear') + '.'
    broker_domain = addresses.email_domain(broker.get('email'))
    named = [a for a in re.findall(r'(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+', str(text).lower()) if kind == 'moved' and a != broker.get('email', '').lower() and broker_domain and addresses.plain_domain(a) == broker_domain]
    # "Contact the right team: sales@..., billing@..., privacy@..." names many; the privacy one is ours, not the first.
    moved = next((a for a in named if re.match(PRIVACY_INBOX, a)), named[0] if named else '')
    # Their newer word makes what waits to go to them out of date (issues 49 and 50): a new excuse gets its own answer, and
    # "done", "nothing held", a bounce or a new address leaves nothing to send. "Received", a link to click or a reply
    # nobody can read changes nothing, so the mail waiting for them stays.
    out_of_date = bool(moved) or kind in ('done', 'no_record', 'bounced') or kind in templates.ANSWERS
    if out_of_date:  # what they say now replaces it; it is set aside, never counted as sent
        records.clear_mail(state, lambda item: item['ref'] == ref, sent=False)
    if moved:  # only an address on the broker's own domain is believed; anything else could be anyone
        broker['email'] = moved
        request.update(state='draft', draft=outbound.write_draft(profile, moved, request['subject'], request['body'], ref, 'request'))
        result['meaning'] += ' A carta agora vai para ' + moved + '. Ela está na sua página de envio.'
    elif kind == 'use_form' and request['state'] != 'form' and any(re.search(r'\bform submitted\b|\bformulário (?:de lembrete )?enviado\b', line, re.I) for line in request['log']):
        # Their form already went in, so a second "use our form" reply changes nothing. Such a reply is often a new copy
        # of their autoreply, and a move back to the forms page asks for the form twice and restarts the clock.
        result['meaning'] = 'Eles apontam de novo para o formulário, mas ele já foi enviado, então nada muda.'
    elif kind in ('use_form', 'bounced') and addresses.form_url(broker):
        # You are right here, so filling their form beats arguing about it by email: the form they named, not just their home page.
        request.update(state='form', via='form', body=templates.form_text(profile, request['law'], ref, broker))
        link = formcheck.form_link(text, broker, person.for_broker(profile, broker), ref) if kind == 'use_form' else ''  # a link carrying your per-broker address is yours alone too
        if link:
            request['form_url'] = link
        result['form'] = formcheck.request_form(state, request)
        result['meaning'] += ' Ele está na sua página de formulários agora: rode "formularios".'
        set_aside = formcheck.strangers_forms(text, broker) if kind == 'use_form' else []
        if set_aside:
            result['meaning'] += (' A resposta também traz um link de Google Forms (' + ', '.join(set_aside) + '). Qualquer um pode criar um, e não é o formulário que o cadastro deles indica, '
                                  'então deixei fora da sua página de formulários. Se você sabe que é deles, rode "verform ' + ref + ' ' + set_aside[0] + '" para ver o que ele pede antes.')
    elif kind in ('done', 'no_record', 'bounced'):
        request['state'] = kind
    elif kind == 'received':
        request['state'] = 'acknowledged' if request['state'] == 'sent' else request['state']
    elif kind in templates.ANSWERS:
        if kind in request['answers'] or 'final_notice' in request['answers']:
            # They said it twice. One final notice, then the regulator.
            request['state'] = 'refused'
            if 'final_notice' in request['answers']:
                result['meaning'] += ' Você já enviou o aviso final. Veja em "cobrar" onde reclamar.'
            elif laws.REGULATOR[request['law']][0]:
                subject, body = templates.final_notice(profile, broker, request['law'], request)
                request['answers'].append('final_notice')
                request['notice_due'] = clock.now() + laws.NOTICE_DAYS * clock.DAY
                result['answer'] = {'to': broker['email'], 'subject': subject, 'body': body, 'draft': records.queue(state, profile, broker, ref, 'final-notice', subject, body), 'kind': 'final_notice'}
                records.log(request, 'Aviso final escrito. Eles têm ' + str(laws.NOTICE_DAYS) + ' dias.')
            else:
                result['meaning'] += ' ' + laws.REGULATOR[request['law']][1]
        else:
            subject, body = templates.answer_letter(profile, broker, request['law'], request, kind)
            request['answers'].append(kind)
            request['state'] = 'answered'
            result['answer'] = {'to': broker['email'], 'subject': subject, 'body': body, 'draft': records.queue(state, profile, broker, ref, 'answer-' + kind, subject, body), 'kind': kind}
            records.log(request, 'Resposta escrita (' + kind + ').')
    return result
