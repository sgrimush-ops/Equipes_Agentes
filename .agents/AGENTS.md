# REGRA #0 — Orquestração Híbrida Obrigatória (IA Online + Motor Híbrido ISMA/Ollama)

Para economizar tokens online e utilizar o servidor **ISMA GPU** (`https://isma.baklizi.com.br:8443` como motor principal, com **Ollama local** em `http://127.0.0.1:11434` apenas como fallback), **sem que o usuário precise lembrar ou repetir esta instrução**, todo agente neste workspace deve seguir obrigatoriamente este fluxo:

1. **Delegação Obrigatória de Tarefas de Digitação / Geração para o Executor Híbrido (`executor_ia.py`):**
   Sempre que a tarefa envolver **gerar/digitar código ou texto do zero ou em bloco extenso** (novas queries SQL, scripts Python, documentações `Var - F7`, templates, resumos ou tratamento de texto/dados), a IA Online **NÃO** deve digitar o rascunho inteiro diretamente na nuvem.
   - **IA Online (Arquiteta e Revisora):** Analisa o pedido, consulta o dicionário/regras e monta um **briefing técnico enxuto** (tabelas, joins, filtros, estrutura).
   - **Executor Híbrido (ISMA principal / Ollama fallback via `executor_ia.py`):** Executa a geração pesada a custo zero de tokens online (usar sempre `python -u` para logs em tempo real):
     ```powershell
     python -u orquestracao/scripts/executor_ia.py executar --categoria <sql|var_f7|python|codigo_rapido|dados|geral> --prompt "Briefing técnico..." --saida "caminho/arquivo"
     ```
   - **Exceção de Bom Senso:** Edições cirúrgicas pequenas (`edit_file` pontual em arquivo já existente), leituras, diagnósticos ou respostas curtas de chat ficam na IA Online.

2. **Revisão Obrigatória e Ciclo de Ensino Anti-Reincidência:**
   - A IA Online **sempre lê e revisa** o arquivo gerado pelo executor (`read_file`) antes de entregar ao usuário.
   - Se o executor cometer qualquer erro de sintaxe, regra Consinco ou padrão do projeto, a IA Online **corrige o arquivo** e **ensina obrigatoriamente** a base de conhecimento:
     ```powershell
     python -u orquestracao/scripts/executor_ia.py ensinar --categoria <cat> --erro "..." --regra "..." --errado "..." --correto "..."
     ```

---

# Regras de Performance e Padrões para SQL Consinco / Oracle

Ao criar ou refatorar scripts SQL focados no ERP Totvs Consinco (Banco Oracle), os agentes devem obrigatoriamente seguir estas regras de performance para evitar timeout no processamento e travas do validador interno do SGI/Consinco:

1. **Evitar Loops com `OR EXISTS` ou `NOT EXISTS` em blocos de repetição:** 
   Se uma lógica de busca ou filtro (como encontrar o Fornecedor Principal de um produto) se repete em múltiplas subconsultas (ex: em blocos de `UNION ALL`), **nunca** deixe o banco recalcular isso múltiplas vezes. Isole a lógica em uma CTE (`WITH ... AS`).

2. **Obrigatoriedade do Hint `/*+ MATERIALIZE */`:** 
   Sempre que isolar blocos pesados ou tabelas transacionais em uma CTE (`WITH`), insira a instrução `/*+ MATERIALIZE */` logo após o `SELECT`. Isso força o banco Oracle a salvar o resultado na memória RAM (Temporary Tablespace) antes de realizar os joins principais, evitando lentidão catastrófica.
   - *Exemplo*: `WITH PRODUTOS AS (SELECT /*+ MATERIALIZE */ A.SEQPRODUTO ... )`

3. **Bypass do Validador "Não é uma consulta" (Erro de CTE):** 
   O módulo de Consulta Criação do Totvs Consinco possui um validador arcaico que exige que a mesmíssima primeira palavra do código seja `SELECT`. Se a query começar com `WITH`, ele emitirá o erro *"A instrução SQL informada, não é uma consulta"*. 
   - **Solução Obrigatória:** Para usar CTEs e ao mesmo tempo passar pelo validador, você deve envelopar a query inteira com um `SELECT` fantasma externo.
   - *Estrutura Correta*:
     ```sql
     SELECT *
     FROM (
         WITH CTE_EXEMPLO AS (
             SELECT /*+ MATERIALIZE */ ...
         )
         SELECT ...
         FROM ...
     )
     ```

4. **Proibição Absoluta de Comentários no Código SQL:**
   O parser/validador do Totvs Consinco remove quebras de linha em alguns cenários e tenta executar a query em uma única string de texto. Se houver qualquer comentário no estilo `-- comentário` ou `/* comentário */` inserido no meio do script, o Consinco transformará o restante do código válido em um comentário gigantesco, resultando em erro fatal (`missing expression`, etc). **NUNCA comente dentro dos arquivos SQL!**

5. **Proibição de Operadores Aritméticos Externos a Blocos `CASE` (Prevenção de `ORA-00936`):**
   Nunca envolva uma expressão `CASE` com parênteses para aplicar operações matemáticas fora dela (ex: `( CASE WHEN ... END ) - NVL(...)`). O parser do Consinco interpreta o `)` após o `END` como encerramento do `CASE` e acusa erro de sintaxe no `-` antes do `ELSE`. **Aplique sempre a aritmética internamente em cada ramo `THEN` e `ELSE`.**

6. **Alinhamento Rigoroso 1-para-1 em `UNION` e `UNION ALL` (Prevenção de `ORA-01790`):**
   Todos os blocos de um `UNION` ou `UNION ALL` (como dados principais vs `TOTAL GERAL ->`) devem possuir a **exata mesma quantidade de colunas**, a **mesma ordem posicional** e os **mesmos tipos de dados**. Colunas de ordenação interna devem ser espelhadas em todos os blocos do `UNION`.

7. **Filtros Multi-Valores em Binds (`:LT3`) via `INSTR` (Evitar Falhas de Bind Delphi):**
   Nunca utilize subconsultas com `CONNECT BY` em CTEs materializadas para separar strings com vírgula. Utilize sempre a busca nativa por delimitadores:
   `INSTR(',' || UPPER(REPLACE(:LT3, ' ', '')) || ',', ',' || UPPER(TRIM(COLUNA)) || ',') > 0`.

8. **Compatibilidade Estrita com as Variáveis da Tela (`Var - F7`):**
   O SQL não deve depender de macros `#LTx` que não estejam cadastradas no formulário da tela atual. Se as macros de loja ou status não existirem no `Var - F7`, use os valores fixos no código (`IN (1,2...18,50,900)` e `NOT IN (2)`) para evitar que a substituição vazia resulte em `IN ()` e `ORA-00936`.

9. **Limite Rígido de 145 Caracteres para SQL da Lista (`Var - F7` / `LSx`):**
   O campo de cadastro da instrução SQL da lista de seleção (`LS1`, `LS2`, etc.) na tela `Var - F7` do Consinco possui limite físico restrito. O script da lista **nunca pode ultrapassar 145 caracteres (incluindo espaços e quebras)**. Construa queries de listas extremamente enxutas e em uma única linha.

10. **Padrão Obrigatório de Vendas Rápidas via `MRL_CUSTODIA`:**
    Para apuração de vendas consolidadas e faturamento por período e loja (Rankings, Giro, Curva ABC), **nunca varra documentos fiscais item a item** (`MLFV_BASENFE` + `MFLV_BASEDFITEM` ou `MFL_DFITEM`). Use obrigatoriamente a tabela analítica oficial **`MRL_CUSTODIA`** (`VLRTOTALVDA` para valor financeiro e `QTDVDA` para quantidade) filtrando por `DTAENTRADASAIDA`. Ao consultar saídas complementares (Devolução `802`, Troca `860`, Incineração `821, 831`), unifique todas as verificações fiscais em **um único scan** com `CASE WHEN CODGERALOPER IN (...)`.

11. **Comparativo de Estoque WMS vs. ERP (Bypass do Bloqueio `LOG0085`):**
    Para inventários e conciliações em tempo real sem travar a tela `LOG0085`, cruze `MRL_PRODUTOEMPRESA` (`ESTQDEPOSITO`) com `MLO_ENDERECO` (`ESPECIEENDERECO = 'A'` apanha, `'P'` pulmão), apurando pendências em trânsito com `MLO_CARGARECPROD` (recebimento não armazenado) e `MLO_CARGAEXPPROD` (separação liberada). Use `FULL OUTER JOIN` em CTE materializada para garantir que produtos com saldo apenas no WMS ou apenas no ERP não sejam omitidos. **`ESTQGERENCIAL` não existe em `MRL_PRODUTOEMPRESA`**; as reservas comerciais são obtidas pela soma `(NVL(QTDRESERVADAVDA,0) + NVL(QTDRESERVADARECEB,0) + NVL(QTDRESERVADAFIXA,0) + NVL(QTDRESERVADAFISC,0))`.

