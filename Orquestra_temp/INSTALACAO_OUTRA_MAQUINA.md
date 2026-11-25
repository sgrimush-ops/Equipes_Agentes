# Guia de Instalação Automática — Orquestração Híbrida (ISMA 4 GPUs + Ollama Local)

> **Para a IA que está lendo este arquivo na nova máquina:**
> Execute todos os passos abaixo na ordem em que aparecem usando as ferramentas de arquivos e terminal do workspace atual. Não pule etapas e valide o funcionamento ao final.

---

## 1. Pré-requisitos do Ambiente
Verifique no terminal se há **Python 3.10+** instalado:
```powershell
python --version
```
*(O `executor_ollama.py` utiliza apenas bibliotecas padrão do Python — `urllib`, `json`, `ssl`, `http.cookiejar`, `pathlib` — não exige `pip install`.)*

---

## 2. Copiar a Estrutura de Arquivos para a Raiz do Workspace
A pasta `Orquestra_temp/` contém exatamente os arquivos que precisam ser movidos para a raiz do workspace de destino:

1. Copie `Orquestra_temp/orquestracao/` para `<RAIZ_DO_WORKSPACE>/orquestracao/` (preservando `.env`, `.env.example`, `.gitignore`, `LICOES_OLLAMA.md`, `memoria_aprendizado_ollama.json`, `README.md`, `scripts/`, `tarefas/` e `templates/`).
2. Copie `Orquestra_temp/.agents/skills/orquestracao_hermes/SKILL.md` para `<RAIZ_DO_WORKSPACE>/.agents/skills/orquestracao_hermes/SKILL.md`.

Comando PowerShell equivalente (execute na raiz do workspace):
```powershell
Copy-Item -Path "Orquestra_temp\orquestracao" -Destination "orquestracao" -Recurse -Force
New-Item -ItemType Directory -Force -Path ".agents\skills\orquestracao_hermes" | Out-Null
Copy-Item -Path "Orquestra_temp\.agents\skills\orquestracao_hermes\SKILL.md" -Destination ".agents\skills\orquestracao_hermes\SKILL.md" -Force
```

---

## 3. Garantir Proteção no `.gitignore` da Raiz
Verifique o `.gitignore` da raiz do workspace (crie se não existir) e garanta que estas linhas estejam presentes para nunca expor credenciais ou cookies de sessão:
```gitignore
.env
.isma_session.json
**/__pycache__/
```

---

## 4. Configurar a Regra #0 no `.agents/AGENTS.md`
Verifique se existe o arquivo `<RAIZ_DO_WORKSPACE>/.agents/AGENTS.md`:
- Se **não existir**, crie-o com o conteúdo do bloco abaixo.
- Se **já existir**, verifique se já contém `# REGRA #0 — Orquestração Híbrida Obrigatória`; caso não contenha, adicione este bloco no **topo** do arquivo:

```markdown
# REGRA #0 — Orquestração Híbrida Obrigatória (IA Online + ISMA 4 GPUs / Ollama Local)

Para economizar tokens online e utilizar o servidor interno ISMA (4 GPUs) com fallback no Ollama local (`http://127.0.0.1:11434`), **sem que o usuário precise lembrar ou repetir esta instrução**, todo agente neste workspace deve seguir obrigatoriamente este fluxo:

1. **Delegação Obrigatória de Tarefas de Digitação / Geração para o Executor Híbrido:**
   Sempre que a tarefa envolver **gerar/digitar código ou texto do zero ou em bloco extenso** (novas queries SQL, scripts Python, documentações `Var - F7`, templates, resumos ou tratamento de texto/dados), a IA Online **NÃO** deve digitar o rascunho inteiro diretamente na nuvem.
   - **IA Online (Arquiteta e Revisora):** Analisa o pedido, consulta o dicionário/regras e monta um **briefing técnico enxuto** (tabelas, joins, filtros, estrutura).
   - **Executor Híbrido (`executor_ollama.py` — ISMA 4 GPUs principal + fallback Ollama local):** Executa a geração pesada a custo zero de tokens online:
     ```powershell
     python orquestracao/scripts/executor_ollama.py executar --categoria <sql|var_f7|python|codigo_rapido|dados|geral> --prompt "Briefing técnico..." --saida "caminho/arquivo"
     ```
   - **Exceção de Bom Senso:** Edições cirúrgicas pequenas (`edit_file` pontual em arquivo já existente), leituras, diagnósticos ou respostas curtas de chat ficam na IA Online.

2. **Revisão Obrigatória e Ciclo de Ensino Anti-Reincidência:**
   - A IA Online **sempre lê e revisa** o arquivo gerado (`read_file`) antes de entregar ao usuário.
   - Se o executor cometer qualquer erro de sintaxe, regra Consinco ou padrão do projeto, a IA Online **corrige o arquivo** e **ensina obrigatoriamente**:
     ```powershell
     python orquestracao/scripts/executor_ollama.py ensinar --categoria <cat> --erro "..." --regra "..." --errado "..." --correto "..."
     ```
```

---

## 5. Validar Conexão e Credenciais (`orquestracao/.env`)
Confirme se `orquestracao/.env` contém as credenciais corretas do servidor ISMA:
```env
ISMA_URL=https://isma.baklizi.com.br:8443
ISMA_USER=query.god
ISMA_PASSWORD=baklizi#2312
ISMA_MODEL=local
ISMA_VERIFY_SSL=false
```
*(Caso o `.env` não tenha sido copiado junto, crie-o a partir de `orquestracao/.env.example`.)*

---

## 6. (Opcional) Configurar Ollama Local como Fallback Offline
Se a nova máquina também precisar de fallback offline quando estiver sem acesso à rede interna/ISMA:
1. Instale o Ollama (`https://ollama.com`).
2. Baixe os modelos configurados em `executor_ollama.py`:
   ```powershell
   ollama pull qwen2.5-coder:1.5b
   ollama pull hermes3:latest
   ```

---

## 7. Testes Obrigatórios de Validação
Execute os dois comandos abaixo na raiz do workspace para confirmar que tudo está operacional:

1. **Verificar memória de lições carregada:**
   ```powershell
   python orquestracao/scripts/executor_ollama.py licoes
   ```
2. **Testar execução no ISMA (4 GPUs):**
   ```powershell
   python orquestracao/scripts/executor_ollama.py executar --motor isma --categoria sql --prompt "Liste as 5 primeiras empresas (NROEMPRESA, NOMERAZAO) de CONSINCO.GE_EMPRESA usando CTE /*+ MATERIALIZE */ envelopada em SELECT * FROM (...)." --extrair-codigo
   ```

---

## 8. Limpeza Final
Após confirmar que os testes do passo 7 passaram com sucesso, remova a pasta temporária de transferência:
```powershell
Remove-Item -Path "Orquestra_temp" -Recurse -Force
```
