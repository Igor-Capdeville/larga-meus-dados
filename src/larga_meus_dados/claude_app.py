"""Ligar a ferramenta ao app Claude para desktop, sem editar JSON à mão.

O app lê os servidores MCP de um arquivo claude_desktop_config.json. O lugar dele muda com o sistema e com o jeito de
instalar: no Windows, o app da Microsoft Store guarda o arquivo dentro da pasta do pacote, e não em %APPDATA%. Aqui a
ferramenta acha os lugares certos, guarda uma cópia do arquivo antes de mudar e registra o servidor com o Python que
está rodando agora, que é o Python de verdade (e não o atalho da Store que o comando "python" às vezes abre)."""

import json
import os
import sys
from pathlib import Path

from . import errors


SERVER = 'larga-meus-dados'
FILE = 'claude_desktop_config.json'
BACKUP_SUFFIX = '.antes-do-larga-meus-dados'


def folders(platform=None, environ=None, home=None):
    """As pastas onde o app Claude pode ler a configuração, da mais comum para a menos comum."""
    platform = platform or sys.platform
    environ = os.environ if environ is None else environ
    home = Path(home) if home else Path.home()
    if platform == 'win32':
        found = []
        appdata = environ.get('APPDATA') or str(home / 'AppData' / 'Roaming')
        found.append(Path(appdata) / 'Claude')
        local = Path(environ.get('LOCALAPPDATA') or home / 'AppData' / 'Local')
        packages = local / 'Packages'
        if packages.is_dir():  # o app da Microsoft Store: cada instalação tem uma pasta Claude_<código>
            for package in sorted(packages.glob('Claude_*')):
                found.append(package / 'LocalCache' / 'Roaming' / 'Claude')
        return found
    if platform == 'darwin':
        return [home / 'Library' / 'Application Support' / 'Claude']
    return [Path(environ.get('XDG_CONFIG_HOME') or home / '.config') / 'Claude']


def targets(platform=None, environ=None, home=None):
    """Os arquivos a mudar: todos os lugares onde o app já existe. Sem nenhum, o lugar padrão (o app é instalado
    depois e encontra o arquivo pronto)."""
    places = folders(platform, environ, home)
    present = [place for place in places if place.is_dir()]
    # Na Store, a pasta do pacote existe mesmo antes de o app criar LocalCache\Roaming\Claude: vale como instalada.
    store = [place for place in places[1:] if place.parent.parent.parent.is_dir()] if (platform or sys.platform) == 'win32' else []
    chosen = present + [place for place in store if place not in present]
    return [place / FILE for place in (chosen or places[:1])]


def launcher():
    """Como o app deve iniciar o servidor: o Python que está rodando agora, mais o iniciador do repositório quando ele
    existe, ou o pacote instalado."""
    script = Path(__file__).resolve().parents[2] / 'larga_meus_dados.py'
    args = [str(script), 'mcp'] if script.is_file() else ['-m', 'larga_meus_dados', 'mcp']
    entry = {'command': sys.executable, 'args': args}
    if os.environ.get('LMD_HOME'):
        entry['env'] = {'LMD_HOME': os.environ['LMD_HOME']}
    return entry


def store_alias(executable=None):
    """True quando o Python é o atalho da Microsoft Store, que não serve para o app iniciar o servidor."""
    executable = str(executable or sys.executable).replace('/', '\\').lower()
    return '\\windowsapps\\' in executable and executable.endswith(('python.exe', 'python3.exe'))


def read(file):
    if not file.exists():
        return {}
    raw = file.read_text(encoding='utf-8-sig').strip()  # o Bloco de Notas às vezes grava com BOM
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except ValueError as problem:
        raise errors.Oops('O arquivo ' + str(file) + ' não é um JSON válido (' + str(problem) + '). Nada foi mudado. '
                          'Corrija o arquivo, ou renomeie-o, e rode de novo.')
    if not isinstance(data, dict) or not isinstance(data.get('mcpServers', {}), dict):
        raise errors.Oops('O arquivo ' + str(file) + ' não tem o formato que o app Claude usa. Nada foi mudado.')
    return data


def write(file, data):
    file.parent.mkdir(parents=True, exist_ok=True)
    if file.exists():
        backup = file.with_name(file.name + BACKUP_SUFFIX)
        backup.write_bytes(file.read_bytes())
    file.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def connect(files=None, entry=None):
    """Registra o servidor em cada arquivo. Devolve [(arquivo, 'novo' | 'atualizado' | 'já estava')]."""
    entry = entry or launcher()
    done = []
    for file in files or targets():
        data = read(file)
        servers = data.setdefault('mcpServers', {})
        before = servers.get(SERVER)
        if before == entry:
            done.append((file, 'já estava'))
            continue
        servers[SERVER] = entry
        write(file, data)
        done.append((file, 'atualizado' if before else 'novo'))
    return done


def disconnect(files=None):
    done = []
    for file in files or targets():
        data = read(file)
        if SERVER not in data.get('mcpServers', {}):
            continue
        del data['mcpServers'][SERVER]
        write(file, data)
        done.append(file)
    return done


def registered(files=None):
    """O que cada arquivo diz hoje: [(arquivo, entrada ou None)]. Um arquivo ilegível aparece com o erro."""
    out = []
    for file in files or [place / FILE for place in folders()]:
        if not file.exists():
            continue
        try:
            out.append((file, read(file).get('mcpServers', {}).get(SERVER)))
        except errors.Oops as problem:
            out.append((file, problem))
    return out


RESTART = ('Agora feche o app Claude de verdade e abra de novo:\n'
           '  Windows: ícone do Claude perto do relógio, botão direito, Sair.\n'
           '  Mac: Cmd+Q com o app em primeiro plano.\n'
           'Depois abra uma conversa NOVA e pergunte: "Qual a situação dos meus pedidos no larga-meus-dados?"')