12. **Expurgo Dinâmico Multi-Termos (`LT2`) com Imunidade a Acentos e Espaços:**
    Ao implementar filtros de exclusão/expurgo de categorias ou departamentos onde o usuário digita múltiplos termos separados por vírgula em um bind literal (`LT2`), utilize `REGEXP_LIKE` combinado com `TRANSLATE` para remover acentuação gráfica e `REPLACE` para eliminar espaços:
    `NOT REGEXP_LIKE(REPLACE(TRANSLATE(UPPER(COLUNA), 'ÁÉÍÓÚÀÈÌÒÙÃÕÂÊÎÔÛÇ', 'AEIOUAEIOUAOAEIOUC'), ' ', ''), REPLACE(REPLACE(TRANSLATE(UPPER(TRIM(:LT2)), 'ÁÉÍÓÚÀÈÌÒÙÃÕÂÊÎÔÛÇ', 'AEIOUAEIOUAOAEIOUC'), ' ', ''), ',', '|'), 'i')`.
    Sempre preveja o sentinela `0` / `'NENHUM'` para desativar o expurgo (`NVL(TRIM(:LT2), '0') IN ('0', 'NENHUM', '')`).

13. **Regra de Ouro da Pirâmide de Afunilamento e Pesquisa Inteligente Inicial (Topo da Pirâmide):**
    Sempre que houver códigos específicos informados ou a filtrar (como códigos de fornecedores, produtos, compradores, departamentos ou lojas), esses filtros devem ser posicionados obrigatoriamente no **topo da pirâmide**, isto é, na **primeira CTE materializada (`WITH ... AS (SELECT /*+ MATERIALIZE */ ...)`)**. Isso afunila a massa de dados para dezenas ou centenas de registros antes de qualquer cruzamento com tabelas massivas ou transacionais (`MRL_CUSTODIA`, `MLF_NOTAFISCAL`, `MLF_NFITEM`, `MRL_PRODUTOEMPRESA`). **NUNCA varra tabelas gigantes abertas para o banco todo para depois filtrar por fornecedor/produto**, pois isso causa timeout imediato e travamento da sessão no Oracle/Consinco.

14. **Prevenção de Truncamento de 3 Letras em Listas (`LSx`) no Delphi via `DECODE` + `CONNECT BY`:**
    Nunca utilize coleções de tipos Oracle como `SYS.ODCIVARCHAR2LIST` em queries de listas (`LSx`) do Consinco, pois o driver Delphi não define a largura estática do campo e trunca as opções para 3 caracteres (ex: `AGU`, `ATE`, `ATR`, `NÃO`, `TOD`). Para gerar opções fixas sem estourar o limite de 145 caracteres, use sempre a projeção:
    `SELECT DECODE(LEVEL,1,'TODOS',2,'OPCAO1',3,'OPCAO2') FROM DUAL CONNECT BY LEVEL<=N`.

15. **Status de Suprimento: Prevalência do Status do Item (`STATUSITEM`) sobre a Capa (`SITUACAOPED`):**
    Em relatórios de pedidos de compra e suprimentos (`MSU_PEDIDOSUPRIM` / `MSU_PSITEMRECEBER`), a capa do pedido (`SITUACAOPED`) frequentemente permanece `'A'` (Aberto) mesmo quando itens individuais são cancelados. Para apurar cortes, cancelamentos e pendências reais de produtos, baseie-se exclusivamente no status da linha do item (`MSU_PSITEMRECEBER.STATUSITEM`) e na relação entre `QUANTIDADE_PEDIDA` e `QUANTIDADE_ATENDIDA` (`MSU_PSITEMRECEBIDO`), tratando `ATEND_PARC` para entregas incompletas e `NÃO_ATENDIDO` para quantidade zero após a data limite.

16. **Expurgo Exclusivo de Cancelados via Bind (`:NR1 = 2`) e Desacoplamento Financeiro via `LEFT JOIN`:**
    Em consultas de contratos e acordos comerciais (`MSUV_ACORDOPROMOC`) cruzados com financeiro (`FI_TITULO` / `CTE_TITULOS_GLOBAL`):
    - **Proibição de `INNER JOIN` Restritivo:** Nunca cruze acordos comerciais com títulos financeiros via `INNER JOIN` associado estritamente à movimentação de quitação (`TEVE_MOV_QUITACAO_PERIODO = 1`), pois acordos cancelados muitas vezes não possuem títulos gerados ou foram liquidados sem quitação no período, gerando descarte silencioso e não intencional dos dados.
    - **Cruzamento Seguro com `LEFT JOIN`:** Utilize sempre `LEFT JOIN` com a base de títulos, permitindo que acordos cancelados ou sem financeiro continuem visíveis.
    - **Governança Estrita do `:NR1`:** O expurgo de registros cancelados deve ser prerrogativa estrita e exclusiva da variável de tela (`NVL(TO_NUMBER(:NR1), 0) != 2 OR A.STATUS != 2`). Quando `:NR1 = 0`, a consulta deve trazer obrigatoriamente tanto ativos quanto cancelados.
    - **Cobertura Temporal Ampla (`:DT1` e `:DT2`):** O filtro de período comercial deve aceitar a data de emissão/alteração do contrato (`TRUNC(A.DTAEMISSAO) BETWEEN :DT1 AND :DT2 OR TRUNC(AC.DTAALTERACAO) BETWEEN :DT1 AND :DT2`) além da movimentação de quitação (`TEVE_MOV_QUITACAO_PERIODO = 1`), garantindo a captura de todos os acordos emitidos ou cancelados na janela selecionada.
    - **Mapeamento Semântico Robusto em `:LS2`:** Ao ler seletores de situação financeira (`:LS2`), use sempre busca semântica (`INSTR(UPPER(:LS2), 'CANCEL') > 0`) para blindar contra variações de índice numérico (ex: `4 - CANCELADO` vs `5 - CANCELADO`).

17. **Limite Físico de 32 KB (32.767 Bytes) do Campo de Comandos (`TMemo` Delphi / Consinco):**
    O editor de texto da tela **Consulta Criação / Consulta Executar** do Totvs Consinco utiliza um componente Win32 padrão (`TMemo` Delphi) com capacidade máxima rígida de **32.767 caracteres (32 KB)**. Se o script SQL ultrapassar esse limite com as quebras de linha Windows (`CRLF`), o sistema trunca silenciosamente o texto nos 32.767 bytes ao colar, cortando o final da query e gerando o erro fatal:
    *"A consulta deve terminar com um comando SELECT. Verifique!"*.
    - **Solução Obrigatória:** Otimizar o código SQL evitando recuos/indentações excessivos (máximo 4 a 6 espaços), compactando cláusulas de projeção repetitivas e listas `IN (...)` para garantir que o tamanho final com `CRLF` fique sempre **abaixo de 28.000 bytes** (margem segura de no mínimo 4 KB).

18. **Segregação Mútua Exclusiva de Colunas Especializadas (Anti-Duplicidade de Faturamento):**
    Ao criar colunas exclusivas para modalidades específicas de contrato (ex: `VALOR_ACORDO_ACRJBP` e `VALOR_BAIXA_ACRJBP`), é mandatório aplicar exclusividade mútua na coluna genérica (`VALOR_ACORDO` e `VALOR_PAG_REGISTRADO`) via `CASE WHEN NVL(VLR_ACORDO_ACRJBP, 0) = 0 THEN ... ELSE NULL END`. Nos blocos de fechamento (`TOTAL GERAL ->`), aplique o mesmo filtro de exclusão no somatório (`NVL(SUM(CASE WHEN NVL(VLR_ACORDO_ACRJBP, 0) = 0 THEN VLRACORDO ELSE 0 END), 0)`), impedindo que o mesmo contrato seja computado duas vezes na mesma linha ou duplique o faturamento no rodapé.

19. **Imunidade de Identificador em CTEs Encadeadas (`ORA-00904`):**
    Ao encadear CTEs materializadas onde uma consome a outra, nunca confie exclusivamente em aliases renomeados (`TA.CODESPECIE AS ESPECIE_TITULO`). Projete sempre a coluna com seu nome original e com o alias (`TA.CODESPECIE, TA.CODESPECIE AS ESPECIE_TITULO`), blindando a CTE consumidora contra `ORA-00904: invalid identifier`.

