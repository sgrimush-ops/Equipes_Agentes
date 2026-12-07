# Redefinir_Capacidades — Preenchimento Inteligente de Capacidade de Gôndola

Módulo responsável por reconstruir e ampliar a cobertura de `CAPACIDADE_GONDOLA` a partir de `query.parquet` e da base atual de `min_e_max/capacidade.xlsx`, combinando **regras de porte de loja (P/M/G)** com **análise semântica via ISMA GPU** para herança de capacidade entre produtos equivalentes.

---

## 📁 Arquivos da Pasta

| Arquivo | Função |
|---|---|
| `gerar_capacidades.py` | **Etapa 1:** Lê `import_querys/query.parquet` + `min_e_max/capacidade.xlsx` (+ `info.xlsx` se existir), filtra apenas as 14 lojas de venda, elimina produtos em `<= 3` lojas, preenche lacunas por média de porte (`P/M/G`, com `PP -20%` e `GG +10%`) e gera `capacidade.xlsx` com coluna `EMPRESA`. |
| `preencher_capacidade_isma.py` | **Etapa 2:** Identifica produtos 100% vazios, pré-filtra candidatos pelo mesmo `DEPARTAMENTO` + `GRAMAGEM` + `RANK` + `PALAVRA1`, consulta o **ISMA GPU** em lotes para aprovar apenas equivalências reais ao consumidor e copia capacidades **loja a loja** (+ média `P/M/G` nas lacunas restantes). |
| `capacidade.xlsx` | Planilha final gerada (compatível diretamente com `Aplicativos/min_e_max/1-min_max.py`). |
| `isma_matches_capacidade.xlsx` | Log de auditoria com duas abas: `Matches` (produto vazio, referência escolhida e motivo do ISMA) e `Copias por loja`. |
| `.cache_isma_lotes.json` | Cache local dos lotes já respondidos pelo ISMA (evita reconsultar lotes em caso de interrupção; apague para forçar nova análise completa do zero). |

---

## 🤖 Orientações Obrigatórias para a IA

1. **Ordem de Execução (Python 3.14):**
   ```powershell
   py -3.14 -u Aplicativos/min_e_max/Redefinir_Capacidades/gerar_capacidades.py
   py -3.14 -u Aplicativos/min_e_max/Redefinir_Capacidades/preencher_capacidade_isma.py
   ```
   *(Sempre use `py -3.14 -u` caso a `.venv` raiz esteja indisponível, para garantir logs em tempo real.)*

2. **Direcionamento Obrigatório para o ISMA (`orquestracao/scripts/executor_ia.py`):**
   - A análise de similaridade entre produtos **NUNCA** deve ser feita por fórmula matemática engessada ou pela IA Online na nuvem.
   - O script `preencher_capacidade_isma.py` utiliza `executor_ia.chamar_isma(..., categoria="dados")` apontando para o servidor **ISMA GPU** (`gpt-6.2-sol`), avaliando lotes de 25 produtos.
   - **Critério Semântico Obrigatório:** Só aprovar equivalência quando ambos os produtos forem do **mesmo tipo e mesma embalagem para o consumidor** (mudando apenas marca, sabor ou variação), **jamais** misturando categorias ou formatos distintos (ex.: *batata palha* da Mercearia vs *batata kg* do Hortifruti; *bala dura* vs *marshmallow*).

3. **Regras de Porte das 14 Lojas de Venda (CDs `15` e `16` excluídos):**
   - **Porte P:** `1, 4, 5, 7` — onde a **Loja `1` (`PP`)** recebe **redução de 20%** (`média(P) * 0.80`) ao ser preenchida pela média.
   - **Porte M:** `8, 13, 14`
   - **Porte G:** `2, 3, 6, 11, 12, 17, 18` — onde a **Loja `3` (`GG`)** recebe **acréscimo de 10%** (`média(G) * 1.10`) ao ser preenchida pela média.
   - Produtos presentes em **3 lojas ou menos (`<= 3`)** são eliminados.
   - Valores estimados são arredondados para inteiro (`Int64`).

4. **Compatibilidade com `Aplicativos/min_e_max/1-min_max.py`:**
   - O script `1-min_max.py` exige obrigatoriamente as colunas **`CODIGO_PRODUTO`**, **`EMPRESA`** e **`CAPACIDADE_GONDOLA`** na primeira aba de `capacidade.xlsx`.
   - Sempre garanta que a coluna de loja se chame **`EMPRESA`** (e não `CODIGO_EMPRESA`) antes de copiar `capacidade.xlsx` para `Aplicativos/min_e_max/capacidade.xlsx`.
