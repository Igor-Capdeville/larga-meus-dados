"""diagnostico: uma linha por peça, dizendo o que falta, sem mudar nada."""

import contextlib
import io
import json
import tempfile
from pathlib import Path
from unittest import mock

from larga_meus_dados import claude_app, cli, doctor

from tests.support import FdbCase


class DoctorTests(FdbCase):
    def setUp(self):
        super().setUp()
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.file = Path(place.name) / claude_app.FILE
        for name in ('registered', 'targets'):
            patch = mock.patch.object(claude_app, name, getattr(self, 'fake_' + name))
            patch.start()
            self.addCleanup(patch.stop)

    def fake_registered(self, files=None):
        return [(self.file, claude_app.read(self.file).get('mcpServers', {}).get(claude_app.SERVER))] if self.file.exists() else []

    def fake_targets(self, *args):
        return [self.file]

    def parts(self):
        return {part: (status, detail) for status, part, detail in doctor.checks()}

    def test_a_fresh_install_says_what_to_do_next(self):
        parts = self.parts()
        self.assertEqual(parts['Seus dados'][0], doctor.FAIL)
        self.assertIn('configurar-automacao', parts['Seus dados'][1])
        self.assertIn('conectar-claude', parts['App Claude'][1])
        self.assertEqual(parts['Python'][0], doctor.OK)
        text, failed = doctor.report()
        self.assertTrue(failed)
        self.assertIn('FALTA', text)

    def test_everything_in_place(self):
        Path(self.folder.name, 'config.ini').write_text('[voce]\nnome = Ana Exemplo\nemail = ana@example.com\n', encoding='utf-8')
        claude_app.connect([self.file])
        parts = self.parts()
        self.assertEqual(parts['Seus dados'], (doctor.OK, 'Ana Exemplo, ana@example.com'))
        self.assertEqual(parts['App Claude'][0], doctor.OK)
        self.assertFalse(doctor.report()[1])

    def test_a_moved_script_is_caught(self):
        self.file.write_text(json.dumps({'mcpServers': {claude_app.SERVER: {'command': 'python', 'args': [str(Path(self.folder.name, 'sumiu', 'larga_meus_dados.py')), 'mcp']}}}), encoding='utf-8')
        self.assertIn('não existe mais', self.parts()['App Claude'][1])

    def test_a_broken_config_is_named(self):
        Path(self.folder.name, 'config.ini').write_text('[voce]\nnome = Ana Exemplo\n', encoding='utf-8')
        status, detail = self.parts()['config.ini']
        self.assertEqual(status, doctor.FAIL)
        self.assertIn('nome e email juntos', detail)

    def test_the_password_is_never_shown(self):
        with mock.patch.dict('os.environ', {'LMD_SMTP_PASS': 'abcd efgh ijkl mnop'}):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                cli.main(['diagnostico'])
        self.assertNotIn('abcd', out.getvalue())
        self.assertIn('Senha de app', out.getvalue())
