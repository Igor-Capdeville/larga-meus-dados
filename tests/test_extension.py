"""A extensão do app Claude (.mcpb): o manifesto acompanha a ferramenta e os dados do formulário chegam até as cartas."""

import importlib.util
import json
import os
import tempfile
import zipfile
from pathlib import Path
from unittest import mock

from larga_meus_dados import VERSION, config, mcp_server, storage

from tests.support import FdbCase


ROOT = Path(__file__).resolve().parent.parent


def builder():
    spec = importlib.util.spec_from_file_location('build_mcpb', ROOT / 'tools' / 'build_mcpb.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ExtensionTests(FdbCase):
    def test_the_manifest_lists_every_tool_and_this_version(self):
        manifest = builder().manifest()
        self.assertEqual(manifest['version'], VERSION)
        self.assertEqual([tool['name'] for tool in manifest['tools']], [name for name, *_ in mcp_server.TOOLS])
        self.assertEqual(manifest['server']['mcp_config']['platform_overrides']['win32']['command'], 'py')
        env = manifest['server']['mcp_config']['env']
        self.assertEqual(set(env), set(config.FROM_ENVIRONMENT.values()))
        self.assertNotIn('LMD_SMTP_PASS', json.dumps([env, manifest['user_config']]), 'the app password is never asked for here')

    def test_the_bundle_carries_the_tool_and_its_lists(self):
        with tempfile.TemporaryDirectory() as place:
            out = builder().build(Path(place) / 'x.mcpb')
            names = zipfile.ZipFile(out).namelist()
        self.assertIn('manifest.json', names)
        self.assertIn('larga_meus_dados.py', names)
        self.assertIn('src/larga_meus_dados/data/more_brokers.json', names)
        self.assertFalse([name for name in names if '__pycache__' in name or name.startswith(('tests/', '.git'))])

    def test_the_form_values_reach_the_profile(self):
        values = {'LMD_NOME': 'Ana Exemplo', 'LMD_EMAIL': 'ana@example.com', 'LMD_CIDADE': 'Brasília', 'LMD_ESTADO': 'DF', 'LMD_ALCANCE': 'true'}
        with mock.patch.dict(os.environ, values):
            profile = storage.load()['profile']
            self.assertTrue(config.only_home_country())
        self.assertEqual((profile['name'], profile['city'], profile['place']), ('Ana Exemplo', 'Brasília', 'brazil'))
        with mock.patch.dict(os.environ, {**values, 'LMD_ALCANCE': 'false'}):
            self.assertFalse(config.only_home_country())

    def test_the_form_wins_over_the_file_and_empty_fields_are_ignored(self):
        Path(config.path()).write_text('[voce]\nnome = Outro Nome\nemail = outro@example.com\ncidade = Recife\n', encoding='utf-8')
        with mock.patch.dict(os.environ, {'LMD_NOME': 'Ana Exemplo', 'LMD_EMAIL': 'ana@example.com', 'LMD_CIDADE': '', 'LMD_ESTADO': '${user_config.estado}'}):
            profile = storage.load()['profile']
        self.assertEqual((profile['name'], profile['city'], profile['region']), ('Ana Exemplo', 'Recife', ''))

    def test_the_install_guide_goes_with_the_download(self):
        guide = (ROOT / 'INSTALAR-EXTENSAO.md').read_text(encoding='utf-8')
        self.assertIn('Selecione um aplicativo', guide, 'the Windows "which app?" question is answered')
        workflow = ROOT / '.github' / 'workflows' / 'release.yml'
        if workflow.exists():  # o pacote de código-fonte não leva os workflows
            self.assertIn('INSTALAR-EXTENSAO.md', workflow.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as place:
            self.assertIn('INSTALAR-EXTENSAO.md', zipfile.ZipFile(builder().build(Path(place) / 'x.mcpb')).namelist())
