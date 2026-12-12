"""O config.ini: como a ferramenta age sem ninguém olhando, e o que ela devolve (resumo e prazos.ics)."""

import contextlib
import io
import os
import smtplib
from pathlib import Path
from unittest import mock

from larga_meus_dados import commands, config, errors, storage, tracker

from tests.support import FdbCase


BR = {'more-br-a': {'name': 'Birô Exemplo', 'email': 'dpo@biro.example', 'only': ['brazil']},
      'more-br-b': {'name': 'Exemplo Mailing', 'email': 'dpo@mailing.example', 'only': ['brazil']},
      'ca-abroad': {'name': 'Abroad Example', 'email': 'privacy@abroad.example'}}


class ConfigTests(FdbCase):
    def write(self, text):
        Path(config.path()).write_text(text, encoding='utf-8')

    def test_without_a_config_nothing_changes(self):
        self.assertFalse(config.path().exists())
        self.assertIsNone(storage.load()['profile'])
        self.assertFalse(config.only_home_country())
        self.assertEqual(config.number('rotina', 'cartas_novas_por_rodada', 20), 20)

    def test_the_template_is_written_once_and_every_option_in_it_is_off(self):
        file, made = config.create()
        self.assertTrue(made)
        self.assertIn('LMD_SMTP_PASS', file.read_text(encoding='utf-8'))
        self.assertFalse(config.create()[1], 'an existing file is never written over')
        self.assertIsNone(storage.load()['profile'], 'a fresh template sets nothing')

    def test_your_details_come_from_the_config_with_no_questions(self):
        self.write('[voce]\nnome = Ana Exemplo\nemail = ana@example.com\ncidade = Brasília\nestado = DF\n')
        profile = storage.load()['profile']
        self.assertEqual((profile['name'], profile['place'], profile['region']), ('Ana Exemplo', 'brazil', 'DF'))
        self.write('[voce]\nnome = Ana Exemplo\n')
        with self.assertRaisesRegex(errors.Oops, 'nome e email juntos'):
            storage.load()
        self.write('[voce]\nnome = Ana Exemplo\nemail = isto não é e-mail\n')
        with self.assertRaisesRegex(errors.Oops, r'\[voce\]'):
            storage.load()

    def test_scope_skip_words_and_work_contact_sellers(self):
        self.write('[voce]\nnome = Ana Exemplo\nemail = ana@example.com\n[empresas]\nalcance = brasil\npular = mailing\nvendedores_de_contatos_profissionais = sim\n')
        state = storage.load()
        state['brokers'] = dict(BR)
        made = tracker.prepare(state, 10)
        self.assertEqual([r['broker'] for r in made], ['more-br-a'], 'abroad left out by scope, the mailing seller by its word')
        self.assertTrue(storage.load().get('business'), 'work-contact sellers are turned on by the config')
        self.write('[empresas]\nalcance = metade\n')
        with self.assertRaisesRegex(errors.Oops, 'brasil ou todas'):
            config.only_home_country()

    def test_a_bad_value_is_said_plainly(self):
        self.write('[rotina]\nenviar_automaticamente = talvez\ncartas_novas_por_rodada = muitas\n')
        with self.assertRaisesRegex(errors.Oops, 'sim ou nao'):
            config.flag('rotina', 'enviar_automaticamente')
        with self.assertRaisesRegex(errors.Oops, 'entre 1 e 1000'):
            config.number('rotina', 'cartas_novas_por_rodada', 20)

    def test_an_environment_variable_beats_the_config(self):
        self.write('[email]\nservidor_smtp = smtp.config.example\nservidor_imap = imap.config.example\n')
        with mock.patch.dict(os.environ, {'LMD_SMTP_HOST': 'smtp.env.example'}):
            os.environ.pop('LMD_IMAP_HOST', None)
            storage.load()
            self.assertEqual(os.environ['LMD_SMTP_HOST'], 'smtp.env.example')
            self.assertEqual(os.environ['LMD_IMAP_HOST'], 'imap.config.example')
            os.environ.pop('LMD_IMAP_HOST', None)

    def test_auto_follows_the_config_and_the_command_line_wins(self):
        self.write('[voce]\nnome = Ana Exemplo\nemail = ana@example.com\n[rotina]\ncartas_novas_por_rodada = 1\n[calendario]\ngerar_arquivo_ics = sim\n')
        state = storage.load()
        state['brokers'] = dict(BR)
        with mock.patch.object(tracker.roster, 'load_brokers', side_effect=OSError('offline')), contextlib.redirect_stdout(io.StringIO()) as shown:
            commands.do_auto(state)
        self.assertEqual(len(state['requests']), 1, 'the config says one letter a run')
        self.assertIn('prazos.ics', shown.getvalue())
        with mock.patch.object(tracker.roster, 'load_brokers', side_effect=OSError('offline')), contextlib.redirect_stdout(io.StringIO()):
            commands.do_auto(state, limit=5)
        self.assertEqual(len(state['requests']), 3, 'the command line beats the config')

    def test_the_calendar_has_one_event_per_deadline_and_stable_ids(self):
        self.write('[voce]\nnome = Ana Exemplo\nemail = ana@example.com\n[calendario]\ngerar_arquivo_ics = sim\n')
        state = storage.load()
        state['brokers'] = dict(BR)
        request = tracker.prepare(state, 1)[0]
        tracker.mark_sent(state, [request['ref']])
        storage.save(state)
        ics = (storage.home() / 'outbox' / 'prazos.ics').read_bytes()
        self.assertTrue(ics.startswith(b'BEGIN:VCALENDAR\r\n') and ics.endswith(b'END:VCALENDAR\r\n'))
        self.assertEqual(ics.count(b'BEGIN:VEVENT'), 1)
        self.assertIn(('UID:' + request['ref'] + '-prazo@larga-meus-dados').encode(), ics)
        self.assertIn('Birô Exemplo'.encode('utf-8'), ics)

    def test_the_summary_goes_to_your_own_address_and_only_with_a_password(self):
        self.write('[voce]\nnome = Ana Exemplo\nemail = ana@example.com\n[resumo]\nenviar_por_email = sim\n')
        state = storage.load()
        state['brokers'] = dict(BR)
        sent = []

        class Server:
            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def starttls(self, **kwargs):
                pass

            def login(self, user, password):
                pass

            def send_message(self, message):
                sent.append(message)
                return {}

        with mock.patch.object(tracker.roster, 'load_brokers', side_effect=OSError('offline')), contextlib.redirect_stdout(io.StringIO()) as shown:
            commands.do_auto(state)
        self.assertIn('Resumo não enviado: defina LMD_SMTP_PASS', shown.getvalue())
        with mock.patch.dict(os.environ, {'LMD_SMTP_PASS': 'app-password-for-tests'}), mock.patch.object(tracker.roster, 'load_brokers', side_effect=OSError('offline')), \
                contextlib.redirect_stdout(io.StringIO()) as shown:
            commands.do_auto(state)
        self.assertIn('Resumo não enviado: Esta ferramenta não conhece o servidor', shown.getvalue(), 'an unknown mail server never stops the run')
        with mock.patch.dict(os.environ, {'LMD_SMTP_PASS': 'app-password-for-tests', 'LMD_SMTP_HOST': 'smtp.example.com'}), mock.patch.object(smtplib, 'SMTP', Server), \
                mock.patch.object(tracker.roster, 'load_brokers', side_effect=OSError('offline')), mock.patch('time.sleep'), contextlib.redirect_stdout(io.StringIO()) as shown:
            commands.do_auto(state)
        summary = [m for m in sent if m['Subject'].startswith('Resumo do larga-meus-dados')]
        self.assertEqual(len(summary), 1)
        self.assertEqual(summary[0]['To'], 'ana@example.com')
        self.assertIn('Situação geral', summary[0].get_content())
        self.assertIn('Resumo enviado para ana@example.com', shown.getvalue())


