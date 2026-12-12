"""diagnostico: confere cada peça e diz exatamente o que falta, numa linha por peça.

Só lê. Não muda nada, não envia nada e não mostra senha nenhuma."""

import os
import sys
from pathlib import Path

from . import VERSION, claude_app, config, errors, storage


OK, WARN, FAIL = 'ok', 'atenção', 'falta'


def checks():
    """[(situação, peça, o que está acontecendo e o que fazer)]."""
    out = []
    version = '.'.join(str(n) for n in sys.version_info[:3])
    if sys.version_info < (3, 8):
        out.append((FAIL, 'Python', version + ': a ferramenta precisa do 3.8 ou mais novo. Instale um Python atual (no Windows: winget install Python.Python.3.12).'))
    elif claude_app.store_alias():
        out.append((FAIL, 'Python', 'este é o atalho da Microsoft Store. Use o lançador "py" no lugar de "python", ou instale o Python de python.org.'))
    else:
        out.append((OK, 'Python', version + ' em ' + sys.executable))
    out.append((OK, 'Ferramenta', 'larga-meus-dados ' + VERSION))

    home = config.home()
    if not home.exists():
        out.append((WARN, 'Pasta de dados', str(home) + ' ainda não existe. Ela é criada na primeira rodada.'))
    elif not os.access(str(home), os.W_OK):
        out.append((FAIL, 'Pasta de dados', 'não dá para gravar em ' + str(home) + '. Confira as permissões da pasta.'))
    else:
        out.append((OK, 'Pasta de dados', str(home)))

    state = None
    try:
        state = storage.load()
        problem = None
    except errors.Oops as oops:
        problem = str(oops)
    if not config.path().exists():
        out.append((WARN, 'config.ini', 'não existe. Ele é opcional; para criar respondendo a perguntas, rode: configurar-automacao'))
    elif problem and 'configuração' in problem:
        out.append((FAIL, 'config.ini', problem))
    else:
        out.append((OK, 'config.ini', str(config.path())))
    if problem and 'configuração' not in problem:
        out.append((FAIL, 'Registro dos pedidos', problem))

    profile = (state or {}).get('profile') or {}
    if state is not None:
        if profile.get('name') and profile.get('email'):
            out.append((OK, 'Seus dados', profile['name'] + ', ' + profile['email']))
        else:
            out.append((FAIL, 'Seus dados', 'nome e e-mail ainda não foram informados. Rode "configurar-automacao", ou "configurar", ou peça ao Claude.'))
        brokers, requests = len(state.get('brokers') or {}), len(state.get('requests') or {})
        if brokers:
            out.append((OK, 'Empresas e pedidos', str(brokers) + ' empresas conhecidas, ' + str(requests) + ' pedidos'))
        else:
            out.append((WARN, 'Empresas e pedidos', 'a lista de empresas ainda não foi carregada. Ela vem na primeira rodada: "auto", ou peça ao Claude as primeiras cartas.'))

    out.append(app_check())
    if os.environ.get('LMD_SMTP_PASS'):
        out.append((OK, 'Senha de app', 'LMD_SMTP_PASS está definida (o valor não é mostrado)'))
    else:
        out.append((OK, 'Senha de app', 'não definida. É opcional: sem ela, você mesmo envia as cartas, ou o Claude cria rascunhos no seu Gmail.'))
    return out


def app_check():
    found = claude_app.registered()
    good = [(file, entry) for file, entry in found if isinstance(entry, dict)]
    broken = [(file, entry) for file, entry in found if isinstance(entry, errors.Oops)]
    if broken:
        return (FAIL, 'App Claude', str(broken[0][1]))
    if not good:
        return (WARN, 'App Claude', 'o larga-meus-dados não está registrado no app Claude para desktop. Para ligar, rode: conectar-claude')
    for file, entry in good:
        command = entry.get('command', '')
        script = next((arg for arg in entry.get('args', []) if str(arg).endswith('.py')), '')
        if command and (os.sep in command or '/' in command) and not Path(command).exists():
            return (FAIL, 'App Claude', 'o Python registrado em ' + str(file) + ' não existe mais (' + command + '). Rode de novo: conectar-claude')
        if claude_app.store_alias(command):
            return (FAIL, 'App Claude', 'o registro em ' + str(file) + ' usa o atalho da Microsoft Store. Rode de novo com "py": py larga_meus_dados.py conectar-claude')
        if script and not Path(script).exists():
            return (FAIL, 'App Claude', 'o script registrado em ' + str(file) + ' não existe mais (' + script + '). Rode de novo: conectar-claude')
    missing = [file for file in claude_app.targets() if file not in [f for f, _ in good]]
    if missing:
        return (WARN, 'App Claude', 'registrado em ' + ', '.join(str(f) for f, _ in good) + ', mas o app pode ler ' + str(missing[0]) + '. Rode: conectar-claude')
    return (OK, 'App Claude', 'registrado em ' + ', '.join(str(f) for f, _ in good) + '. Se as ferramentas não aparecem, feche o app de verdade, abra de novo e comece uma conversa nova.')


def report():
    lines, failed = [], False
    for status, part, detail in checks():
        failed = failed or status == FAIL
        lines.append('[' + {OK: ' ok ', WARN: ' !! ', FAIL: 'FALTA'}[status] + '] ' + part + ': ' + detail)
    lines.append('')
    lines.append('Tudo certo.' if not failed else 'Resolva as linhas marcadas com FALTA e rode "diagnostico" de novo.')
    return '\n'.join(lines), failed
