"""O que esta edição acrescenta: cartas em português para empresas brasileiras, a leitura das respostas delas e a
lista de empresas brasileiras."""

import json
import unittest
from pathlib import Path

from larga_meus_dados import laws, person, registry, replies, templates, tracker

from tests.support import FdbCase


class BrasilTests(FdbCase):
    def setUp(self):
        super().setUp()
        person.set_profile(self.state, 'Ana Exemplo', 'ana@example.com', 'Brasília', 'DF', 'Brasil', 'brazil')

    def test_brazil_is_the_first_place_offered(self):
        self.assertEqual(list(laws.PLACES)[0], 'brazil')

    def test_a_brazilian_company_gets_the_letter_in_portuguese_under_the_lgpd(self):
        broker = {'name': 'Empresa Exemplo', 'email': 'dpo@empresa.example', 'only': ['brazil']}
        subject, body = templates.first_letter(self.state['profile'], broker, 'lgpd', 'req-00000000')
        self.assertIn('art. 18', subject)
        self.assertIn('Lei nº 13.709/2018', body)
        self.assertIn('Encarregado', body)
        self.assertIn('Referência req-00000000.', body)
        self.assertNotIn('Under Article 18', body)

    def test_a_company_abroad_still_gets_the_letter_in_english(self):
        broker = {'name': 'Example Broker', 'email': 'privacy@broker.example.com'}
        _, body = templates.first_letter(self.state['profile'], broker, 'lgpd', 'req-00000000')
        self.assertIn('Law No. 13,709/2018', body)
        self.assertNotIn('Encarregado', body)

    def test_credit_bureaus_are_also_asked_to_cancel_the_cadastro_positivo(self):
        bureau = {'name': 'Birô Exemplo', 'email': 'dpo@biro.example', 'only': ['brazil'], 'positivo': True}
        other = {'name': 'Outra Exemplo', 'email': 'dpo@outra.example', 'only': ['brazil']}
        self.assertIn('Lei nº 12.414/2011', templates.first_letter(self.state['profile'], bureau, 'lgpd', 'req-00000000')[1])
        self.assertNotIn('Lei nº 12.414/2011', templates.first_letter(self.state['profile'], other, 'lgpd', 'req-00000000')[1])

    def test_answers_and_the_final_notice_are_in_portuguese_too(self):
        broker = {'name': 'Empresa Exemplo', 'email': 'dpo@empresa.example', 'only': ['brazil']}
        request = {'ref': 'req-00000000', 'subject': 'Assunto', 'sent_at': 1, 'state': 'sent'}
        for kind in templates.ANSWERS:
            self.assertIn('Escrevo sobre a minha requisição', templates.answer_letter(self.state['profile'], broker, 'lgpd', request, kind)[1])
        notice = templates.final_notice(self.state['profile'], broker, 'lgpd', request)[1]
        self.assertIn('Agência Nacional de Proteção de Dados (ANPD)', notice)
        self.assertIn('Enviei a vocês uma requisição de titular', templates.reminder_letter(self.state['profile'], broker, 'lgpd', request)[1])

    def test_portuguese_replies_are_read(self):
        cases = {
            'Informamos que seus dados foram excluídos de nossa base.': 'done',
            'Seus dados não foram excluídos, pois são mantidos com base na proteção ao crédito.': 'refused',
            'Não localizamos nenhum registro em nome do titular.': 'no_record',
            'Recebemos sua solicitação, protocolo 123456. Responderemos em até 15 dias.': 'received',
            'Para darmos andamento, informe o seu CPF e a data de nascimento.': 'wants_details',
            'Envie uma cópia do seu RG ou da sua CNH.': 'wants_id',
            'Não é necessário enviar documento. Recebemos sua solicitação.': 'received',
            'Para exercer seus direitos, acesse o nosso portal do titular.': 'use_form',
            'Assim que os dados forem excluídos, avisaremos.': 'unclear',
            'Seus dados ainda não foram excluídos; a solicitação está em análise.': 'received',
        }
        for text, kind in cases.items():
            with self.subTest(text=text):
                self.assertEqual(replies.classify(text), kind)

    def test_brazilian_companies_are_on_the_list_and_written_to_first(self):
        shipped = json.loads((Path(registry.__file__).parent / 'data' / 'more_brokers.json').read_text(encoding='utf-8'))['brokers']
        brazilian = [broker for broker in shipped if broker.get('only') == ['brazil']]
        self.assertGreaterEqual(len(brazilian), 15)
        self.assertTrue(any(broker.get('positivo') for broker in brazilian))
        self.state['brokers'] = {'zz-abroad': {'name': 'AAA Abroad', 'email': 'privacy@abroad.example.com'},
                                 'more-br': {'name': 'ZZZ Brasil', 'email': 'dpo@zzz.example', 'only': ['brazil']}}
        made = tracker.prepare(self.state, 1)
        self.assertEqual(made[0]['broker'], 'more-br')
        self.assertIn('Encarregado', made[0]['body'])

    def test_a_brazilian_protocol_number_is_kept(self):
        for text, number in (('Recebemos sua solicitação. Protocolo 556677.', '556677'), ('Seu chamado nº 2026-ABC123 foi aberto.', '2026-ABC123'),
                             ('Protocolo: LGPD-99881', 'LGPD-99881')):
            with self.subTest(text=text):
                self.assertEqual(replies.their_ref(text), number)

    def test_free_steps_for_brazil_each_link_an_official_page(self):
        steps = person.more(self.state)
        self.assertTrue(any('naomeperturbe.com.br' in step for step in steps))
        self.assertTrue(all('https://' in step for step in steps))


if __name__ == '__main__':
    unittest.main()
