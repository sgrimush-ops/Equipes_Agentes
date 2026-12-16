# Regra Obrigatória: Python 3.15 em Todo o Workspace

Todos os scripts Python deste repositório devem ser executados e mantidos exclusivamente para **Python 3.15** (utilizando a `.venv` da raiz: `C:\Users\usr\Downloads\Equipes_Agentes\.venv\Scripts\python.exe`, ou o interpretador `Python315` do sistema).

## 1. Execução Obrigatória em Python 3.15 (`.venv`)
- **Proibido rodar com versões anteriores (3.10, 3.11, 3.12, 3.13, 3.14):** Nunca execute scripts usando `cpython-3.14` do `uv` ou outros interpretadores antigos.
- **Comando padrão de execução:**
  - Sempre utilize `.\.venv\Scripts\python.exe <script.py>` (ou `python` apontando para a `.venv` / `Python315`).
  - O arquivo `.python-version` na raiz fixa `3.15` e o `.vscode/settings.json` aponta o ambiente padrão para `.venv` (`Python 3.15`).

## 2. Compatibilidade Estrita com Python 3.15
- **Correção imediata de legado:** Qualquer script novo ou existente que apresente erro, aviso de depreciação ou incompatibilidade com Python 3.15 deve ser corrigido para rodar nativamente em Python 3.15.
- **Módulos removidos da stdlib:** Não utilize módulos removidos nas versões 3.13–3.15 (`cgi`, `cgitb`, `distutils`, `imp`, `pipes`, `aifc`, `audioop`, `chunk`, `crypt`, `imghdr`, `mailcap`, `msilib`, `nis`, `nntplib`, `ossaudiodev`, `sndhdr`, `spwd`, `sunau`, `telnetlib`, `uu`, `xdrlib`).
- **Codificação:** Salve arquivos `.py` em `UTF-8` sem BOM (`utf-8`), evitando `U+FEFF` na linha 1.
- **Dependências:** Instale pacotes sempre na `.venv` (Python 3.15) via `.\.venv\Scripts\python.exe -m pip install ...`.