class McpDeadlineTests(FdbCase):
    def test_an_ai_gets_every_open_deadline_with_an_id_that_never_changes(self):
        from larga_meus_dados import mcp_server, person
        state = storage.load()
        person.set_profile(state, 'Ana Exemplo', 'ana@example.com', '', '', '', 'brazil')
        state['brokers'] = dict(BR)
        request = tracker.prepare(state, 1)[0]
        tracker.mark_sent(state, [request['ref']])
        storage.save(state)
        first = mcp_server.call_tool('lmd_deadlines', {})
        again = mcp_server.call_tool('lmd_deadlines', {})
        self.assertEqual(len(first['deadlines']), 1)
        self.assertEqual(first['deadlines'][0]['id'], request['ref'] + '-prazo')
        self.assertEqual(first['deadlines'], again['deadlines'])
        self.assertTrue(first['calendar_file'].endswith('prazos.ics'))
        self.assertIn('lmd_deadlines', [tool[0] for tool in mcp_server.TOOLS])


class WizardTests(FdbCase):
    def test_answers_go_into_the_file_and_the_comments_stay(self):
        answers = iter(['Ana Exemplo', 'isto não', 'ana@example.com', 'Brasília', 'DF', 'talvez', 's', ''])
        with mock.patch('larga_meus_dados.prompts.ask', lambda label, default='': next(answers) or default), contextlib.redirect_stdout(io.StringIO()):
            commands.do_config(questions=True)
        text = config.path().read_text(encoding='utf-8')
        for line in ('nome = Ana Exemplo', 'email = ana@example.com', 'cidade = Brasília', 'estado = DF', 'alcance = brasil', 'enviar_automaticamente = nao'):
            self.assertIn('\n' + line + '\n', text)
        self.assertIn('LMD_SMTP_PASS', text, 'the explanations are kept')
        self.assertTrue(config.only_home_country())
        self.assertEqual(storage.load()['profile']['name'], 'Ana Exemplo')

    def test_a_second_run_offers_what_is_there(self):
        config.set_values({('voce', 'nome'): 'Ana Exemplo', ('voce', 'email'): 'ana@example.com', ('empresas', 'alcance'): 'todas'})
        seen = []
        with mock.patch('larga_meus_dados.prompts.ask', lambda label, default='': seen.append(default) or default), contextlib.redirect_stdout(io.StringIO()):
            commands.do_config(questions=True)
        self.assertEqual(seen[:2], ['Ana Exemplo', 'ana@example.com'])
        self.assertEqual(seen[4], 'n', 'todas is offered as "not only Brazil"')
        self.assertEqual(config.text('empresas', 'alcance'), 'todas')

    def test_set_values_adds_missing_sections_and_refuses_comment_marks(self):
        config.path().write_text('[voce]\nnome = Ana\n', encoding='utf-8')
        config.set_values({('empresas', 'pular'): 'mailing, procob'})
        self.assertEqual(config.words('empresas', 'pular'), ['mailing', 'procob'])
        with self.assertRaises(errors.Oops):
            config.set_values({('voce', 'nome'): 'Ana # Exemplo'})

    def test_without_a_keyboard_only_the_template_is_made(self):
        with mock.patch('sys.stdin.isatty', return_value=False), contextlib.redirect_stdout(io.StringIO()) as out:
            commands.do_config()
        self.assertIn('Criei o arquivo', out.getvalue())
        self.assertIn('# nome = Seu Nome Completo', config.path().read_text(encoding='utf-8'))
