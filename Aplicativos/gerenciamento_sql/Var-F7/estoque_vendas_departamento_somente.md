# Var-F7 — Estoque e vendas por departamento

## Objetivo da consulta

Apurar, por departamento, o estoque financeiro nas medidas **Bruto**, **Líquido** e **Outros** (`ESTQTROCA + ESTQOUTRO`, tudo que não é loja + depósito), com a seguinte separação:

| Agrupamento | Critério |
|---|---|
| Lojas | `NROEMPRESA NOT IN (15, 16)` |
| CD15 | `NROEMPRESA = 15` |
| CD16 | `NROEMPRESA = 16` |
| Total Lojas + CDs | Consolidação de Lojas, CD15 e CD16 |

A consulta apresenta também as vendas do período anterior informado (`:DT1` a `:DT2`) e as vendas do período comparativo informado (`:DT3` a `:DT4`), por departamento.

## Variáveis

| Código no Var-F7 | Referência no SQL | Descrição | Tipo | Obrigatória | Exemplo |
|---|---|---|---|---|---|
| `DT1` | `:DT1` | Data Inicial Anterior | Data | Sim | `12/11/2026` |
| `DT2` | `:DT2` | Data Final Anterior | Data | Sim | `12/11/2026` |
| `DT3` | `:DT3` | Data Inicial Comparativa | Data | Sim | `12/12/2026` |
| `DT4` | `:DT4` | Data Final Comparativa | Data | Sim | `12/12/2026` |

Não há listas de seleção (`LSx`) para cadastrar.

## Cadastro no Var-F7

1. Na tela **Consulta Criação**, abra a consulta e pressione **F7 (Var)**.
2. Cadastre `DT1` (**Data Inicial Anterior**), `DT2` (**Data Final Anterior**), `DT3` (**Data Inicial Comparativa**) e `DT4` (**Data Final Comparativa**), todas com o tipo **Data** e marcadas como **obrigatórias**.
3. Salve o cadastro e teste a consulta com as datas do exemplo. Confira se as quatro datas são solicitadas e se o resultado separa, por departamento, as vendas do período anterior (`:DT1` a `:DT2`) e do período comparativo (`:DT3` a `:DT4`).

## Query Vinculada

- Arquivo SQL: `estoque_vendas_departamento_somente.sql`