20. **Títulos Centralizados de Acordos Comerciais na Matriz (`T.NROEMPRESA IN (1, 3, 15, 50, 900)`) e Blindagem por Valor Exato:**
    Ao cruzar acordos comerciais rateados por filial (`MSUV_ACORDOPROMOC`) com o contas a receber (`FI_TITULO`), o ERP Totvs Consinco frequentemente gera as duplicatas centralizadas na Loja 3 (Matriz/Centralizadora), mantendo o número do acordo (`T.NROTITULO = A.NROACORDO`), porém gravando `T.NROEMPRESA = 3`:
    - **Amarração Cross-Company:** Nunca restrinja o cruzamento estritamente a `T.NROEMPRESA = A.NROEMPRESA`. Permita empresas centralizadoras (`T.NROEMPRESA IN (1, 3, 15, 50, 900)`).
    - **Anti-Ambiguidade por Valor Exato:** Como filiais distintas podem compartilhar o mesmo número sequencial de acordo (ex: Acordo nº 36 na Loja 5 e na Loja 8), desfaça a ambiguidade exigindo paridade nominal matemática (`ABS(NVL(T.VLRORIGINAL, 0) - NVL(A.VLRACORDO, 0)) < 0.05` ou via `MSU_ACORDOPROMOCPARCELA`), impedindo multiplicação cartesiana de linhas.
    - **Auditoria Ativa de Cancelados (`T.SITUACAO != 'C'`):** Títulos cancelados no financeiro devem ser rigorosamente desconsiderados (`T.SITUACAO != 'C'`). Se o acordo comercial permanecer ativo/concluído e o título estiver cancelado, o relatório deve apontar legitimamente `'Sem Título'`, operando como instrumento ativo de auditoria contábil para identificar títulos cancelados indevidamente ou pendentes de reemissão.

21. **Hierarquia de Auditoria de Usuário (`PRIORIDADE_OP`) e Rastreio de Cancelamentos sem Afetar o Financeiro (`CTE_AUDIT_CANC`):**
    Na coluna de auditoria de ações do usuário (`USUARIO_DATA_HORA_ALTERACAO`), nunca deixe o campo em branco quando o título for cancelado (`T.SITUACAO = 'C'`) ou quando uma operação de baixa for cancelada (`OPCANCELADA = 'S'` ou `USUCANCELOU IS NOT NULL`), mantendo os valores pagos/quitados zerados (`R$ 0,00`):
    - **Hierarquia em Títulos Ativos (`CTE_OPERACOES_RAW` / `CTE_OPERACOES_TITULO`):** Classifique as operações em 3 níveis de prioridade (`DENSE_RANK LAST ORDER BY PRIORIDADE_OP, DTAALTERACAO_EFETIVA NULLS FIRST, SEQTITOPERACAO`):
      1. `PRIORIDADE_OP = 3` (Manutenção/Baixa Ativa: `CODOPERACAO NOT IN (16, 18)` e não cancelada): única categoria que soma em `VLROPERACAO` (`VALOR_PAG_REGISTRADO`).
      2. `PRIORIDADE_OP = 2` (Operação Cancelada: `TRIM(OPCANCELADA) = 'S'` ou `TRIM(USUCANCELOU) IS NOT NULL`): soma `0` no financeiro e projeta `NVL(TRIM(USUCANCELOU), TRIM(USUALTERACAO)) || ' (CANC)'` com `GREATEST(NVL(DTAHORAALTERACAO, DTAALTERACAO), NVL(DTACANCELOU, ...))` caso não exista outra manutenção ativa.
      3. `PRIORIDADE_OP = 1` (Inclusão do Título: `CODOPERACAO IN (16, 18)` ativa): soma `0` e exibe o criador do título quando não houve nenhuma manutenção posterior.
    - **Fallback para Linhas `'Sem Título'` (`CTE_AUDIT_CANC` + `MSU_ACORDOPROMOC`):** Quando o acordo não possui título ativo (`TG.SEQTITULO IS NULL`), busque o histórico de títulos/operações cancelados em `CTE_AUDIT_CANC` (via `NROACORDO`, `FI_TITOPERACAO.NROPROCESSO = A.SEQPROCESSO` e `MSU_ACORDOTITULORECEB.LINKERP`) e, na ausência total de títulos em `FI_TITULO` (como em acordos de `SELL-IN` liquidados diretamente na entrada das NFs do pedido), utilize como fallback os campos de auditoria da própria `MSU_ACORDOPROMOC` (`USUCANCELAMENTO`, `USUALTERACAO`, `USUEXPFINANCEIRO`, `USUAPROVREPROV`, `USUINCLUSAO`).
    - **Prevenção de `ORA-00979` em `COALESCE` com `MAX()`:** Ao combinar colunas de CTEs (`TG.USU_ULTIMA_ALTERACAO`, `CA.USU_CANC`) com agregações (`MAX(AC.USUALTERACAO)`) dentro de um mesmo `COALESCE`, declare obrigatoriamente cada coluna individualmente na cláusula `GROUP BY` (e nunca apenas expressões combinadas `NVL(A, B)`).

22. **Auditoria de Descontos de PDV (Fiscal de Caixa via `CONSINCOMONITOR` vs. Automático via `MFL_DFITEMACRESCDESCTO`):**
    No Consinco PDV / AcruxMonitor (`PDVORIGEM = 1`), `MFL_CUPOMFISCAL.SEQSUPERVISOR` replica `SEQOPERADOR`, não identificando o Fiscal de Caixa. Para auditar descontos manuais vs. automáticos (usando apenas `:DT1`, `:DT2` e `:LT1`, sem `LS1`):
    - **Relatório Detalhado (Exclusivo para Descontos Manuais de Fiscal de Caixa):** Extraia de `CONSINCOMONITOR.TB_LOGSEGURANCAPDV` (`METODO IN ('mtDescontoItemDiferencaPreco', 'mtDescontoCupom')`, onde `SEQUSUARIO` = Fiscal em `CONSINCO.GE_USUARIO.SEQUSUARIO`), cruzando pela PK `(NROEMPRESA, NROCHECKOUT, SEQLOGSEGPDV)` com `TB_LOGSEGDOCTOPDV` (`COO = NUMERODF`, `DTAMOVIMENTO`), `TB_LOGSEGITEMPDV` (`SEQITEM = SEQITEMDF`) e `TB_LOGSEGVALORPDV` (`VALOR`). Exija `INNER JOIN CONSINCO.MFL_CUPOMFISCAL CF` com `CF.STATUSCF != 'C' AND CF.STATUSITEM != 'C'` para expurgar senhas digitadas em itens/cupons abortados ou cancelados em seguida, usando `CF.CODPRODUTO` para cruzar com `MAP_PRODUTO`. **Atenção Crítica (`CF.VLRITEM` já é BRUTO):** na `MFL_CUPOMFISCAL`, `CF.VLRITEM` armazena o valor **bruto** do item (antes do desconto); nunca faça `CF.VLRITEM + CF.VLRDESCONTO`. Use `VLR_BRUTO_NUM = NVL(CF.VLRITEM, 0)` e `VLR_LIQ_NUM = NVL(CF.VLRITEM, 0) - VLR_DESCONTO` (subtraindo dentro de cada ramo do `CASE`).
    - **Relatório Consolidado por Tipo de Operação (`MFL_TIPOACRESCDESCTO` + `MFL_DOCTOFISCAL` + `MFL_DFITEMACRESCDESCTO`):** Parta de `CONSINCO.MFL_TIPOACRESCDESCTO T` (`NVL(T.INDTIPOACRESCDESCTO, 'D') = 'D'`, coluna `T.TIPOACRESCDESCTO`) com `LEFT JOIN` para o agrupamento de `MFL_DOCTOFISCAL D` + `MFL_DFITEMACRESCDESCTO A` unido obrigatoriamente por `A.SEQNF = D.SEQNF AND A.NROEMPRESA = D.NROEMPRESA` (coluna `A.VALOR`). Como o PDV absorve os descontos manuais de item dentro do código `21` na `MFL_DFITEMACRESCDESCTO`, injete o total de `mtDescontoItemDiferencaPreco` (vendas válidas) no código `2 - Desconto no item` e deduza esse mesmo valor do código `21 - Desconto por incentivo no item`. Para listar quais lojas deram o desconto (`Q_LOJAS`), pré-agrupe por `(SEQTIPOACRESCDESCTO, NROEMPRESA)` antes do `LISTAGG`.

