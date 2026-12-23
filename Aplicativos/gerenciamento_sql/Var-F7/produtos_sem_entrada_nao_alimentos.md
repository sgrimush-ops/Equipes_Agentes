# Procedimento Var - F7: Produtos Sem Entrada — Departamento Não Alimentos (`produtos_sem_entrada_nao_alimentos.sql`)

## Objetivo
Listar produtos ativos (`STATUSCOMPRA = 'A'`, `FINALIDADEFAMILIA = 'R'`) do departamento **NÃO ALIMENTO** (`MAP_CATEGORIA` nível 1) que **não tiveram nota fiscal de entrada** (`MLF_NOTAFISCAL` com `TIPNOTAFISCAL = 'E'` e `STATUSNF != 'C'`) nas lojas (`1..8, 11..14, 17, 18`) ou nos CDs (`15, 16`) desde a entrada do sistema em `01/01/2026`.

## Variáveis para Cadastrar em `Var - F7`
Esta consulta **não utiliza variáveis em `Var - F7`** (execução direta).

## Parâmetros Fixos no SQL
- **Data inicial de corte:** Sem nota fiscal de entrada (`MLF_NOTAFISCAL` + `MLF_NFITEM`, `TIPNOTAFISCAL = 'E'`, `STATUSNF != 'C'`) a partir de `01/01/2026` em nenhuma loja ou CD, e com **`DIAS_SEM_ENTRADA >= 300`** (baseado em `DTAULTMOVENTRADA`).
- **Granularidade:** 1 linha por produto (consolidado na rede, sem repetir por loja).
- **Expurgo de cadastros novos:** Remove produtos cadastrados nos últimos 3 meses (`TRUNC(P.DTAHORINCLUSAO) < ADD_MONTHS(TRUNC(SYSDATE), -3)`).
- **Filtro global na rede:** Se o item teve entrada em qualquer loja ou CD (`1..8, 11..18`), ele é removido de todas as lojas/CDs.
- **Escopo de empresas:** Lojas `1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 17, 18` e CDs `15, 16`.
- **Departamento:** `NAO ALIMENTO` / `NAO ALIMENTOS` (`MAP_CATEGORIA` nível 1).

## Passo a Passo Operacional (Tela Consulta Criação)
1. Cole o conteúdo de `Aplicativos/gerenciamento_sql/querys/produtos_sem_entrada_nao_alimentos.sql` na área de SQL da Consulta Criação.
2. Caso tenha cadastrado anteriormente `DT1` e `DT2` em **Var - F7**, remova-as.
3. Salve e clique em **Run** diretamente.
