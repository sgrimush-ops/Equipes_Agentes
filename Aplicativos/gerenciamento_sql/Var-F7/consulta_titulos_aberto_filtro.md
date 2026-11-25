# Documentação de Variáveis da Tela Consulta Criacao (Var - F7) - Titulos em Aberto Contas a Receber com Filtros

## Objetivo
O objetivo desta consulta é fornecer um relatório de titulos em aberto de contas a receber, com filtros por data, fornecedor, tipo/especie e rede.

## Query Vinculada
- Arquivo SQL: `Aplicativos/gerenciamento_sql/querys/consulta_titulos_aberto_filtro.sql`

## Variáveis para cadastrar em Var - F7
| Variável | Tipo | Descrição | Valor Padrão | Instrução ao Usuário |
|---|---|---|---|---|
| `DT1` | Data | Data Inicial Programada | - | Informe a data inicial de vencimento/programação (`DTAPROGRAMADA`) |
| `DT2` | Data | Data Final Programada | - | Informe a data final de vencimento/programação (`DTAPROGRAMADA`) |
| `NR1` | Numérico | Código Fornecedor | `0` | Informe o código do fornecedor/pessoa (`SEQPESSOA`) ou `0` para todos |
| `LT1` | Literal | Tipos / Espécies | `DEVREC` | Informe os tipos separados por vírgula (ex: `DEVREC,ACRCOM`) ou `TODOS` |
| `LS1` | Lista | Rede do Fornecedor | ` TODAS AS REDES` | Selecione a Rede (`GE_REDE`) ou mantenha ` TODAS AS REDES` |
| `LS2` | Lista | Comprador | `0 - TODOS` | Selecione o Comprador (`MAX_COMPRADOR`) ou mantenha `0 - TODOS` |

## SQL da Lista LS1 (max 145 caracteres)
```sql
SELECT ' TODAS AS REDES' FROM DUAL UNION ALL SELECT DESCRICAO FROM GE_REDE
```

## SQL da Lista LS2 (max 145 caracteres)
```sql
SELECT '0 - TODOS' FROM DUAL UNION ALL SELECT SEQCOMPRADOR || ' - ' || COMPRADOR FROM MAX_COMPRADOR
```

## Passo a Passo Operacional na Tela Consulta Criacao

1. Acesse a tela Consulta Criacao.
2. Clique em "Var - F7" para abrir o gerador de variáveis.
3. Preencha as variáveis conforme necessário:
   - DT1: Informe a data inicial de vencimento/programação.
   - DT2: Informe a data final de vencimento/programação.
   - NR1: Informe o código do fornecedor/pessoa ou mantenha 0 para todos.
   - LT1: Informe os tipos/especies separados por vírgula ou mantenha TODOS.
   - LS1: Selecione a rede desejada ou mantenha TODAS AS REDES.
   - LS2: Selecione o comprador desejado ou mantenha `0 - TODOS`.
4. Feche o gerador de variáveis e clique em "Executar" na tela Consulta Criacao.
5. Aguarde o processamento da consulta e visualize o relatório de titulos em aberto de contas a receber com os filtros definidos.