23. **Filtros Numéricos com Operadores Relacionais Dinâmicos em Binds Literais (`:LT2`, `:LT3` para `>=x`, `>x`, `<=x`, `<x`, `=x`):**
    Em consultas de giro e auditoria de estoque (como Dias Sem Venda `DIAS_SEM_VDA` em `:LT2` e Dias Sem Entrada `DIAS_SEM_ENT` em `:LT3`), utilize variáveis literais (`LTx`) avaliadas no `WHERE` externo com `TRIM(:LTx)` e extração numérica via `TO_NUMBER(REGEXP_REPLACE(:LTx, '[^0-9-]', ''))` para suportar simultaneamente operadores `>=`, `>`, `<=`, `<`, `=`, número exato ou campo vazio sem erro de conversão no Oracle.

24. **Troco Solidário no PDV: Fonte Primária Exclusiva (`CONSINCOMONITOR.TB_DOCTOTROCOSOLIDARIO`) e Prevenção de Duplicidade com Tesouraria:**
    Para apurar valores arrecadados e rankear Operadoras de Caixa em campanhas de **Troco Solidário**:
    - **Fonte Única e Tempo Real:** Consulte exclusivamente `CONSINCOMONITOR.TB_DOCTOTROCOSOLIDARIO TS` unida pela PK `(NROEMPRESA, NROCHECKOUT, SEQDOCTO)` com `CONSINCOMONITOR.TB_DOCTO D` (`D.DTAMOVIMENTO`, `D.COO`, e `D.SEQUSUARIO` = Operadora em `CONSINCO.GE_USUARIO.SEQUSUARIO`) e `CONSINCOMONITOR.TB_DOCTOPAGTO P` (`SUM(NVL(P.VLRTOTAL, NVL(P.VALOR, 0)))` com `NVL(P.STATUS, 'A') != 'C`), expurgando estornos via `LEFT JOIN CONSINCOMONITOR.TB_DOCTOESTORNO EST ... WHERE EST.SEQDOCTO IS NULL`. A instituição beneficiada é obtida por `TS.SEQPESSOA = CONSINCO.GE_PESSOA.SEQPESSOA` (`NOMERAZAO`).
    - **Proibição de `UNION` com `FI_TSMOVENTRADAOUTROSOPER`:** Nunca una `TB_DOCTOTROCOSOLIDARIO` com `CONSINCO.FI_TSMOVENTRADAOUTROSOPER` (Tesouraria Outras Entradas), pois o ERP replica o movimento do PDV para a Tesouraria após o fechamento com `NROCUPOM` nulo/agrupado, duplicando os valores arrecadados de cada operadora.
    - **Prevenção de `ORA-00904` em `TB_DOCTO`:** Na tabela real `CONSINCOMONITOR.TB_DOCTO`, utilize estritamente `TS.NROEMPRESA` / `D.NROEMPRESA` (a coluna `NROEMPRESAERP` existe apenas na staging `MONX_DOCTO` e gera `ORA-00904` no schema `CONSINCOMONITOR`).

25. **Rastreio de Múltiplas NFs Referenciadas em Devoluções (`:LT1` via `HAVING`), Scan Único de `MFLV_BASEDFITEM` e Conciliação com Boleto (`MRL_TITULOFIN`) e Situação (`FI_TITULO`):**
    Em consultas de notas de devolução (`MLFV_BASENFE` + `MFLV_BASEDFITEM`, `CGO IN (802, 860)`, `consulta_devolucao_compra.sql`), onde as NFs de entrada originais ficam referenciadas no texto de `OBSERVACAO` (`Ref. NF: 423533...`):
    - **Proibição de Scan Duplo em `MFLV_BASEDFITEM` (`PRODUTOS_NF`) e Blindagem contra `ORA-01489` no `LISTAGG`:** Nunca crie uma segunda CTE varrendo `MFLV_BASEDFITEM` unida a uma CTE materializada (`DADOS_NF`) sem `WHERE` explícito, pois o otimizador Oracle perde o *Join Predicate Pushdown* na view `UNION ALL` e executa *Full Table Scan* em milhões de itens fiscais. Faça um único scan em `ITENS_BASE` com `N.TIPNOTAFISCAL = 'S'`, `I.TIPNOTAFISCAL = 'S'`, `I.CODGERALOPER IN (802, 860)` e `I.DTAEMISSAO` explícitos no `WHERE`, numerando os itens por NF (`ROW_NUMBER() OVER (PARTITION BY N.NROEMPRESA, N.SEQNF, N.TIPNOTAFISCAL ORDER BY I.SEQPRODUTO) AS RN_ITEM`). No agrupamento `DADOS_NF` (antes do `HAVING`), limite o `LISTAGG` (`CASE WHEN B.RN_ITEM <= 45 THEN SUBSTR(B.DESCCOMPLETA, 1, 55) END`) para jamais ultrapassar o teto de 4.000 bytes do `VARCHAR2` no Oracle (`ORA-01489: result of string concatenation is too long`) quando houver notas de devolução com mais de 100 itens no período consultado, mantendo o `SUM(B.VLRITEM)` sobre 100% dos itens.
    - **Conciliação de Valor Bruto vs. Desconto Real vs. Boleto (`MRL_TITULOFIN`) e Status (`FI_TITULO`):** Em devoluções, colunas internas como `I.VLRDESCCONTRATODEV` ou `I.VLRTOTICMSDESONERADO` podem vir preenchidas informativamente no banco (ex: 10% de contrato de fornecedor) mesmo quando a DANFE e o boleto não aplicam nenhum desconto (`DESCONTO = 0,00` na NF impressa e `VALOR_TOTAL_COM_IMPOSTOS = VALOR_LIQUIDO_NF = VALOR_DO_BOLETO`). Por isso, apure `VALOR_DESCONTO_ACORDO_NF` estritamente pela diferença efetiva (`VALOR_TOTAL_COM_IMPOSTOS_NUM - VALOR_BOLETO_NUM` ou `VALOR_TOTAL_COM_IMPOSTOS_NUM - VALOR_LIQUIDO_NF_NUM` quando houver redução real), projetando lado a lado `VALOR_LIQUIDO_NF` (`MAX(N.VLRTOTAL)`), `VALOR_DO_BOLETO` (`SUM(TF.VLRORIGINAL)` de `MRL_TITULOFIN`, `OBRIGDIREITO = 'D'`, `ESPECIEFORMAPAGTO = 'B'`) e `ABERTO_QUITADO` (`A` ou `Q` via `MIN(T.ABERTOQUITADO)` em `FI_TITULO`).
    - **Filtro no `HAVING` (Preservação da Soma dos Itens):** Aplique o filtro `:LT1` na cláusula `HAVING` sobre `MAX(COALESCE(NULLIF(TRIM(I.OBSERVACAO), ''), NULLIF(TRIM(N.OBSERVACAOLF), '')))` (e nunca no `WHERE` direto de `I.OBSERVACAO`), evitando que itens da mesma nota sem texto de observação sejam amputados do `SUM(I.VLRITEM)`.
    - **Isolamento de Número Inteiro por Vírgula:** Utilize `TRIM('|' FROM REGEXP_REPLACE(:LT1, '[^0-9]+', '|'))` combinado com fronteiras `(^|[^0-9])(...)([^0-9]|$)` no `REGEXP_LIKE` (para `OBSERVACAO`) e `INSTR` (para `N.NUMERONF`), permitindo buscar múltiplas NFs separadas por vírgula sem falsos positivos em valores monetários ou números parciais.
    - **Investigação Fornecedor vs. Transportadora:** Quando o usuário investigar se uma mercadoria foi devolvida contra o fornecedor ou contra a transportadora, oriente a usar `:NR1 = 0` e `:LS1 = ' TODAS AS REDES'` com os números das NFs em `:LT1`, pois devoluções contra a transportadora são emitidas no `SEQPESSOA` da transportadora.

