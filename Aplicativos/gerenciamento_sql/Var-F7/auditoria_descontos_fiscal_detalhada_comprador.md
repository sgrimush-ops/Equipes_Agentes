# Var-F7 - auditoria_descontos_fiscal_detalhada_comprador

## Query vinculada
- Arquivo SQL: `Aplicativos/gerenciamento_sql/querys/auditoria_descontos_fiscal_detalhada_comprador.sql`

## Objetivo
Auditoria detalhada de descontos manuais no PDV autorizados por Fiscal de Caixa (`CONSINCOMONITOR.TB_LOGSEGURANCAPDV` cruzado com `CONSINCO.MFL_CUPOMFISCAL`), com filtragem pré-execução por Período (`DT1`, `DT2`), Lojas (`LT1`), Comprador (`LS1`) e Código do Produto (`NR1`), exibindo a coluna `COMPRADOR`.

## Variáveis para cadastrar em Var - F7

### DT1
- Tipo: Data
- Descrição: Data Inicial
- Instrução p/ o usuário: Informe a data inicial de emissão do log/cupom no PDV.

### DT2
- Tipo: Data
- Descrição: Data Final
- Instrução p/ o usuário: Informe a data final de emissão do log/cupom no PDV.

### LT1
- Tipo: Literal
- Descrição: Lojas (ou 0 para Todas)
- Valor padrão: `0`
- Instrução p/ o usuário: Informe os códigos das lojas separados por vírgula (ex: `1,3,15`) ou `0` / `TODOS` para todas.

### LS1
- Tipo: Lista
- Descrição: Comprador
- Tipo de retorno: Literal
- Valor padrão: `0 - TODOS`
- Instrução p/ o usuário: Selecione o comprador no formato `Código - Apelido` ou `0 - TODOS`.

### NR1
- Tipo: Numérico
- Descrição: Código do Produto (ou 0 para Todos)
- Valor padrão: `0`
- Instrução p/ o usuário: Informe o código do produto (`SEQPRODUTO`) ou `0` para considerar todos.

## SQL da lista LS1 (Comprador)
Cole esta SQL dentro do quadro da variável `LS1` na tela `Var - F7` (111 caracteres, dentro do limite de 145 caracteres do Consinco):

```sql
SELECT '0 - TODOS' FROM DUAL UNION SELECT TO_CHAR(SEQCOMPRADOR)||' - '||NVL(APELIDO,COMPRADOR) FROM MAX_COMPRADOR
```

## Passo a passo operacional
1. Abrir a tela **Consulta Criação** no Totvs Consinco.
2. Colar o SQL de `auditoria_descontos_fiscal_detalhada_comprador.sql`.
3. Clicar em **Var - F7** para cadastrar as variáveis.
4. Cadastrar `DT1` e `DT2` na aba **Data**.
5. Cadastrar `LT1` na aba **Literal** com valor padrão `0`.
6. Cadastrar `LS1` na aba **Lista** com retorno **Literal**, valor padrão `0 - TODOS` e colando a SQL da lista acima.
7. Cadastrar `NR1` na aba **Numérico** com valor padrão `0`.
8. Salvar as variáveis e executar com **Run (F8)**.
