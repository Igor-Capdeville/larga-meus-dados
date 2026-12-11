#!/usr/bin/env python3
"""Roda o larga-meus-dados direto de um download deste repositório:

    python larga_meus_dados.py          o menu
    python larga_meus_dados.py --help   todos os comandos

Instalado com pip, a mesma coisa é o comando `larga-meus-dados`. The code lives in src/larga_meus_dados;
this file only points Python at it, so commands, MCP settings and schedules that name this file keep working."""
import importlib
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / 'src'

if (SOURCE / 'larga_meus_dados' / 'cli.py').is_file():
    sys.path.insert(0, str(SOURCE))
else:
    # Downloaded on its own, without the src folder: use a copy installed with pip, if there is one. This file's
    # folder is first on the path, and there `larga_meus_dados` would mean this very file, so it is taken off.
    sys.path[:] = [folder for folder in sys.path if Path(folder or '.').resolve() != SOURCE.parent]

if __name__ != '__main__':
    # Imported rather than run (`import larga_meus_dados` in this folder): hand over the package itself.
    sys.modules.pop(__name__, None)
    sys.modules[__name__] = importlib.import_module('larga_meus_dados')
else:
    try:
        from larga_meus_dados import main
    except ImportError:
        sys.exit('A pasta src com a ferramenta não está ao lado deste arquivo, e nenhuma cópia instalada foi encontrada.\n'
                 'Baixe o repositório inteiro (botão verde Code, depois Download ZIP).')
    sys.exit(main() or 0)