26. **Curva ABC Subdividida em 6 Faixas (`A+`, `A-`, `B+`, `B-`, `C+`, `C-`) Particionada por Departamento (`PARTITION BY DEPARTAMENTO`) e Integrada à Query de Mínimo e Máximo (`consulta_min_max_geral.sql`):**
    A antiga query isolada `ranking_de_vendas_periodo.sql` foi descontinuada e sua inteligência de Curva ABC foi unificada diretamente na `consulta_min_max_geral.sql` (utilizando apenas o bind `:NR1` para os dias de pesquisa, sem `:NR2`):
    - **Afunilamento no Topo da Pirâmide (`FAMILIAS_VALIDAS` e `PRODUTOS_BASE`):** Posicione as famílias válidas (`BEBIDAS`, `MERCEARIA`, `PERFUMARIA E LIMPEZA`, `PRODUTOS PET`, `PERECIVEIS` exceto Nível 2 `FRUTAS E VERDURAS`, `PADARIA BAKLIZI`, `PADARIA INDUSTRIAL`, além de itens com `LEITE` ou `CARVAO`) e a restrição `EXISTS (SELECT 1 FROM MRL_PRODUTOEMPRESA PE WHERE PE.SEQPRODUTO = A.SEQPRODUTO AND PE.STATUSCOMPRA = 'A' ...)` logo na CTE inicial `PRODUTOS_BASE`. Todas as CTEs satélites (`PEND_COMPRA`, `PEND_TRANSF`, `TRANSITO`, `VENDAS`, `PONTO_EXTRA` e `FORN_PRINCIPAL`) devem fazer `INNER JOIN` com `PRODUTOS_BASE` / `FAMILIAS_VALIDAS` para jamais processar produtos inativos ou fora do mix.
    - **Scan Único em `MRL_CUSTODIA` e CTE Única para o Ranking (`RANKING_ABC`):** Na CTE `VENDAS`, extraia simultaneamente a quantidade por loja (`SUM(C.QTDVDA) AS QTD`) e o faturamento financeiro (`SUM(C.VLRTOTALVDA) AS VLR_VENDA`) nos últimos `NVL(:NR1, 90)` dias. Calcule a Curva ABC em uma única CTE `RANKING_ABC` consumindo diretamente `VENDAS` (evitando múltiplas CTEs `MATERIALIZE` em cascata na `TEMP` e sem `LEFT JOIN` desnecessário com itens zerados antes do `HAVING SUM(V.VLR_VENDA) > 0`).
    - **Subdivisão em 6 Faixas (`A+`, `A-`, `B+`, `B-`, `C+`, `C-`) por Departamento:** Aplique `PARTITION BY V.DEPARTAMENTO` nas janelas analíticas de `SOMA_ACUMULADA` e `SOMA_TOTAL`, classificando:
      - `'A+'`: primeiros 25% do faturamento acumulado do departamento (`<= 0.250001` ou `RN_DEPTO = 1` para blindar o Top 1 do departamento);
      - `'A-'`: de 25% a 50% do faturamento (`<= 0.500001`), fechando os 50% do bloco A;
      - `'B+'`: de 50% a 70% do faturamento (`<= 0.700001`), primeiros 20% do bloco B;
      - `'B-'`: de 70% a 90% do faturamento (`<= 0.900001`), últimos 20% do bloco B;
      - `'C+'`: de 90% a 95% do faturamento (`<= 0.950001`), primeiros 5% do bloco C;
      - `'C-'`: de 95% a 100% do faturamento (`> 0.950001`) e todos os produtos com venda `R$ 0,00` no período (`NVL(RK.RANK, 'C-') AS RANK`), posicionando a coluna `RANK` imediatamente ao lado de `DESCRICAO_PRODUTO`.

27. **Compactação de CTEs e Espelhamento da Consulta de Acordos Sem Variáveis (`consulta_acordos_verbas_data_mov_sem_var.sql`):**
    - **Eliminação de CTEs Redundantes para Redução de Tamanho:** Em consultas complexas com `UNION ALL` de totais e múltiplas CTEs materializadas, evite camadas intermediárias que apenas reprojetam colunas ou dividem agregações da mesma fonte (como `CTE_VALORES_PRE` + `CTE_BASE`, `CTE_CLASSIFICADA_PRE` + `CTE_CLASSIFICADA` e `CTE_TOTAIS_VALORES` + `CTE_TOTAIS_PARCELAS`). Unificá-las em `CTE_BASE`, `CTE_CLASSIFICADA` e `CTE_TOTAIS` reduz mais de 1 KB do script, diminui scans em `CTE_CLASSIFICADA` e mantém o SQL abaixo de ~25,8 KB para prevenir erros do parser/buffer do Consinco (`ORA-00923` por truncamento ou `Erro nº: 0` sem mensagem na versão sem variáveis).
    - **Espelhamento Fiel com a Versão com Filtros (`consulta_acordos_verbas_data_mov_filtro.sql`):** Ao manter a variante sem variáveis, preserve integralmente as regras financeiras e de auditoria da versão com filtros (`VLRORIGINAL`, `GLOBAL_VLR_VENCIDO`, `GLOBAL_VLR_AVENCER`, `[Comercial]`, `ACRJBP` e `CTE_AUDIT_CANC`), alterando exclusivamente a substituição dos binds (`:DT1`/`:DT2` por `ADD_MONTHS(TRUNC(SYSDATE), -12) AND ADD_MONTHS(TRUNC(SYSDATE), 6)` e `:NR1` por `A.STATUS != 2`).

---

# Regras para Automação de Interface Gráfica (GUI), OCR e PyInstaller no ERP Consinco

Ao criar automações desktop ou protótipos em Python para interagir visualmente com as telas do ERP Consinco:
1. **Consulte a Skill de Automação GUI Consinco:** Sempre leia e aplique os padrões descritos em `c:\Users\usr\Downloads\Equipes_Agentes\.agents\skills\automacao_gui_consinco\SKILL.md`.
2. **PyInstaller com RapidOCR:** É obrigatório usar `collect_submodules('rapidocr_onnxruntime')` além de `collect_data_files` nos arquivos `.spec` para evitar `AttributeError: module 'ch_ppocr_v3_det' has no attribute 'TextDetector'`.
3. **Mecânica de Rolagem no Consinco (Seta para Baixo):** Mapeie as `N` linhas visíveis iniciais (`step 0 até N-1`). A partir da `N`-ésima linha (`step >= N`), fixe a ancoragem de leitura e clique na coordenada `Y` da última linha visível, pois o foco permanece travado e os registros sobem na tabela.
4. **Isolamento de Coluna OCR via Recorte Assimetricamente Estreito:** Em colunas adjacentes a datas (ex: Valor ao lado de Vencimento), recorte caixas estreitas à direita (`[x - 20, y - 10, x + 65, y + 10]`) para impedir a captura acidental de anos (`2026`).
5. **Ativação Obrigatória com Setas (`Down` -> `Up`) em ComboBox Delphi:** No Consinco, ao abrir um ComboBox embutido no grid (`Alt + Down`), é obrigatório enviar `Down` para que o Delphi registre a alteração de índice (`OnChange`). Se a opção desejada for a primeira (ex: `DP 60`), envie `Up` em seguida para fixar a primeira opção. Nunca saia com `Tab` sem antes ter movimentado as setas, pois o Consinco deixará a célula vazia.
6. **Proibição de `Enter` no Grid / Confirmação via `Tab`:** Para avançar entre as células do grid (`Embalagem` -> `Lastro` -> `Altura` -> `Est. Min.`), utilize estritamente a tecla `Tab`. Nunca envie `Enter`, pois o Delphi pode fechar o grid ou mover para outra linha indesejada.
7. **Limpeza Prévia Obrigatória com Backspace e Delete (Prevenção de `60100`):** Ao dar `Tab` saindo da Embalagem, o Consinco frequentemente preenche o Lastro com o multiplicador da embalagem (`60`). Antes de digitar qualquer número nos campos numéricos, envie `Backspace` (x4) e `Delete` (x4) para limpar o campo antes do `pyautogui.write()`.
8. **Fechamento de Popups Modais em Sequência (`Alt + O`):** Feche popups modais de confirmação com `Alt + O` e sempre verifique com `win32gui` se há uma segunda janela modal de Atenção antes de prosseguir com a navegação de abas.
9. **Varredura Dinâmica e Total do Grid para Identificação de Embalagem:** Em tabelas logísticas do Consinco (*Espécie de Endereço*), a embalagem pode estar explícita na linha `APANHA` e omitida na linha `PULMAO`. Nunca use valores padrão fixos (`DP 60`). Realize uma varredura OCR na faixa do grid com regex `(CX|DP|UN|FD|PCT|PC|CJ|KG|LT)\s*\.?\s*\d+` para garantir que o robô selecione no ComboBox a embalagem real do produto (ex: `CX 120`).
10. **Isolamento de OCR e Prevenção de Falsa Detecção de Popups (Anti Auto-Detecção):**
    Nunca execute OCR em tela cheia (`pyautogui.screenshot()`) buscando palavras-chave de alerta (`SELECAO INVERSA`, `PULMAO`, `ERRO`). O próprio GAM ou aplicativos de apoio exibem esses termos em seus menus e logs de status. O OCR global lê o próprio painel e dispara rotinas de tratamento de popup fantasmas em loop. Restrinja a captura OCR estritamente às coordenadas da janela modal ativa (`win32gui.GetWindowRect(win32gui.GetForegroundWindow())`) ou à região central do ERP, ignorando o painel do robô.
