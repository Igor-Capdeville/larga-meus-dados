"""Monta a extensão do app Claude para desktop: dist/larga-meus-dados-<versão>.mcpb.

Um .mcpb é um zip com um manifest.json na raiz. A pessoa abre o arquivo no app Claude, preenche nome e e-mail num
formulário, e o app inicia o servidor MCP com o Python dela. Nada aqui baixa coisa alguma.

    python tools/build_mcpb.py            monta o arquivo
    python tools/build_mcpb.py --manifest só escreve o manifest.json em dist/, para conferir
"""

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))

from larga_meus_dados import VERSION, mcp_server  # noqa: E402


ENTRY = '${__dirname}/larga_meus_dados.py'
ENV = {'LMD_NOME': '${user_config.nome}', 'LMD_EMAIL': '${user_config.email}', 'LMD_CIDADE': '${user_config.cidade}',
       'LMD_ESTADO': '${user_config.estado}', 'LMD_ALCANCE': '${user_config.so_brasil}'}


def manifest():
    return {
        'manifest_version': '0.3',
        'name': 'larga-meus-dados',
        'display_name': 'Larga meus dados',
        'version': VERSION,
        'description': 'Faz os data brokers apagarem seus dados, com pedidos baseados na LGPD. O Claude escreve as cartas, lê as respostas e cobra os prazos.',
        'long_description': 'Edição brasileira do f*ck_data_brokers. Escreve pedidos de exclusão e oposição (LGPD, art. 18) para birôs de crédito '
                            'e vendedores de dados, acompanha as respostas e os prazos e prepara cobranças e reclamações para a ANPD e o consumidor.gov.br. '
                            'Tudo fica no seu computador, na pasta .larga_meus_dados. Nada é enviado sem você pedir.',
        'author': {'name': 'Igor Capdeville', 'url': 'https://github.com/Igor-Capdeville'},
        'repository': {'type': 'git', 'url': 'https://github.com/Igor-Capdeville/larga-meus-dados'},
        'homepage': 'https://github.com/Igor-Capdeville/larga-meus-dados',
        'documentation': 'https://github.com/Igor-Capdeville/larga-meus-dados/blob/main/INSTALAR-EXTENSAO.md',
        'support': 'https://github.com/Igor-Capdeville/larga-meus-dados/issues',
        'license': 'MIT',
        'keywords': ['lgpd', 'privacidade', 'data brokers', 'brasil'],
        'server': {
            'type': 'python',
            'entry_point': 'larga_meus_dados.py',
            'mcp_config': {
                'command': 'python3', 'args': [ENTRY, 'mcp'], 'env': ENV,
                # No Windows, "python" pode abrir o atalho da Microsoft Store; o lançador "py" acha o Python de verdade.
                'platform_overrides': {'win32': {'command': 'py', 'args': ['-3', ENTRY, 'mcp'], 'env': ENV}},
            },
        },
        'tools': [{'name': name, 'description': text} for name, text, _fields, _required in mcp_server.TOOLS],
        'user_config': {
            'nome': {'type': 'string', 'title': 'Seu nome completo', 'description': 'Como você o usa. Vai nas cartas.', 'required': True},
            'email': {'type': 'string', 'title': 'Seu e-mail', 'description': 'As empresas respondem para este endereço.', 'required': True},
            'cidade': {'type': 'string', 'title': 'Cidade (opcional)', 'description': 'Ajuda a empresa a achar você. Endereço completo nunca vai.', 'required': False, 'default': ''},
            'estado': {'type': 'string', 'title': 'Estado (opcional)', 'description': 'A sigla, como DF ou SP.', 'required': False, 'default': ''},
            'so_brasil': {'type': 'boolean', 'title': 'Só empresas brasileiras', 'description': 'Desligue para incluir também os data brokers dos EUA e de outros países.', 'required': False, 'default': True},
        },
        'compatibility': {'platforms': ['darwin', 'win32', 'linux'], 'runtimes': {'python': '>=3.8'}},
    }


def files():
    yield ROOT / 'larga_meus_dados.py'
    for name in ('LICENSE', 'README.md', 'COMECE-AQUI.md', 'INSTALAR-EXTENSAO.md', 'policy.md'):
        if (ROOT / name).exists():
            yield ROOT / name
    for path in sorted((ROOT / 'src' / 'larga_meus_dados').rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc':
            yield path


def build(out=None):
    out = Path(out or ROOT / 'dist' / ('larga-meus-dados-' + VERSION + '.mcpb'))
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr('manifest.json', json.dumps(manifest(), indent=2, ensure_ascii=False) + '\n')
        for path in files():
            bundle.write(path, path.relative_to(ROOT).as_posix())
    return out


if __name__ == '__main__':
    if '--manifest' in sys.argv:
        target = ROOT / 'dist' / 'manifest.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(manifest(), indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print(target)
    else:
        print(build())
