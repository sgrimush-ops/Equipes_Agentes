# Aprendizado — ISMA como Motor Principal no Executor Híbrido (`executor_ia.py`)

- **Data:** 2026-11-27
- **Contexto:** O script de orquestração híbrida chamava-se `executor_ollama.py`, o que gerava confusão levando o agente a assumir que toda execução rodava localmente na CPU via Ollama. Na prática, o script já usa `--motor auto`, priorizando o servidor **ISMA GPU** (`https://isma.baklizi.com.br:8443`) e deixando o **Ollama local** apenas como fallback.

## Regras Aplicadas
1. **Nome Neutro (`executor_ia.py`):** O executor principal foi renomeado para `orquestracao/scripts/executor_ia.py` (mantendo `executor_ollama.py` apenas como wrapper de compatibilidade).
2. **Prioridade Absoluta ao ISMA:** O **ISMA** deve ser sempre o motor principal para geração pesada; o **Ollama local** em CPU atua exclusivamente como fallback caso o ISMA não responda.
3. **Logs em Tempo Real:** Invocar sempre com `python -u orquestracao/scripts/executor_ia.py ...` para evitar bufferização de saída e permitir identificar imediatamente se o ISMA respondeu ou se houve fallback.