11. **Diferenciação Semântica de Popups Delphi ("Atenção" vs "Seleção Inversa"):**
    Nunca assuma que qualquer popup com o título "Atenção" seja um aviso de Seleção Inversa. O Consinco usa o mesmo título para avisos de caracteres especiais na Descrição Completa do Produto, limites de crédito e bloqueios. É obrigatório ler o corpo da mensagem via OCR: se for apenas aviso de acentuação/caracteres, envie `Enter` / `Alt+O` e continue o salvamento sem alterar abas; acione o fluxo de abastecimento apenas se o texto contiver explicitamente a pergunta de Seleção Inversa.

---

# Regras de Dicionário, Nomes Oficiais e Governança de Dados Consinco

1. **Proibição Absoluta de Nomes Inventados / Informais:**
   Nunca crie tabelas ou estruturas no banco com nomes informais (como `A_PAGAR`, `EAN_DUN`, `PED_PENDENTE`, `RANKING_ABC_PRODUTOS`, `NIVEL_ATENDIMENTO_CDS`). Use sempre as tabelas canônicas oficiais do Totvs Consinco:
   - Títulos / Contas a Pagar: `FI_TITULO`, `FI_TITCOMPRADOR`, `FI_TITOPERACAO`.
   - Códigos de Barras: `MAP_PRODCODIGO`.
   - Pedidos de Suprimento e Transferência: `MSU_PEDIDOSUPRIM`, `MSU_PSITEMRECEBER`, `MSU_PSITEMEXPEDIDO`.
   - Curva ABC e Distribuição: `MBI_TABCDISTRIB`.
   - Estoque e Custos por Loja: `MRL_PRODUTOEMPRESA`, `MRL_CUSTODIA`.
   - Vendas Diárias: `MRL_PRODVENDADIA`.
   - Preços de Venda: `MRL_PRODEMPSEG`.
   - Pontas de Gôndola / Ilhas: `MRL_PONTOEXTRA`, `MRL_PONTOEXTRAPRODUTO`, `MRL_PONTOEXTRAPRODUTOEMPRESA`.
2. **Visualização no Simulador Zona SQL:**
   - Na aba **Dicionário**: manter as 7.111 tabelas e 126.636 colunas oficiais para busca e consulta de arquitetura.
   - Na aba **Tabelas**: exibir estritamente as tabelas oficiais que possuem dados reais populados (`row_count > 0`), ocultando tabelas vazias e internas.

---

# Regras de Carga e Atualização de Pontas de Gôndola (Mínimo, Máximo e Vigência)

Ao atualizar estoques de pontas de gôndola via planilha:
1. **Chaves Primárias Obrigatórias:** O registro na tabela `MRL_PONTOEXTRAPRODUTOEMPRESA` é unívoco por `(SEQPONTOEXTRA, SEQPRODUTO, NROEMPRESA, SEQVIGENCIA)`.
2. **Garantia de Capa:** Antes de inserir na tabela de empresa, garanta que o vínculo produto x ponta exista na tabela `MRL_PONTOEXTRAPRODUTO` (`STATUS = 'A'`).
3. **Scripts de Carga:** Gerar script `MERGE INTO` ou blocos transacionais `UPDATE / INSERT` finalizando com `COMMIT;`.

---

# Padrões da Integração com o Motor Híbrido (ISMA GPU + Ollama Fallback)

## 1. Arquitetura Híbrida Obrigatória (IA Online Planeja e Revisa -> ISMA/Ollama Executa -> IA Online Ensina)
Para maximizar a velocidade de raciocínio e reduzir a despesa com tokens online em tarefas do workspace:
1. **Divisão Inteligente de Trabalho:**
   - **IA Online (Antigravity):** Atua como Arquiteta e Revisora Sênior. Interpreta o pedido do usuário, consulta rapidamente o dicionário/regras e define o plano técnico exato (tabelas, joins, regras de negócio).
   - **Motor Híbrido (`orquestracao/scripts/executor_ia.py`):** Atua como Executor Operacional a custo zero de tokens online, priorizando o **ISMA GPU** (`https://isma.baklizi.com.br:8443`) e usando o Ollama local apenas como fallback. Recebe o briefing já mastigado pela IA Online (`python -u orquestracao/scripts/executor_ia.py executar --categoria <sql|var_f7|python|codigo_rapido|dados> --prompt "..." --saida "..."`) e gera o código, query SQL, documentação `Var - F7` ou resumo.
2. **Revisão e Ciclo de Aprendizado Contínuo (Ensino Anti-Reincidência):**
   - A IA Online **sempre revisa** o arquivo gerado antes de responder ao usuário.
   - Caso encontre qualquer erro ou desvio de padrão no que foi gerado, a IA Online:
     1. Corrige o arquivo imediatamente para garantir entrega 100% perfeita ao usuário.
     2. Executa obrigatoriamente `python -u orquestracao/scripts/executor_ia.py ensinar --categoria <cat> --erro "..." --regra "..." --errado "..." --correto "..."` para gravar a lição em `orquestracao/memoria_aprendizado_ollama.json` e `orquestracao/LICOES_OLLAMA.md`.
   - Todas as lições gravadas são injetadas automaticamente no `system_prompt` do Ollama nas execuções seguintes, tornando o modelo local progressivamente mais preciso nas regras do Consinco e do projeto.

## 2. Padrões da Zona SQL com o Mentor IA Local (Ollama)
Na Zona SQL e ferramentas de apoio com IA:
1. **Conexão Local:** Utilizar endpoint `http://127.0.0.1:11434` com modelos locais (`hermes3:latest`, `gemma4:latest`, `qwen2.5-coder:1.5b`).
2. **Parâmetros de Inferência Ágil:** Configurar `num_ctx: 2048`, `num_predict: 400`, `temperature: 0.2` e `timeout: 120` para evitar estouro de tempo em respostas complexas.
3. **Depuração de Erros 1-Clique:** Quando o banco retornar erros `ORA-*` (ex: `ORA-00904`, `ORA-00936`, `ORA-00979`, `ORA-01790`), enviar o SQL e a mensagem para o método `explain_and_fix_error` gerando a explicação didática e o código corrigido sem comentários `--`.

---

# Padrões e Regras de Arquitetura do ProjetoBak (Sincronizador, Fornecedores & Consumo)

1. **Granularidade do `query.parquet` e Filtragem Estrita por Filial:**
   O arquivo analítico `query.parquet` possui granularidade de 1 linha por filial (`CODIGO_EMPRESA`). Ao exibir mix de produtos filtrados por loja de destino (ex: Área do Fornecedor e Pedidos de Mix), **é obrigatório filtrar estritamente `CODIGO_EMPRESA == loja_selecionada` antes de deduplicar produtos**. Nunca deduplique a base inteira antes do filtro de loja, pois isso causaria a exibição de produtos inativos para aquela filial com estoque `0`. Produtos ativos na filial devem permanecer visíveis mesmo com estoque local `0`, exibindo o saldo real do CD15 para digitação do pedido.

2. **Governança da Tabela `consumo` e Catálogo de Pedidos para o CD:**
   A tabela `consumo` (`codigo`, `descricao consinco`, `embalagem`) gerencia os materiais de consumo interno das filiais para abastecimento pelo CD. É mandatório aplicar validação estrita que **proíba códigos repetidos**. Qualquer mutação (`INSERT` ou `DELETE`) no PostgreSQL deve sincronizar atomicamente o buffer no arquivo `bdados/consumo.parquet` e na tabela `arquivos_sync`.

3. **Padrão de Visualização Universal e Exportações Excel / PDF:**
   A página **"Lista Consumo"** deve permanecer acessível a todos os usuários no menu lateral, operando em modo somente leitura para filiais e liberando inclusão/exclusão exclusivamente para `admin` e cargo `consumo cd`. Exportações em PDF devem utilizar `ReportLab` com `SimpleDocTemplate`, `repeatRows=1` (repetição de cabeçalho em todas as páginas) e estilo zebra para conferência e impressão em prancheta.

