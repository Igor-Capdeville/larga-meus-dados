"""conectar-claude: o servidor entra no arquivo certo do app Claude, sem estragar o que já estava lá."""

import contextlib
import io
import json
import tempfile
from pathlib import Path
from unittest import mock

from larga_meus_dados import claude_app, cli, errors

from tests.support import FdbCase


class ClaudeAppTests(FdbCase):
    def setUp(self):
        super().setUp()
        self.place = tempfile.TemporaryDirectory()
        self.addCleanup(self.place.cleanup)
        self.home = Path(self.place.name)

    def test_windows_finds_the_store_package_and_appdata(self):
        roaming, local = self.home / 'AppData' / 'Roaming', self.home / 'AppData' / 'Local'
        (roaming / 'Claude').mkdir(parents=True)
        (local / 'Packages' / 'Claude_abc123').mkdir(parents=True)
        (local / 'Packages' / 'Outro_app').mkdir(parents=True)
        files = claude_app.targets('win32', {'APPDATA': str(roaming), 'LOCALAPPDATA': str(local)}, self.home)
        self.assertEqual(files, [roaming / 'Claude' / claude_app.FILE, local / 'Packages' / 'Claude_abc123' / 'LocalCache' / 'Roaming' / 'Claude' / claude_app.FILE])

    def test_windows_store_only(self):
        local = self.home / 'AppData' / 'Local'
        (local / 'Packages' / 'Claude_abc123').mkdir(parents=True)
        files = claude_app.targets('win32', {'APPDATA': str(self.home / 'AppData' / 'Roaming'), 'LOCALAPPDATA': str(local)}, self.home)
        self.assertEqual(files, [local / 'Packages' / 'Claude_abc123' / 'LocalCache' / 'Roaming' / 'Claude' / claude_app.FILE])

    def test_no_app_yet_uses_the_usual_place(self):
        self.assertEqual(claude_app.targets('darwin', {}, self.home), [self.home / 'Library' / 'Application Support' / 'Claude' / claude_app.FILE])
        self.assertEqual(claude_app.targets('linux', {}, self.home), [self.home / '.config' / 'Claude' / claude_app.FILE])

    def test_other_servers_stay_and_a_backup_is_kept(self):
        file = self.home / 'Claude' / claude_app.FILE
        file.parent.mkdir()
        file.write_text('\ufeff{"mcpServers": {"outro": {"command": "node"}}, "tema": "escuro"}', encoding='utf-8')
        entry = {'command': 'C:/Python/python.exe', 'args': ['C:/lmd/larga_meus_dados.py', 'mcp']}
        self.assertEqual(claude_app.connect([file], entry), [(file, 'novo')])
        data = json.loads(file.read_text(encoding='utf-8'))
        self.assertEqual(data['mcpServers']['outro'], {'command': 'node'})
        self.assertEqual(data['mcpServers'][claude_app.SERVER], entry)
        self.assertEqual(data['tema'], 'escuro')
        self.assertIn('outro', file.with_name(file.name + claude_app.BACKUP_SUFFIX).read_text(encoding='utf-8-sig'))
        self.assertEqual(claude_app.connect([file], entry), [(file, 'já estava')])
        self.assertEqual(claude_app.registered([file]), [(file, entry)])
        self.assertEqual(claude_app.disconnect([file]), [file])
        self.assertNotIn(claude_app.SERVER, json.loads(file.read_text(encoding='utf-8'))['mcpServers'])

    def test_a_broken_file_is_never_touched(self):
        file = self.home / claude_app.FILE
        file.write_text('{"mcpServers": {', encoding='utf-8')
        with self.assertRaisesRegex(errors.Oops, 'Nada foi mudado'):
            claude_app.connect([file], {'command': 'python', 'args': []})
        self.assertEqual(file.read_text(encoding='utf-8'), '{"mcpServers": {')

    def test_the_launcher_uses_this_python_and_the_repository_script(self):
        entry = claude_app.launcher()
        self.assertEqual(entry['args'][-1], 'mcp')
        self.assertTrue(entry['args'][0].endswith('larga_meus_dados.py'))
        self.assertEqual(entry['env'], {'LMD_HOME': self.folder.name})

    def test_the_store_alias_is_recognised(self):
        self.assertTrue(claude_app.store_alias(r'C:\Users\Ana\AppData\Local\Microsoft\WindowsApps\python.exe'))
        self.assertFalse(claude_app.store_alias(r'C:\Users\Ana\AppData\Local\Python\pythoncore-3.14-64\python.exe'))

    def test_the_command(self):
        file = self.home / claude_app.FILE
        out = io.StringIO()
        with mock.patch.object(claude_app, 'targets', return_value=[file]), contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(['conectar-claude']), 0)
        self.assertIn('Registrado em', out.getvalue())
        self.assertIn('conversa NOVA', out.getvalue())
        self.assertIn(claude_app.SERVER, json.loads(file.read_text(encoding='utf-8'))['mcpServers'])
