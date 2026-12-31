# 🧠 Memória de Aprendizado Contínuo — IA Local (Ollama)

- **Total de Tarefas Executadas pelo Ollama**: `282`
- **Total de Lições Ensinadas pela IA Online**: `53`
- **Última Atualização**: `31/12/2026 09:37:35`

> Este arquivo é sincronizado automaticamente pelo `executor_ia.py`. Toda lição registrada aqui é injetada no prompt de sistema do Ollama para evitar que erros corrigidos pela IA Online se repitam.

---

### 📌 Lição #1 — Categoria: `SQL` (2026-11-13 17:50:00)
- **Erro Identificado na Revisão**: Uso de comentários '--' no código SQL que quebram o parser de linha única do Totvs Consinco.
- **Regra Definitiva Aprendida**: **Proibição absoluta de '--' em qualquer ponto do arquivo .sql. O único comentário permitido é o hint /*+ MATERIALIZE */.**
- ❌ **Como NÃO fazer**: `-- Filtro de loja
WHERE NROEMPRESA = 1`
- ✅ **Como FAZER**: `WHERE NROEMPRESA = 1`

### 📌 Lição #2 — Categoria: `SQL` (2026-11-13 17:50:00)
- **Erro Identificado na Revisão**: Query começando diretamente com WITH causa o erro 'A instrução SQL informada, não é uma consulta' no Consinco.
- **Regra Definitiva Aprendida**: **Sempre envelopar queries que usam CTE (WITH) dentro de um SELECT * FROM ( WITH CTE AS (SELECT /*+ MATERIALIZE */ ...) SELECT ... ).**
- ❌ **Como NÃO fazer**: `WITH BASE AS (SELECT SEQPRODUTO FROM MAP_PRODUTO) SELECT * FROM BASE`
- ✅ **Como FAZER**: `SELECT * FROM (
    WITH BASE AS (
        SELECT /*+ MATERIALIZE */ SEQPRODUTO FROM CONSINCO.MAP_PRODUTO
    )
    SELECT * FROM BASE
)`

### 📌 Lição #3 — Categoria: `VAR_F7` (2026-11-13 17:50:00)
- **Erro Identificado na Revisão**: SQL da Lista (LS1/LS2) maior que 145 caracteres ou usando SYS.ODCIVARCHAR2LIST (que trunca em 3 letras no Delphi).
- **Regra Definitiva Aprendida**: **Manter SQL da lista abaixo de 145 caracteres em linha única e usar DECODE(LEVEL,...) FROM DUAL CONNECT BY LEVEL<=N para opções fixas.**
- ❌ **Como NÃO fazer**: `SELECT COLUMN_VALUE FROM TABLE(SYS.ODCIVARCHAR2LIST('TODOS', 'ATIVOS'))`
- ✅ **Como FAZER**: `SELECT DECODE(LEVEL,1,'TODOS',2,'ATIVOS') FROM DUAL CONNECT BY LEVEL<=2`

### 📌 Lição #4 — Categoria: `SQL` (2026-11-13 17:53:29)
- **Erro Identificado na Revisão**: Usou 'AS' para alias de subconsulta/tabela (FROM (...) AS CTE_VENDAS) e ponto-e-vírgula (;) no final, gerando ORA-00933 e ORA-00911 no Oracle/Consinco.
- **Regra Definitiva Aprendida**: **No Oracle nunca use 'AS' antes de alias de tabela ou subconsulta (apenas em colunas) e nunca coloque ';' no final da query da Consulta Criação.**
- ❌ **Como NÃO fazer**: `FROM (...) AS CTE_VENDAS;`
- ✅ **Como FAZER**: `FROM (...) CTE_VENDAS`

### 📌 Lição #5 — Categoria: `SQL` (2026-11-17 17:49:20)
- **Erro Identificado na Revisão**: Lentidao de minutos em MFLV_BASEDFITEM por segundo scan em CTE materializada e divergencia entre valor bruto de itens da NF de devolucao e valor liquido do boleto
- **Regra Definitiva Aprendida**: **Em devolucoes (MLFV_BASENFE + MFLV_BASEDFITEM, CGO 802/860), faca um unico scan em MFLV_BASEDFITEM com TIPNOTAFISCAL = S, CODGERALOPER e DTAEMISSAO explicitos no WHERE, incluindo o LISTAGG com MAP_PRODUTO no mesmo bloco e isolando GE_REDEPESSOA em CTE pre-agrupada. Concilie o valor bruto com descontos de contrato (VLRDESCCONTRATODEV/VLROPCONTRATODESC), valor liquido (N.VLRTOTAL), boleto (MRL_TITULOFIN.VLRORIGINAL) e status A/Q (FI_TITULO.ABERTOQUITADO).**
- ❌ **Como NÃO fazer**: `CTE PRODUTOS_NF separada lendo MFLV_BASEDFITEM sem WHERE e somando apenas I.VLRITEM sem descontos/boleto`
- ✅ **Como FAZER**: `Scan unico em DADOS_NF com I.TIPNOTAFISCAL = S + CTEs BOLETOS_NF (MRL_TITULOFIN) e FINANCEIRO_NF (FI_TITULO)`

### 📌 Lição #6 — Categoria: `SQL` (2026-11-17 18:14:54)
- **Erro Identificado na Revisão**: ORA-01489: result of string concatenation is too long no LISTAGG de produtos e falso desconto informativo em VLRDESCCONTRATODEV/VLRTOTICMSDESONERADO quando NF e boleto nao tem abatimento
- **Regra Definitiva Aprendida**: **1) Para blindar LISTAGG contra ORA-01489 (limite de 4000 bytes do VARCHAR2 no Oracle) em NFs com muitos itens, numere os itens com ROW_NUMBER() OVER (PARTITION BY NROEMPRESA, SEQNF, TIPNOTAFISCAL ORDER BY SEQPRODUTO) AS RN_ITEM em ITENS_BASE e limite o LISTAGG (CASE WHEN RN_ITEM <= 45 THEN SUBSTR(DESCCOMPLETA, 1, 55) END), mantendo SUM(VLRITEM) sobre 100% dos itens. 2) Apure VALOR_DESCONTO_ACORDO_NF apenas quando houver reducao real entre VALOR_TOTAL_COM_IMPOSTOS e VALOR_DO_BOLETO ou VALOR_LIQUIDO_NF (N.VLRTOTAL), ignorando valores meramente informativos em VLRDESCCONTRATODEV quando VALOR_TOTAL_COM_IMPOSTOS = VALOR_LIQUIDO_NF = VALOR_DO_BOLETO.**
- ❌ **Como NÃO fazer**: `LISTAGG(P.DESCCOMPLETA, ' / ') sem limite de itens e soma cega de VLRDESCCONTRATODEV`
- ✅ **Como FAZER**: `LISTAGG(CASE WHEN B.RN_ITEM <= 45 THEN SUBSTR(B.DESCCOMPLETA, 1, 55) END, ' / ') e desconto apurado pela diferenca real (VALOR_TOTAL_COM_IMPOSTOS_NUM - VALOR_BOLETO_NUM / VALOR_LIQUIDO_NF_NUM)`