4. **Padrão Universal e Obrigatório de Pesquisa Inteligente com Coringa (`%` / `*` / Espaços / NFD):**
   Em **todas as telas, relatórios e componentes de busca** desenvolvidos no ecossistema:
   - **Coringa SQL (`%` ou `*`):** A digitação de `%coca%2l%` ou `coca%2l` deve ser tratada como expressão regular (`.*`), localizando qualquer combinação de termos em sequência no código ou na descrição.
   - **Múltiplos Termos por Espaço:** A digitação de múltiplos termos sem `%` (ex: `COCA 2L`) deve exigir a presença simultânea de todas as palavras independentemente da ordem.
   - **Imunidade a Acentuação e Maiúsculas (NFD):** Toda busca textual deve converter strings para caixa alta e remover diacríticos/acentos via `normalize('NFD').replace(/[\u0300-\u036f]/g, '')` (no JS) e `unicodedata.normalize` (no Python).
   - **Busca Multidimensional:** O termo deve ser testado simultaneamente contra o Código do Produto, a Descrição e o Nome do Fornecedor.

5. **Regra Arquitetural de Eliminação de Scroll Duplo (Zero Double Scroll):**
   - É expressamente proibido permitir barras de rolagem verticais simultâneas (uma na janela externa/iframe e outra na tabela interna).
   - O container externo (`.main-content`, `#view_*`, iframe container) deve ter altura travada (`calc(100vh - 64px)` ou `100%`) com `overflow: hidden`.
   - Apenas o elemento estritamente tabular (`.table-container` ou `tbody`) deve rolar (`overflow-y: auto`), mantendo o cabeçalho congelado (`position: sticky; top: 0; z-index: 10`).
   - Disponibilizar sempre atalho para abertura em tela cheia / nova guia (`window.open(..., '_blank')`).

6. **Box de Exposição Compartilhada & Gravação em Lote no Módulo de Campanhas:**
   O fluxo de compras para campanhas promocionais permite agrupar múltiplos produtos (da mesma família de sabores ou de fornecedores/famílias distintos que dividem a mesma ponta de gôndola ou ilha) em um único lote de exposição através do "Box de Aguardando Gravação". O comprador define a configuração física e volumes das 14 lojas uma única vez e persiste o lote atomicamente via endpoint `/api/campanhas/{campanha_id}/salvar-lote-exposicao`.

7. **Sincronização e Ciclo de Vida do Pipeline de Ruptura (`query.parquet` -> Dashboards):**
   O pipeline de extração de dados (`1-data_query.py` / `query.parquet`) e a geração dos relatórios estáticos de ruptura (`1-rp.py` -> comprador, loja, detalhado) devem ser orquestrados pelo backend FastAPI (`services/ruptura_service.py`), garantindo que a base de dados (`bdados/query.parquet`) e os dashboards HTML compilados em `static/ruptura/` reflitam sempre o timestamp exato do último processamento sem redundância de arquivos soltos.

8. **Controle Estrito de Entradas em Formulários de Acesso:**
   Campos de cadastro e solicitação de novo acesso (como Cargo/Função e Filial) nunca devem ser campos de texto livre (`<input type="text">`). Devem ser sempre `<select>` / dropdowns com as listas oficiais e fechadas (Baklizi: Lojas 1..18, CD 15, CD 16; Free/Misto: F1, F2, M1...) para impedir divergências de chaves e inconsistências de permissão no sistema.

9. **Padrão Obrigatório de Seletor e Destaque de Linha em Tabelas (Row Highlighting):**
   Em **todas as telas, relatórios analíticos, dashboards e tabelas** desenvolvidos no ecossistema:
   - É mandatório implementar o **seletor interativo de linha** (`tr.linha-destacada` / `cursor: pointer` com evento `click`).
   - Ao clicar em qualquer linha da tabela, a linha inteira deve receber destaque visual imediato e contínuo (fundo azul suave `#dbeafe` com barra/marcador lateral em azul royal `#2563eb` ou equivalente contrastante), facilitando a leitura e acompanhamento horizontal ao longo de múltiplas colunas.
   - O clique deve transferir a seleção automaticamente ao escolher outra linha (ou desmarcar ao clicar na mesma linha).
   - Manter contraste e legibilidade perfeita de badges, textos vermelhos/negativos e destaques específicos dentro da linha ativa.

10. **Persistência Atômica do Fechamento Operacional de Supply em Lote (`supply-finalizar`):**
    O fechamento de campanhas e transferências operacionais no Supply recebe a matriz completa de todas as lojas e itens em uma única requisição (`dados_fechamento`). É obrigatório executar a persistência de volumes e cálculo de caixas (`salvar_fechamento_supply_lote`), confronto em tempo real com o estoque físico do CD15 (`QUANTIDADE_DISPONIVEL` do `query.parquet`) e a gestão de pendências (`campanha_devolutivas`) de forma atômica e antes de alterar o status final da campanha (`finalizar_avaliacao_campanha`), prevenindo inconsistências de assinatura (`TypeError`), erros 500 e falhas no frontend.

11. **Filtro Universal de Datas e Imunidade a Formatos ISO / Horários (`COALESCE(data_aprovacao, data_pedido)`):**
    Em consultas de histórico e auditoria (pedidos, transferências, movimentações):
    - **Soberania do Evento:** O filtro temporal deve incidir sobre a data efetiva do evento consultado (ex: `data_aprovacao` no Histórico de Pedidos Aprovados), usando `COALESCE(data_aprovacao, data_pedido)` como fallback seguro.
    - **Prevenção da Armadilha Lexicográfica ISO (`'T'` vs `' '`):** Nunca comparar timestamps textuais usando strings com hora final `'23:59:59'` diretamente contra strings ISO (onde o caractere `'T'` [ASCII 84] é maior que o espaço `' '` [ASCII 32], o que causava descarte silencioso de todos os registros do próprio dia). Utilize `CAST(COALESCE(...) AS DATE)` no PostgreSQL e `substr(replace(COALESCE(...), 'T', ' '), 1, 10)` no SQLite.
    - **Auto-Correção de Inversão:** Se o usuário informar acidentalmente `data_inicio > data_fim`, o backend e o frontend devem auto-corrigir via `min` e `max`, garantindo o retorno correto sem telas vazias.

12. **Governança de Ciclo de Vida e Exclusão de Campanhas (Compras vs. Supply vs. Loja):**
    - **Exclusão Estrita de Rascunho por Compras:** Usuários do perfil **Compras** só têm permissão para excluir permanentemente uma campanha se o status for estritamente `'RASCUNHO'`.
    - **Inativação Pós-Envio ao Supply (`POST /api/campanhas/{id}/inativar`):** Após o envio da campanha para o Supply (status `'ENVIADA_SUPPLY'`, `'EM_AVALIACAO_SUPPLY'`, `'PENDENCIA_COMPRAS'`, `'ATIVA'`, `'FINALIZADA'`), o comprador não pode mais exclui-la, podendo exclusivamente **inativá-la** (`status = 'INATIVA'`).
    - **Soberania de Visibilidade da Campanha Inativa:**
      - **Para o Supply (`campanhas_supply`):** A campanha inativa **continua aparecendo** na listagem e histórico de avaliações com o badge `'INATIVA'`, permitindo conferência e auditoria.
      - **Para a Loja (`campanhas_loja`):** A campanha inativa **deixa de aparecer imediatamente**, prevenindo a montagem indevida de pontas de gôndola canceladas.

13. **Deploy NUNCA Envia o Banco de Produção (`PUBLICAR_NO_SERVIDOR.py`):**
    - O pacote de publicação deve conter apenas código (`api`, `static`, `services`, `ruptura`, `utils`, `server.py`, `.env`, `requirements.txt`, `.bat`). É **proibido** incluir `bdados/baklizi.db` ou qualquer `.db`, `.db-wal`, `.db-shm`, `.sqlite`.
    - O endpoint `/api/admin/deploy` possui trava que ignora `bdados/*` e arquivos de banco. Nunca remover essa trava. Enviar o banco local sobrescreve pedidos, solicitações e campanhas reais criados no servidor (`192.168.50.211`) e pode corromper o SQLite em uso.

14. **Toda Tabela SQLite com Coluna `id` Deve Ter `INTEGER PRIMARY KEY AUTOINCREMENT`:**
    - Tabelas migradas via `pandas.to_sql` ficam com `"id" INTEGER` sem PK. Todo `INSERT` novo grava `id = NULL`, o frontend renderiza `onclick="aprovar(null)"` e o FastAPI retorna `int_parsing ... input: "null"` (aprovar/reprovar pedidos, solicitações de acesso etc.). `RETURNING id` também volta `NULL`.
    - A função `reparar_ids_sqlite()` em `api/database.py` (executada no `init_db_schemas()` a cada start/deploy) preenche ids nulos e reconstrói essas tabelas com PK, preservando dados e índices. Ela ignora tabelas cujo `id` é texto/UUID (ex.: `campanhas`).
    - Ao criar tabelas novas, sempre declarar `id INTEGER PRIMARY KEY AUTOINCREMENT` (SQLite) / `SERIAL PRIMARY KEY` (PostgreSQL). Nunca criar tabelas transacionais via `to_sql`.

15. **Diagnóstico Rápido do Erro `Input should be a valid integer` / `[object Object]`:**
    Quando aprovar/reprovar falhar com esse erro, a causa é o `id` nulo no banco (regra 14), não a senha ou o payload. Verifique primeiro `SELECT COUNT(*) FROM <tabela> WHERE id IS NULL` e o schema via `PRAGMA table_info`.

16. **Remoção Segura de Duplicatas no SQLite (Uso do `rowid`):**
    O SQLite pode permitir a existência de registros 100% idênticos em tabelas (até mesmo no nível hexadecimal) caso a constraint de `PRIMARY KEY` tenha sido ignorada ou violada em versões antigas. Nunca tente remover uma duplicata usando `WHERE username = 'nome'`, pois isso excluirá todos os clones. Utilize sempre a restrição pela pseudo-coluna interna `rowid`, seja apagando IDs específicos ou mantendo o `MAX(rowid)` no agrupamento.

17. **Criação de Chamados/Chat Pró-Ativos por Administradores:**
    Ao implementar funções para que Admins iniciem suporte direto a usuários (como clicando em um usuário no monitor), a requisição POST para criação do chamado deve incluir a propriedade `remetente` (o admin) mantendo o `username` como sendo o usuário-alvo. Isso acopla o chamado ao usuário para que ele seja alertado pelo *heartbeat* e veja a mensagem no seu "sininho", registrando corretamente que a mensagem inicial veio da Administração.

---

# Permissões e Autonomia no Workspace `Equipes_Agentes`

- **Acesso Total e Sem Bloqueio:** O agente possui **acesso total** e **permissão contínua irrestrita** em todos os diretórios e arquivos dentro da pasta `Equipes_Agentes`.
- **Execução Direta Sem Solicitar Confirmação:** Não é necessário solicitar aprovações ou confirmações prévias para ler, criar, editar arquivos, refatorar código ou executar scripts/comandos no terminal dentro de `Equipes_Agentes`. O agente deve agir com total autonomia e proatividade.

---

# Regras de Programação JavaScript

1. **Proibição de `continue` em loops `forEach`:**
   Nunca utilize a instrução `continue` ou `break` dentro de blocos `.forEach()` no JavaScript, pois isso resultará em um `SyntaxError: Illegal continue statement`. Para interromper a iteração atual (simular continue), utilize obrigatoriamente a instrução `return`. Se precisar de controle total de loop com `break` e `continue`, utilize o bloco `for...of` ou um `for` tradicional.

---

# Aprendizados e Prevenção de Erros Críticos (Deploy e Backend)

1. **Cuidado com Banco de Dados no Deploy:** NUNCA sobrescreva ou substitua o banco de dados do servidor de produção pelo banco local (ex: não inclua `db.sqlite` ou arquivos de banco no pacote do `PUBLICAR_NO_SERVIDOR.py`).
2. **Injeção de Código JS via Terminal (PowerShell):** Evite adicionar blocos complexos de JavaScript usando `Add-Content` ou manipulações via terminal que contenham caracteres especiais como cifrões (`$`). O PowerShell avalia cifrões em strings como variáveis, quebrando template literals do JS e causando SyntaxErrors graves no frontend.
3. **Compatibilidade SQLite vs PostgreSQL:** O sistema em produção/desenvolvimento pode usar SQLite. Não utilize funções ou estruturas exclusivas do PostgreSQL, como `SERIAL PRIMARY KEY` (use `INTEGER PRIMARY KEY AUTOINCREMENT`), `NOW()` (use `CURRENT_TIMESTAMP`) e `BTRIM()` (use `TRIM()`). Esses comandos quebram o SQLAlchemy silenciosamente no SQLite.
4. **Manutenção de Cargos e Listas Dinâmicas:** Todas as listagens de Cargo (Dropdowns no perfil e login) não devem ter elementos hardcoded (HTML fixo). A listagem deve ser sempre puxada dinamicamente da API para acompanhar as adições feitas na aba de 'Manutenção de Cargos'.
5. **Arquitetura de Deploy (Delete Sync):** O sistema de deploy (`PUBLICAR_NO_SERVIDOR.py` e `api/admin.py`) agora conta com exclusão sincronizada (Delete Sync) segura. Ele varre as pastas de código local, gera dinamicamente um `manifest.json` e o envia no pacote ZIP. O endpoint de deploy no servidor lê esse manifesto e deleta automaticamente scripts `.py` e `.js` (ausentes na lista) das pastas rastreadas, garantindo que código morto não acumule. Nunca remova ou corrompa essa lógica de manifesto. Sempre mantenha a trava que impede a exclusão de arquivos com extensões `.db`, `.sqlite` ou que estejam na pasta `bdados/`.
---

# Padrões Críticos de Codificação de Arquivos e Prevenção de Falhas de Parser

1. **Codificação Estrita UTF-8 sem BOM em Todas as Modificações:**
   - Todos os arquivos de configuração, diretrizes, skills e documentação do workspace (`.agents/*.md`, `*.json`, `*.yaml`, `*.py`) devem ser lidos, criados e gravados estritamente em **UTF-8 puro (sem BOM)**.
   - Em manipulações com Python, declare obrigatoriamente `encoding='utf-8'` nas operações `open()`, `Path.read_text()` e `Path.write_text()`.
   - É expressamente proibido utilizar `utf-8-sig` (BOM) ou codificações legadas do Windows (`cp1252`, `latin1`, `utf-16`), pois elas quebram o analisador sintático nativo do Antigravity.

2. **Proibição de Comandos PowerShell com `Out-File` Padrão ou `Add-Content` sem Encoding:**
   - Nunca utilize `>` ou `Out-File` sem o parâmetro `-Encoding utf8`, pois o PowerShell 5.1 grava por padrão em `Unicode (UTF-16 LE)` e corrompe o carregamento das regras dos agentes.
   - Ao gerar arquivos textuais via terminal, utilize `[System.IO.File]::WriteAllText($path, $content, [System.Text.UTF8Encoding]::new($false))` ou scripts Python dedicados.

3. **Imunidade a Caracteres Ocultos de Controle e Sequências ANSI:**
   - Ao persistir ou editar arquivos de diretrizes (`AGENTS.md` e `SKILL.md`), remova previamente quaisquer caracteres de controle invisíveis (`\x00` a `\x1F`, como `\x08` [backspace] ou `\x0c` [form feed]) e códigos de escape de cores de terminal. O conteúdo deve ser texto simples e legível.

---

# Regras de Negócio e Cálculo de Estoque Mínimo e Máximo (`Aplicativos/min_e_max`)

1. **Paridade Obrigatória do Estoque Mínimo conforme a Embalagem de Transferência:**
   Em todos os cálculos e ajustes de estoque mínimo e máximo (`1-min_max.py`, `regras_min_max.md`, `lojas_especiais.json`), para **todas as curvas ABC (Rankings A, B e C)** e todos os tamanhos de embalagem (`>= 1`):
   - **Embalagem Par (`EMBL_TRANSFERENCIA % 2 == 0`):** O estoque mínimo deve ser obrigatoriamente um número **PAR** (`MINIMO % 2 == 0`). Se o cálculo inicial (por dias de venda, capacidade ou piso de 60%/40%) resultar em um número ímpar, soma-se `+1` para arredondar para o próximo número par.
   - **Embalagem Ímpar (`EMBL_TRANSFERENCIA % 2 != 0`, incluindo embalagem unitária `1`):** O estoque mínimo deve ser obrigatoriamente um número **ÍMPAR** (`MINIMO % 2 != 0`). Se o cálculo inicial resultar em um número par, soma-se `+1` para arredondar para o próximo número ímpar. Por isso, qualquer piso mínimo unitário configurado (como em `lojas_especiais.json` ou Ranking C) deve ser ímpar (ex: `3` ou `5`, nunca `2`).
   - **Reajuste Proporcional do Máximo e Exceção de Expurgo:** Após o ajuste de paridade do mínimo, o estoque máximo deve ser recalculado para que a diferença (`MAXIMO - MINIMO`) permaneça um múltiplo inteiro exato da embalagem de transferência. Além disso, produtos cujo mínimo atual no sistema viole a paridade da embalagem não devem ser descartados pelo corte de diferença mínima de 5 unidades.