### 📌 Lição #7 — Categoria: `PYTHON` (2026-11-19 08:25:56)
- **Erro Identificado na Revisão**: Execucao de cmdlets PowerShell diretamente no subprocess.run sem invocar powershell.exe e importacao de win32com.client quando pedido apenas biblioteca padrao
- **Regra Definitiva Aprendida**: **Para rodar cmdlets PowerShell via Python usando apenas biblioteca padrao, invocar sempre ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', script] e parsear JSON via ConvertTo-Json -Compress.**
- ❌ **Como NÃO fazer**: `subprocess.run('Get-CimInstance Win32_PnPSignedDriver')`
- ✅ **Como FAZER**: `subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', 'Get-CimInstance Win32_PnPSignedDriver | ConvertTo-Json -Compress'])`

### 📌 Lição #8 — Categoria: `SQL` (2026-11-19 14:51:38)
- **Erro Identificado na Revisão**: Loop infinito repetindo SELECT ... FROM ( sem construir as CTEs da MRL_CUSTODIA
- **Regra Definitiva Aprendida**: **Sempre escrever o bloco WITH completo com todas as CTEs materializadas e finalizar com o SELECT agrupado, nunca repetir SELECT ... FROM ( em cascata**
- ❌ **Como NÃO fazer**: `SELECT ... FROM ( SELECT ... FROM ( ...`
- ✅ **Como FAZER**: `SELECT * FROM ( WITH CTE_PRODUTOS AS (...), CTE_MESES AS (...) SELECT ... FROM CTE_SERIE_COMPLETA GROUP BY ... )`

### 📌 Lição #9 — Categoria: `PYTHON` (2026-11-19 15:31:20)
- **Erro Identificado na Revisão**: Loop infinito repetindo imports selenium no inicio de consolidar.py
- **Regra Definitiva Aprendida**: **Gerar apenas imports necessarios (pandas, numpy, plotly, pathlib, calendar) e escrever todas as funcoes completas sem repetir imports**
- ❌ **Como NÃO fazer**: `from selenium.webdriver.common.by import By (repetido 50x)`
- ✅ **Como FAZER**: `import calendar, pandas as pd, plotly.graph_objects as go ... def compilar_visao(...):`

### 📌 Lição #10 — Categoria: `PYTHON` (2026-11-21 12:09:43)
- **Erro Identificado na Revisão**: Gerou cercas markdown `python no arquivo .py e entrou em loop infinito de elif content_type repetido sem fechar a funcao
- **Regra Definitiva Aprendida**: **Nunca incluir cercas markdown `python em arquivos .py; usar tuplas/conjuntos para verificar extensoes ou MIME types em vez de repetir elif**
- ❌ **Como NÃO fazer**: ``python ... elif content_type == '...': ... elif content_type == '...':`
- ✅ **Como FAZER**: `EXTENSOES = ('.xls', '.xlsx', '.ods'); if fname.lower().endswith(EXTENSOES): ...`

### 📌 Lição #11 — Categoria: `PYTHON` (2026-11-21 12:12:22)
- **Erro Identificado na Revisão**: Repetiu indefinidamente blocos elif 'E' in segmento / elif 'O' in segmento sem implementar o parser
- **Regra Definitiva Aprendida**: **Usar expressoes regulares (re.search / re.findall) para extrair datas e valores de strings em vez de dividir manualmente com if/elif**
- ❌ **Como NÃO fazer**: `if 'E' in segmento: ... elif 'O' in segmento:`
- ✅ **Como FAZER**: `re.findall(r'(\\d{1,2})[./](\\d{1,2})[./](\\d{2,4})', texto)`

### 📌 Lição #12 — Categoria: `PYTHON` (2026-11-21 12:14:32)
- **Erro Identificado na Revisão**: Usou DataFrame.append() que foi removido no pandas 2.x e referenciou scripts/CSS externos inexistentes no HTML
- **Regra Definitiva Aprendida**: **No pandas 2.x acumular dicionarios em lista e construir pd.DataFrame(lista) no final; em relatorios HTML estaticos embutir CSS e JS inline no proprio arquivo**
- ❌ **Como NÃO fazer**: `df = df.append({...}, ignore_index=True)`
- ✅ **Como FAZER**: `registros.append({...}); df = pd.DataFrame(registros)`

### 📌 Lição #13 — Categoria: `PYTHON` (2026-11-23 16:46:19)
- **Erro Identificado na Revisão**: Merge sem suffixes e sem indicator gerando KeyError e classificacao errada de STATUS
- **Regra Definitiva Aprendida**: **Em pd.merge(..., how='outer') para comparar atual x anterior, use sempre suffixes=('_ATUAL', '_ANT') e indicator=True, mapeando _merge para NOVO/SAIU/PERMANECE**
- ❌ **Como NÃO fazer**: `merged_df = pd.merge(df_txt, df_xlsx, on=['CODIGO', 'LOJA'], how='outer'); merged_df['ESTOQUE'].fillna(0)`
- ✅ **Como FAZER**: `merged = pd.merge(df_atual, df_ant, on=['CODIGO', 'LOJA'], how='outer', suffixes=('_ATUAL', '_ANT'), indicator=True)`

### 📌 Lição #14 — Categoria: `SQL` (2026-11-24 10:10:50)
- **Erro Identificado na Revisão**: Alterou FIV_TITULOS_EM_ABERTO para FI_TITULOS_EM_ABERTO, misturou FI_PARAMETRO na subquery de FI_TITCOMPRADOR e deixou ponto e virgula no final
- **Regra Definitiva Aprendida**: **Manter exatamente os nomes de views/tabelas do briefing (FIV_TITULOS_EM_ABERTO, FI_TITCOMPRADOR) e nunca colocar ponto e virgula (;) no final da query da Consulta Criacao Consinco**
- ❌ **Como NÃO fazer**: `FROM FI_TITULOS_EM_ABERTO A ... ORDER BY A.NOMERAZAO;`
- ✅ **Como FAZER**: `FROM FIV_TITULOS_EM_ABERTO A ... ORDER BY A.NOMERAZAO`

### 📌 Lição #15 — Categoria: `VAR_F7` (2026-11-24 10:13:04)
- **Erro Identificado na Revisão**: Inventou pseudo-SQL na secao Query Vinculada em vez de listar o caminho do arquivo .sql
- **Regra Definitiva Aprendida**: **Na secao Query Vinculada dos documentos Var-F7, informe apenas o caminho do arquivo SQL em lista Markdown, nunca invente blocos SQL ficticios**
- ❌ **Como NÃO fazer**: `SELECTITENS FROMAplicativos.gerenciamento_sql...`
- ✅ **Como FAZER**: `- Arquivo SQL: Aplicativos/gerenciamento_sql/querys/arquivo.sql`

### 📌 Lição #16 — Categoria: `CODIGO_RAPIDO` (2026-11-24 14:14:39)
- **Erro Identificado na Revisão**: Gerou cercas markdown no HTML e funcoes JS que nao atualizavam player.currentTime nem usavam clipboard
- **Regra Definitiva Aprendida**: **Ao gerar arquivo HTML completo, nunca envolver em blocos `html, sempre atualizar player.currentTime diretamente ao avancar/retroceder e usar navigator.clipboard.writeText para copiar link**
- ❌ **Como NÃO fazer**: `decreaseTime(-10) com currentTime -= seconds e copyLink criando tag <a> e clicando`
- ✅ **Como FAZER**: `seekBy(seconds) atualizando player.currentTime e copyLink com navigator.clipboard.writeText`

### 📌 Lição #17 — Categoria: `CODIGO_RAPIDO` (2026-11-24 14:20:23)
- **Erro Identificado na Revisão**: Envolveu Markdown em cercas `markdown e configurou add_header Content-Type video/mp4 na rota inteira /treinamento/ do Nginx/Apache/Express
- **Regra Definitiva Aprendida**: **Nunca envolver arquivos .md gerados em cercas `markdown, e nunca forcar Content-Type video/mp4 em uma rota que tambem serve index.html; configurar MIME por extensao (.mp4)**
- ❌ **Como NÃO fazer**: `location /treinamento/ { add_header Content-Type video/mp4; }`
- ✅ **Como FAZER**: `location /treinamento/ { alias /var/www/Treinamento/; index index.html; sendfile on; }`

### 📌 Lição #18 — Categoria: `SQL` (2026-11-25 16:14:15)
- **Erro Identificado na Revisão**: CTEs redundantes reprojetando colunas (CTE_VALORES_PRE/CTE_BASE, CTE_CLASSIFICADA_PRE/CTE_CLASSIFICADA, CTE_TOTAIS_VALORES/CTE_TOTAIS_PARCELAS) aumentam o tamanho do SQL acima de ~26 KB e causam truncamento/erro de parser no Consinco (ORA-00923 / Erro 0).
- **Regra Definitiva Aprendida**: **Unificar CTEs intermediarias redundantes em CTE_BASE, CTE_CLASSIFICADA e CTE_TOTAIS para reduzir tamanho e scans, mantendo espelhamento fiel entre consulta_acordos_verbas_data_mov_filtro.sql e consulta_acordos_verbas_data_mov_sem_var.sql.**
- ❌ **Como NÃO fazer**: `Criar CTE_VALORES_PRE + CTE_BASE, CTE_CLASSIFICADA_PRE + CTE_CLASSIFICADA e CTE_TOTAIS_VALORES + CTE_TOTAIS_PARCELAS separadas.`
- ✅ **Como FAZER**: `Unificar em CTE_BASE (SELECT DISTINCT direto do JOIN), CTE_CLASSIFICADA (com ROW_NUMBER direto) e CTE_TOTAIS (agrupando valores e parcelas juntos).`

### 📌 Lição #19 — Categoria: `SQL` (2026-11-25 16:47:49)
- **Erro Identificado na Revisão**: ORA-00904: EMP.NOMERAZAO invalid identifier ao consultar nome da empresa diretamente em CONSINCO.GE_EMPRESA
- **Regra Definitiva Aprendida**: **CONSINCO.GE_EMPRESA nao possui coluna NOMERAZAO; para obter o nome/razao social da loja, cruzar GE_EMPRESA.SEQPESSOA = GE_PESSOA.SEQPESSOA e projetar GE_PESSOA.NOMERAZAO**
- ❌ **Como NÃO fazer**: `LEFT JOIN CONSINCO.GE_EMPRESA EMP ON E.NROEMPRESA = EMP.NROEMPRESA -> SELECT EMP.NOMERAZAO`
- ✅ **Como FAZER**: `LEFT JOIN CONSINCO.GE_EMPRESA EMP ON E.NROEMPRESA = EMP.NROEMPRESA LEFT JOIN CONSINCO.GE_PESSOA GP ON EMP.SEQPESSOA = GP.SEQPESSOA -> SELECT GP.NOMERAZAO`

### 📌 Lição #20 — Categoria: `SQL` (2026-11-26 09:40:35)
- **Erro Identificado na Revisão**: Somou CF.VLRITEM + CF.VLRDESCONTO como bruto e exibiu CF.VLRITEM como liquido na MFL_CUPOMFISCAL
- **Regra Definitiva Aprendida**: **Na tabela CONSINCO.MFL_CUPOMFISCAL, CF.VLRITEM ja e o valor BRUTO do item antes do desconto. O liquido pago e CF.VLRITEM - VLR_DESCONTO (subtraindo internamente dentro do CASE).**
- ❌ **Como NÃO fazer**: `ROUND(NVL(CF.VLRITEM, 0) + NVL(CF.VLRDESCONTO, 0), 2) AS VLR_BRUTO_NUM, ROUND(NVL(CF.VLRITEM, 0), 2) AS VLR_LIQ_NUM`
- ✅ **Como FAZER**: `ROUND(NVL(CF.VLRITEM, 0), 2) AS VLR_BRUTO_NUM, ROUND(CASE WHEN L.METODO = 'mtDescontoCupom' THEN NVL(CF.VLRITEM, 0) - NVL(CF.VLRDESCONTO, NVL(L.VLR_DESC_LOG_FISCAL, 0)) ELSE NVL(CF.VLRITEM, 0) - NVL(L.VLR_DESC_LOG_FISCAL, NVL(CF.VLRDESCONTO, 0)) END, 2) AS VLR_LIQ_NUM`

### 📌 Lição #21 — Categoria: `SQL` (2026-11-26 09:46:00)
- **Erro Identificado na Revisão**: Truncamento no final da query e uso desnecessario de CASE WHEN SYSDATE IS NOT NULL THEN (TRUNC(SYSDATE - 1))
- **Regra Definitiva Aprendida**: **Sempre concluir todas as clausulas FROM, JOIN, ORDER BY e o parentese final do SELECT * FROM (...), e usar TRUNC(SYSDATE - 1) diretamente sem envolver em CASE WHEN SYSDATE IS NOT NULL**
- ❌ **Como NÃO fazer**: `WHERE C.DTAENTRADASAIDA = CASE WHEN SYSDATE IS NOT NULL THEN (TRUNC(SYSDATE - 1)) END`
- ✅ **Como FAZER**: `WHERE C.DTAENTRADASAIDA = TRUNC(SYSDATE - 1)`

### 📌 Lição #22 — Categoria: `PYTHON` (2026-11-26 15:57:13)
- **Erro Identificado na Revisão**: Uso de argumentos de read_csv (sep, encoding) em pd.read_parquet e busca nao recursiva de abase.parquet
- **Regra Definitiva Aprendida**: **pd.read_parquet aceita apenas o caminho do arquivo sem sep ou encoding. Sempre localizar abase.parquet recursivamente em Aplicativos com glob(..., recursive=True) e max(..., key=os.path.getmtime), identificando colunas dinamicamente.**
- ❌ **Como NÃO fazer**: `df = pd.read_parquet(query_path, sep=';', encoding='utf-8-sig')`
- ✅ **Como FAZER**: `df = pd.read_parquet(path_parquet)`

### 📌 Lição #23 — Categoria: `PYTHON` (2026-11-27 14:57:36)
- **Erro Identificado na Revisão**: Duplicar logica de popup Consinco, usar valores default 100/50 ao falhar OCR de 1 digito ou salvar F4 sem conferir Selecao Inversa
- **Regra Definitiva Aprendida**: **Usar PopupConsincoHelper compartilhado; para grid usar crop 3x com separador e fallback Clipboard (Ctrl+C + Tab + Esc); abortar se Lastro/Altura falharem sem gravar 100/50; conferir Selecao Inversa via OCR antes do F4**
- ❌ **Como NÃO fazer**: `lastro = raw_lastro if raw_lastro.isdigit() else '100'`
- ✅ **Como FAZER**: `if not dados_pulmao.get('lastro') or not dados_pulmao.get('altura'): return False`

### 📌 Lição #24 — Categoria: `SQL` (2026-12-01 18:00:53)
- **Erro Identificado na Revisão**: CTE_OPERACOES_TITULO somava todas as baixas parciais de um mesmo SEQTITULO sem filtrar :DT1/:DT2 e agrupava em 1 linha com a data da ultima baixa, fazendo um lancamento de R$ 4.792,43 aparecer como R$ 20.000,00.
- **Regra Definitiva Aprendida**: **Em relatorios de movimentacao de acordos por periodo, quebrar operacoes ativas (PRIORIDADE_OP = 3 e VLROPERACAO > 0) dentro do periodo em 1 linha por SEQTITOPERACAO usando DTAOPERACAO em ULTIMO_RECEBIMENTO, mantendo CTE_ACORDO_RESUMO_GLOBAL sobre CTE_TITULOS_ACORDO e totais deduplicados por (NROACORDO, NROEMPRESA, SEQTITULO, SEQTITOPERACAO).**
- ❌ **Como NÃO fazer**: `SUM(R.VLROPERACAO) AS VLROPERACAO ... GROUP BY R.SEQTITULO`
- ✅ **Como FAZER**: `1 linha por SEQTITOPERACAO com PRIORIDADE_OP = 3 e VLROPERACAO > 0 no periodo (:DT1/:DT2) + UNION ALL fallback para titulos sem baixa ativa no periodo.`

### 📌 Lição #25 — Categoria: `SQL` (2026-12-01 18:00:55)
- **Erro Identificado na Revisão**: Acordo JBP pendente (Sem Titulo) com CODTIPOACORDO = 9 e MAC_TIPOACORDO.DESCRICAO = 'ACORDO JBP' caiu em VALOR_ACORDO em vez de VALOR_ACORDO_ACRJBP porque CTE_ACORDO_ACRJBP filtrava apenas LIKE '%ACRJBP%'.
- **Regra Definitiva Aprendida**: **Na CTE_ACORDO_ACRJBP, alem de ESPECIE_TITULO = 'ACRJBP', incluir AC.CODTIPOACORDO = 9 e UPPER(TRIM(MTA.DESCRICAO)) LIKE '%JBP%' / UPPER(TRIM(A.DESCACORDO)) LIKE '%JBP%'.**
- ❌ **Como NÃO fazer**: `UPPER(TRIM(MTA.DESCRICAO)) LIKE '%ACRJBP%' OR TO_CHAR(AC.CODTIPOACORDO) = 'ACRJBP'`
- ✅ **Como FAZER**: `UPPER(TRIM(MTA.DESCRICAO)) LIKE '%JBP%' OR AC.CODTIPOACORDO = 9 OR UPPER(TRIM(A.DESCACORDO)) LIKE '%JBP%'`

### 📌 Lição #26 — Categoria: `SQL` (2026-12-03 11:39:11)
- **Erro Identificado na Revisão**: Divergencia entre Movimento de Titulos de Direito (Consinco) e query de Acordos por alteracao de capa (AC.DTAALTERACAO) e ausencia de filtro por numero de acordo (NR2)
- **Regra Definitiva Aprendida**: **Ao auditar Movimento de Titulos de Direito vs MSUV_ACORDOPROMOC: (1) AC.DTAALTERACAO no LEFT JOIN de parcelas libera parcelas fora do periodo :DT1/:DT2; (2) titulos DEVREC sao devolucoes financeiras e nao existem em MSUV_ACORDOPROMOC; (3) filtro opcional por numero de acordo via bind numerico :NR2 deve usar (NVL(TO_NUMBER(:NR2), 0) = 0 OR A.NROACORDO = TO_NUMBER(:NR2)).**
- ❌ **Como NÃO fazer**: `LEFT JOIN CTE_TITULOS_GLOBAL ON ... AND (TG.TEVE_MOV_QUITACAO_PERIODO = 1 OR TRUNC(AC.DTAALTERACAO) BETWEEN :DT1 AND :DT2)`
- ✅ **Como FAZER**: `LEFT JOIN CTE_TITULOS_GLOBAL ON ... AND (TG.TEVE_MOV_QUITACAO_PERIODO = 1 OR TRUNC(A.DTAEMISSAO) BETWEEN :DT1 AND :DT2) e filtro opcional de acordo via (NVL(TO_NUMBER(:NR2), 0) = 0 OR A.NROACORDO = TO_NUMBER(:NR2))`

### 📌 Lição #27 — Categoria: `PYTHON` (2026-12-03 14:50:29)
- **Erro Identificado na Revisão**: Formatar Código Empresa com zfill(3) ou texto Loja 00/Loja 0 ao gerar digitar.xlsx em acao_preparar_pedido_loja.py
- **Regra Definitiva Aprendida**: **Em acao_preparar_pedido_loja.py, o arquivo digitar.xlsx deve conter apenas o numero inteiro da loja de 1 ate 18 na coluna Código Empresa, sem prefixo Loja, sem Loja 00/Loja 0 e sem zfill(3).**
- ❌ **Como NÃO fazer**: `df_final['CODIGO_EMPRESA'].apply(lambda x: str(int(float(x))).zfill(3))`
- ✅ **Como FAZER**: `df_final['CODIGO_EMPRESA'] = self._parse_numeric_series(df_final['CODIGO_EMPRESA'], default=0).round(0).astype(int)`

### 📌 Lição #28 — Categoria: `PYTHON` (2026-12-03 14:50:37)
- **Erro Identificado na Revisão**: Usar dropdown com write('S')+down ou verificacao redundante Ctrl+C no comprador, e usar numero+dropdown(down/up) na loja nos digitadores GAM (digitador_pedido_supply.py e digitador_pedido_unico.py)
- **Regra Definitiva Aprendida**: **Nos digitadores GAM (Supply e Unico), o campo comprador deve receber diretamente pyperclip.copy('SUPPLY') + Ctrl+A + Ctrl+V + Tab (sem dropdown e sem verificacao Ctrl+C). Na digitacao da loja do item, digitar diretamente f'{loja_id}-BAKLIZI' sem usar setas down/up.**
- ❌ **Como NÃO fazer**: `pyautogui.write('S'); pyautogui.press('down') / pyautogui.write(loja_id); pyautogui.press('down'); pyautogui.press('up')`
- ✅ **Como FAZER**: `pyperclip.copy('SUPPLY'); pyautogui.hotkey('ctrl', 'a'); pyautogui.hotkey('ctrl', 'v'); pyautogui.press('tab') / pyautogui.write(f'{loja_id}-BAKLIZI')`

### 📌 Lição #29 — Categoria: `PYTHON` (2026-12-07 09:33:11)
- **Erro Identificado na Revisão**: Ao gerar script Python completo, o modelo retornou um JSON estruturado ({title, sections:[{text:...}]}) em vez de codigo Python puro.
- **Regra Definitiva Aprendida**: **Quando a categoria for python e houver --saida .py, retornar exclusivamente codigo Python executavel sem envelope JSON.**
- ❌ **Como NÃO fazer**: `{title: Script, sections: [{text: import os}]}`
- ✅ **Como FAZER**: `import os`

### 📌 Lição #30 — Categoria: `PYTHON` (2026-12-09 08:31:19)
- **Erro Identificado na Revisão**: Gerou explicacao em markdown/prosa em vez de codigo Python executavel
- **Regra Definitiva Aprendida**: **Quando a categoria for python e for pedido apenas codigo Python valido, retornar exclusivamente codigo Python puro sem prosa ou markdown**
- ❌ **Como NÃO fazer**: `**Conversao do estoque...** A conversao esta especificada...`
- ✅ **Como FAZER**: `import pandas as pd\nfrom openpyxl import Workbook...`

### 📌 Lição #31 — Categoria: `SQL` (2026-12-09 12:44:39)
- **Erro Identificado na Revisão**: Novo tipo de acordo especial (CODTIPOACORDO = 10 ACORDO CARNAVAL) misturado nas colunas genericas VALOR_ACORDO e VALOR_PAG_REGISTRADO
- **Regra Definitiva Aprendida**: **Ao separar modalidades de acordo em colunas proprias (ex: JBP tipo 9 e Carnaval tipo 10), unifique a deteccao em CTE_ACORDO_ESPECIAL com scan unico por CODTIPOACORDO/MAC_TIPOACORDO, exiba as colunas ao lado de JBP e exclua ambas de VALOR_ACORDO, VALOR_PAG_REGISTRADO e seus totais para evitar duplicidade.**
- ❌ **Como NÃO fazer**: `Criar segunda CTE duplicada para Carnaval ou esquecer de excluir VLR_ACORDO_CARNAVAL/VLR_BAIXA_CARNAVAL de VALOR_ACORDO e VALOR_PAG_REGISTRADO`
- ✅ **Como FAZER**: `CTE_ACORDO_ESPECIAL com CASE WHEN AC.CODTIPOACORDO = 10 OR UPPER(TRIM(MTA.DESCRICAO)) LIKE '%CARNAVAL%' e exclusao mutua NVL(VLR_ACORDO_ACRJBP,0)=0 AND NVL(VLR_ACORDO_CARNAVAL,0)=0`

### 📌 Lição #32 — Categoria: `SQL` (2026-12-09 14:35:12)
- **Erro Identificado na Revisão**: Falta dos niveis 2 a 5 da hierarquia mercadologica (Grupo, Subgrupo, Categoria, Subcategoria) ou duplicidade ao buscar EAN na MAP_PRODCODIGO
- **Regra Definitiva Aprendida**: **Para trazer os 5 niveis mercadologicos lado a lado na MAP_CATEGORIA (NRODIVISAO=1, STATUSCATEGOR='A'), extrair NIVELHIERARQUIA 1=DEPARTAMENTO, 2=GRUPO, 3=SUBGRUPO, 4=CATEGORIA, 5=SUBCATEGORIA com MAX(CASE ... REPLACE(Y.CATEGORIA,'_',' ')). Para EAN principal sem duplicar linhas, criar CTE materializada ligada a PRODUTOS_BASE filtrando TIPCODIGO='E', GROUP BY SEQPRODUTO e MAX(CODACESSO) KEEP (DENSE_RANK FIRST ORDER BY QTDEMBALAGEM=1, INDEANTRIBNFE='S', INDUTILVENDA='S', CODACESSO). Para DATA_ULTIMA_ENTRADA sem custo extra, usar TRUNC(NVL(DTAULTMOVENTRADA, DTAULTCOMPRA)) direto de MRL_PRODUTOEMPRESA.**
- ❌ **Como NÃO fazer**: `LEFT JOIN MAP_PRODCODIGO direto no SELECT final sem agrupar por SEQPRODUTO`
- ✅ **Como FAZER**: `EAN_PRINCIPAL AS (SELECT /*+ MATERIALIZE */ C.SEQPRODUTO, MAX(C.CODACESSO) KEEP (DENSE_RANK FIRST ORDER BY CASE WHEN C.QTDEMBALAGEM=1 THEN 0 ELSE 1 END, CASE WHEN C.INDEANTRIBNFE='S' THEN 0 ELSE 1 END, CASE WHEN C.INDUTILVENDA='S' THEN 0 ELSE 1 END, C.CODACESSO) AS EAN_PRINCIPAL FROM MAP_PRODCODIGO C INNER JOIN PRODUTOS_BASE PB ON PB.SEQPRODUTO=C.SEQPRODUTO WHERE C.TIPCODIGO='E' GROUP BY C.SEQPRODUTO)`

### 📌 Lição #33 — Categoria: `DADOS` (2026-12-09 17:41:40)
- **Erro Identificado na Revisão**: Referenciar query.txt ou query.parquet em scripts ou documentacoes do ecossistema
- **Regra Definitiva Aprendida**: **A base principal do ecossistema e Aplicativos/import_querys/abase.txt convertida para Aplicativos/import_querys/abase.parquet pelo 1-data_base.py; nunca usar query.txt ou query.parquet**
- ❌ **Como NÃO fazer**: `os.path.join(base_dir, 'query.parquet')`
- ✅ **Como FAZER**: `os.path.join(base_dir, 'abase.parquet')`

### 📌 Lição #34 — Categoria: `SQL` (2026-12-12 09:38:09)
- **Erro Identificado na Revisão**: Buscar norma de paletizacao pronta em coluna inexistente ou em MRL_PRODEMPRESAWM (zerada no CD 15), ou fazer JOIN direto em MAD_PRODESPENDERECO sem agrupar por especie/embalagem (multiplicando linhas)
- **Regra Definitiva Aprendida**: **A Norma de Paletizacao da tela Especie de Endereco nao possui coluna fisica pronta: deve ser calculada por PALETELASTRO * PALETEALTURA na tabela MAD_PRODESPENDERECO ligada a MAD_ESPECIEENDERECO, filtrando NROEMPRESA = 15 (CD 15) e UPPER(ME.DESCRICAO) LIKE '%PULM%' dentro de CTE materializada agrupada por SEQPRODUTO.**
- ❌ **Como NÃO fazer**: `SELECT WM.PALETELASTRO * WM.PALETEALTURA FROM MRL_PRODEMPRESAWM WM`
- ✅ **Como FAZER**: `SELECT /*+ MATERIALIZE */ MP.SEQPRODUTO, MAX(NVL(MP.PALETELASTRO, 0) * NVL(MP.PALETEALTURA, 0)) AS PALETIZACAO FROM MAD_PRODESPENDERECO MP INNER JOIN MAD_ESPECIEENDERECO ME ON ME.CODESPECENDERECO = MP.CODESPECENDERECO AND ME.NROEMPRESA = MP.NROEMPRESA WHERE MP.NROEMPRESA = 15 AND UPPER(ME.DESCRICAO) LIKE '%PULM%' GROUP BY MP.SEQPRODUTO`

### 📌 Lição #35 — Categoria: `SQL` (2026-12-14 10:19:26)
- **Erro Identificado na Revisão**: Buscar historico de alteracao de comprador de fornecedor apenas em MAP_FAMDIVISAOLOG ou assumir que GE_AUDITORIA/GE_LOGXML estao sempre populadas
- **Regra Definitiva Aprendida**: **No Consinco, o comprador do fornecedor fica em MAF_FORNECDIVISAO.SEQCOMPRADOR (e o da familia em MAP_FAMDIVISAO). Para auditar alteracoes no cadastro do fornecedor, consultar GE_AUDITORIA (TABELA IN ('MAF_FORNECDIVISAO','MAF_FORNECEDOR')), GE_LOGXML e, se ambas estiverem vazias (auditoria nao habilitada no banco), consultar USUALTERACAO/DTAALTERACAO diretamente em MAF_FORNECDIVISAO e logs genericos em GE_LOG.**
- ❌ **Como NÃO fazer**: `SELECT * FROM MAP_FAMDIVISAOLOG WHERE ...`
- ✅ **Como FAZER**: `SELECT 'GE_AUDITORIA' AS FONTE, ... FROM GE_AUDITORIA UNION ALL SELECT 'GE_LOGXML' AS FONTE, ... FROM GE_LOGXML (e fallback em MAF_FORNECDIVISAO + GE_LOG)`

### 📌 Lição #36 — Categoria: `SQL` (2026-12-14 10:19:26)
- **Erro Identificado na Revisão**: Duvida sobre acordos somados no comprador MODELO (SEQCOMPRADOR=1) sem aparecer na busca padrao da tela
- **Regra Definitiva Aprendida**: **Na MSU_ACORDOPROMOC, filtrando apenas NVL(SITUACAOACORDO,'A') <> 'C', acordos com SITUACAOACORDO='P' e INDEMISSAO nulo (pendentes/nao emitidos) ou lancados com o comprador padrao SEQCOMPRADOR=1 (MODELO) entram normalmente na soma de VLRACORDO. Ao auditar divergencias por comprador, projetar SITUACAOACORDO, STATUSACORDO, INDEMISSAO, INDTIPACORDO, APPORIGEM, USUINCLUSAO e DTAINCLUSAO.**
- ❌ **Como NÃO fazer**: `Agrupar apenas por COMPRADOR sem auditar SITUACAOACORDO e INDEMISSAO`
- ✅ **Como FAZER**: `Auditar MSU_ACORDOPROMOC exibindo SITUACAOACORDO, STATUSACORDO, INDEMISSAO, APPORIGEM, USUINCLUSAO e DTAINCLUSAO`

### 📌 Lição #37 — Categoria: `SQL` (2026-12-14 10:32:24)
- **Erro Identificado na Revisão**: Usar mascara TO_CHAR(..., '990D00') em colunas percentuais de margem com recomposicao ou compra/venda
- **Regra Definitiva Aprendida**: **Em colunas percentuais que podem ultrapassar 999,99% (como PERC_COMPRA_VENDA ou MARGEM_RECOMP_SEM_INCINERACAO quando ha acordo maior que a venda), usar mascara '999G990D00' em vez de '990D00' para evitar exibicao de #######%.**
- ❌ **Como NÃO fazer**: `TO_CHAR(ROUND(PERC, 2), '990D00') || '%'`
- ✅ **Como FAZER**: `TO_CHAR(ROUND(PERC, 2), '999G990D00') || '%'`

### 📌 Lição #38 — Categoria: `PYTHON` (2026-12-14 11:28:28)
- **Erro Identificado na Revisão**: Executor gerou texto de especificacao em Markdown em vez de codigo Python executavel.
- **Regra Definitiva Aprendida**: **Na categoria python, sempre gerar codigo Python 100% executavel dentro de bloco python, nunca retornar apenas especificacao ou tabelas em texto.**

### 📌 Lição #39 — Categoria: `SQL` (2026-12-14 16:43:42)
- **Erro Identificado na Revisão**: Uso de CASE WHEN :DT2 IS NOT NULL em filtro de data e ausencia de XF.STATUS = 'A' no filtro de ALMOXARIFADO
- **Regra Definitiva Aprendida**: **Usar TRUNC(:DT2) + 1 direto no filtro de periodo e manter XF.STATUS = 'A' sem join por NRODIVISAO em MAP_CATEGORIA**
- ❌ **Como NÃO fazer**: `AND N.DTAEMISSAO < CASE WHEN :DT2 IS NOT NULL THEN (TRUNC(:DT2) + 1) END`
- ✅ **Como FAZER**: `AND N.DTAEMISSAO < TRUNC(:DT2) + 1`

### 📌 Lição #40 — Categoria: `PYTHON` (2026-12-16 16:44:58)
- **Erro Identificado na Revisão**: Ao receber pedido de criar script Python, o executor gerou especificacao em Markdown em vez de codigo Python executavel
- **Regra Definitiva Aprendida**: **Quando a categoria for python e --saida apontar para um arquivo .py, retornar exclusivamente codigo Python valido e executavel sem texto ou markdown explicativo**
- ❌ **Como NÃO fazer**: `**Comparativo de estoques e vendas - especificacao**`
- ✅ **Como FAZER**: `from pathlib import Path\nimport pandas as pd\n...`

### 📌 Lição #41 — Categoria: `SQL` (2026-12-17 10:24:47)
- **Erro Identificado na Revisão**: Query iniciou com WITH sem SELECT * FROM, inventou colunas inexistentes em MAX_PARAMETROHIST/MAX_EMPRESA e deixou ponto e virgula no final
- **Regra Definitiva Aprendida**: **No Consinco Consulta Criacao sempre envelopar CTEs com SELECT * FROM ( WITH ... ), usar apenas colunas reais do dicionario (MAX_PARAMETROHIST.VALOR, USUARIOMAQUINA; MAX_EMPRESA.NOMEREDUZIDO) e nunca terminar com ponto e virgula**
- ❌ **Como NÃO fazer**: `WITH CTE AS (...) SELECT ... FROM CTE_USUARIOS_ADMIN U LEFT JOIN MAX_EMPRESA E ... ORDER BY H.DTAHORALTERACAO;`
- ✅ **Como FAZER**: `SELECT * FROM ( WITH CTE AS (...) SELECT ... FROM CTE_ALTERACOES_PARAM H LEFT JOIN MAX_EMPRESA E ... ORDER BY H.DTAHORALTERACAO DESC )`

### 📌 Lição #42 — Categoria: `SQL` (2026-12-18 17:37:03)
- **Erro Identificado na Revisão**: Uso de vírgula sobrando após a última coluna do SELECT antes do FROM (aceito no DuckDB, mas fatal no Oracle/Consinco).
- **Regra Definitiva Aprendida**: **Nunca deixar vírgula após a última coluna antes da cláusula FROM; no Oracle gera ORA-00936: missing expression.**
- ❌ **Como NÃO fazer**: `SELECT p.seqproduto, p.desccompleta, FROM map_produto p`
- ✅ **Como FAZER**: `SELECT p.seqproduto, p.desccompleta FROM map_produto p`

### 📌 Lição #43 — Categoria: `SQL` (2026-12-18 17:37:04)
- **Erro Identificado na Revisão**: Falha ao formatar datas Consinco no padrão YYYY-MM-DD-HH.MI.SS com TO_CHAR/TO_DATE no simulador DuckDB.
- **Regra Definitiva Aprendida**: **No simulador Zona SQL (DuckDB + Parquet), usar _PARSE_ORACLE_DT e suportar máscaras DD-MM-YY, DD/MM/YYYY, HH24:MI:SS em TO_CHAR.**
- ❌ **Como NÃO fazer**: `TRY_CAST(v AS DATE) direto sobre 2026-02-02-09.33.54.000000`
- ✅ **Como FAZER**: `TO_CHAR(mc.DTAHORALTERACAO, 'DD-MM-YY') usando _PARSE_ORACLE_DT`

### 📌 Lição #44 — Categoria: `SQL` (2026-12-21 10:09:24)
- **Erro Identificado na Revisão**: Duplo scan na MRL_CUSTODIA e calculo artificial de total vendido em comparativo de promocoes
- **Regra Definitiva Aprendida**: **Em consultas de promocao (MRLV_BASEPRODPROMOC + MRL_CUSTODIA), usar CTE_PROMO e CTE_VENDAS com /*+ MATERIALIZE */ em scan unico; exibir QTD_ANTERIOR, QTD_ATUAL, VDA_FIN_ANTERIOR e VDA_FIN_ATUAL (VLRTOTALVDA) lado a lado sem somar periodos, e calcular CRESCIMENTO (%) com 1 casa decimal (FM999G990D0) tratando divisao por zero. Para filtro de oferta com coringa % em :LT1 usar UPPER(M.PROMOCAO) LIKE '%' || UPPER(TRIM(:LT1)) || '%', mantendo :LS1 para Comprador.**
- ❌ **Como NÃO fazer**: `LEFT JOINs repetidos na MRL_CUSTODIA e coluna VALOR_TOTAL_VENDIDO multiplicando PRECOPROMOCIONAL * QTD_ATUAL`
- ✅ **Como FAZER**: `CTE_VENDAS com scan unico em MRL_CUSTODIA usando SUM(CASE WHEN DTAENTRADASAIDA BETWEEN ... THEN VLRTOTALVDA ELSE 0 END) e CRESCIMENTO com TO_CHAR(CRESCIMENTO_NUM, 'FM999G990D0') || '%'`

### 📌 Lição #45 — Categoria: `SQL` (2026-12-21 17:52:59)
- **Erro Identificado na Revisão**: Gerou texto markdown no .sql, iniciou com WITH sem SELECT * FROM, omitiu /*+ MATERIALIZE */, usou alias A inexistente na CTE_CUSTOS, errou lojas divergentes (17 e 6) e truncou o SQL no final
- **Regra Definitiva Aprendida**: **Arquivos .sql para Consinco devem conter apenas SQL puro sem markdown ou comentarios, iniciar com SELECT * FROM (, usar /*+ MATERIALIZE */ nas CTEs e conferir todos os aliases de tabela**
- ❌ **Como NÃO fazer**: `Claro, aqui esta... WITH CTE_CUSTOS AS ( SELECT A.NROEMPRESA ... FROM MRL_PRODUTOEMPRESA PE`
- ✅ **Como FAZER**: `SELECT * FROM ( WITH CTE_CUSTOS AS ( SELECT /*+ MATERIALIZE */ PE.NROEMPRESA ... FROM MRL_PRODUTOEMPRESA PE ... )`

### 📌 Lição #46 — Categoria: `SQL` (2026-12-22 08:44:52)
- **Erro Identificado na Revisão**: Usou AS T em alias de subquery no Oracle (ORA-00933), escreveu QTENTRADA em vez de QTDENTRADA, referenciou D.QTDSAIDA em vez do alias D.QTD_SAIDA e omitiu /*+ MATERIALIZE */
- **Regra Definitiva Aprendida**: **Em Oracle nunca usar AS antes de alias de tabela/subquery, manter nomes exatos de colunas (QTDENTRADA) e aliases da CTE (QTD_SAIDA) e sempre usar /*+ MATERIALIZE */ nas CTEs**
- ❌ **Como NÃO fazer**: `SELECT * FROM ( ... C.QTENTRADA ... WHERE D.QTDSAIDA <> 0 ) AS T`
- ✅ **Como FAZER**: `SELECT * FROM ( WITH CTE_DIAS AS ( SELECT /*+ MATERIALIZE */ ... C.QTDENTRADA ... WHERE D.QTD_SAIDA <> 0 )`

### 📌 Lição #47 — Categoria: `SQL` (2026-12-22 09:24:39)
- **Erro Identificado na Revisão**: Gerou texto explicativo em portugues no arquivo .sql em vez do codigo Oracle SQL executavel
- **Regra Definitiva Aprendida**: **Arquivos .sql devem conter exclusivamente codigo Oracle SQL executavel, iniciando diretamente com SELECT * FROM (, sem explicacoes ou markdown**
- ❌ **Como NÃO fazer**: `A consulta SQL fornecida e uma consulta complexa que busca...`
- ✅ **Como FAZER**: `SELECT * FROM ( WITH CTE_ENTRADAS AS ( SELECT /*+ MATERIALIZE */ ... ) SELECT ... FROM CTE_ENTRADAS )`

### 📌 Lição #48 — Categoria: `SQL` (2026-12-22 15:01:21)
- **Erro Identificado na Revisão**: Omitiu wrapper SELECT * FROM (...) com CTEs /*+ MATERIALIZE */, usou aliases inexistentes (PE, EMP, ENT) sem os JOINs e usou NOT IN em MLF_NOTAFISCAL sem filtrar na CTE de topo
- **Regra Definitiva Aprendida**: **Sempre envelopar CTEs WITH /*+ MATERIALIZE */ em SELECT * FROM (...), declarar todos os JOINs usados no SELECT e aplicar Piramide de Afunilamento na primeira CTE antes de cruzar MLF_NOTAFISCAL/MLF_NFITEM, sem ponto e virgula final.**
- ❌ **Como NÃO fazer**: `SELECT P.DEPARTAMENTO FROM MAP_PRODUTO P WHERE P.SEQPRODUTO NOT IN (SELECT I.SEQPRODUTO FROM MLF_NOTAFISCAL NF ...);`
- ✅ **Como FAZER**: `SELECT * FROM ( WITH CTE_PRODUTOS AS (SELECT /*+ MATERIALIZE */ ...), CTE_ENTRADAS AS (SELECT /*+ MATERIALIZE */ DISTINCT ... FROM MLF_NOTAFISCAL NF INNER JOIN CTE_PRODUTOS P ...) SELECT ... FROM CTE_PRODUTOS P INNER JOIN MRL_PRODUTOEMPRESA PE ... LEFT JOIN CTE_ENTRADAS ENT ... WHERE ENT.SEQPRODUTO IS NULL )`

### 📌 Lição #49 — Categoria: `PYTHON` (2026-12-29 09:08:11)
- **Erro Identificado na Revisão**: Gerou especificacao textual de XLSX em vez de codigo Python executavel
- **Regra Definitiva Aprendida**: **Quando a categoria for python e o prompt pedir um script Python, retornar exclusivamente codigo Python puro e executavel, sem texto explicativo ou especificacao de planilha.**
- ❌ **Como NÃO fazer**: `Dashboard de Incineracao de Produtos — Estrutura para XLSX...`
- ✅ **Como FAZER**: `import json\nfrom pathlib import Path\n...`

### 📌 Lição #50 — Categoria: `SQL` (2026-12-29 12:09:39)
- **Erro Identificado na Revisão**: Pedido de compra de fornecedor externo em transito (QTDTOTTRANSITO > 0) sumia da base de ruptura porque MAXV_MSUPEDIDOSUPRIMREC zerava o saldo e a CTE TRANSITO filtrava apenas SEQFORNECEDOR IN (15, 16, 50).
- **Regra Definitiva Aprendida**: **Na CTE PEND_COMPRA (Arquivo_Gera_Base_Principal.sql), sempre unir via UNION ALL o saldo de MAXV_MSUPEDIDOSUPRIMREC (TIPPEDIDOSUPRIM = 'C') com MSU_PSITEMRECEBER.QTDTOTTRANSITO dos pedidos de compra de fornecedores externos (PS.TIPPEDIDOSUPRIM = 'C' AND PS.SEQFORNECEDOR NOT IN (15, 16, 50) AND NVL(R.QTDTOTTRANSITO, 0) > 0), mantendo TRANSITO exclusivo para transferencias entre CDs (15, 16, 50).**
- ❌ **Como NÃO fazer**: `Filtrar apenas MAXV_MSUPEDIDOSUPRIMREC em PEND_COMPRA e apenas SEQFORNECEDOR IN (15, 16, 50) em TRANSITO.`
- ✅ **Como FAZER**: `Unir na CTE PEND_COMPRA o saldo de MAXV_MSUPEDIDOSUPRIMREC com QTDTOTTRANSITO de MSU_PSITEMRECEBER para PS.TIPPEDIDOSUPRIM = 'C' AND PS.SEQFORNECEDOR NOT IN (15, 16, 50).`

### 📌 Lição #51 — Categoria: `SQL` (2026-12-29 12:09:43)
- **Erro Identificado na Revisão**: Necessidade de incluir preco de venda atual e indicador de promocao na base principal (abase.txt / Arquivo_Gera_Base_Principal.sql) sem duplicar linhas por segmento ou embalagem.
- **Regra Definitiva Aprendida**: **Usar CTE PRECOS materializada cruzando MRL_PRODEMPSEG com MAX_EMPRESA (S.NROSEGMENTO = ME.NROSEGMENTOPRINC) e MAD_FAMSEGMENTO (S.QTDEMBALAGEM = NVL(FS.PADRAOEMBVENDA, 1)), agrupando por (SEQPRODUTO, NROEMPRESA) com MAX(ROUND(NVL(NULLIF(S.PRECOVALIDPROMOC, 0), S.PRECOVALIDNORMAL), 2)) AS PRECO e MAX(CASE WHEN NVL(S.PRECOVALIDPROMOC, 0) > 0 THEN 'P' END) AS PROMOCAO.**
- ❌ **Como NÃO fazer**: `Cruzar MRL_PRODEMPSEG sem filtrar NROSEGMENTOPRINC e PADRAOEMBVENDA ou sem agrupar por loja/produto.`
- ✅ **Como FAZER**: `CTE PRECOS com /*+ MATERIALIZE */ filtrando NROSEGMENTO = ME.NROSEGMENTOPRINC e QTDEMBALAGEM = NVL(FS.PADRAOEMBVENDA, 1) e GROUP BY S.SEQPRODUTO, S.NROEMPRESA.`

### 📌 Lição #52 — Categoria: `VAR_F7` (2026-12-29 16:56:40)
- **Erro Identificado na Revisão**: Lista LSx do Consinco quebra o SQL nas virgulas dentro do ComboBox e estoura 145 caracteres com multiplos filtros; TRANSLATE antes do UPPER falha em minusculas acentuadas
- **Regra Definitiva Aprendida**: **1) Nunca usar virgulas (REGEXP_LIKE, NOT IN) no SQL de listas LSx do Consinco pois o Delphi faz split por virgula; 2) Quando houver multiplos valores ou exclusoes, preferir LTx com sentinela 0 e INSTR; 3) Aplicar UPPER sempre por dentro de TRANSLATE(UPPER(col), ...)**
- ❌ **Como NÃO fazer**: `REGEXP_LIKE(CATEGORIA,'ALMO|SERV','i') em LS1 ou UPPER(TRANSLATE(:LT1, ...))`
- ✅ **Como FAZER**: `Usar LTx com NVL(TRIM(:LT1),'0')='0' OR INSTR(','||REPLACE(TRANSLATE(UPPER(:LT1),'ÁÉÍÓÚÀÈÌÒÙÃÕÂÊÎÔÛÇ','AEIOUAEIOUAOAEIOUC'),' ','')||',', ','||REPLACE(TRANSLATE(UPPER(TRIM(COL)),'ÁÉÍÓÚÀÈÌÒÙÃÕÂÊÎÔÛÇ','AEIOUAEIOUAOAEIOUC'),' ','')||',')>0`

### 📌 Lição #53 — Categoria: `SQL` (2026-12-31 09:37:35)
- **Erro Identificado na Revisão**: Falso positivo de STATUS_ITEM = A - ATIVO quando o saldo restante do pedido foi cancelado em MSU_PSITEMRECEBIDO.QTDCANCELADA
- **Regra Definitiva Aprendida**: **Sempre somar SUM(NVL(L.QTDCANCELADA, 0)) em MSU_PSITEMRECEBIDO e calcular SALDO_PENDENTE = GREATEST(PEDIDA - ATENDIDA - CANCELADA, 0); se ATENDIDA + CANCELADA >= PEDIDA e CANCELADA > 0, classificar como L - ENC. CANC (ou C - CANCELADO se ATENDIDA = 0), mesmo que MSU_PSITEMRECEBER.STATUSITEM esteja A**
- ❌ **Como NÃO fazer**: `CASE I.STATUSITEM WHEN 'A' THEN 'A - ATIVO' ... END AS STATUS_ITEM (sem somar QTDCANCELADA)`
- ✅ **Como FAZER**: `SUM(NVL(L.QTDCANCELADA, 0)) AS QUANTIDADE_CANCELADA e CASE avaliando ATENDIDA + CANCELADA >= PEDIDA -> 'L - ENC. CANC'`
