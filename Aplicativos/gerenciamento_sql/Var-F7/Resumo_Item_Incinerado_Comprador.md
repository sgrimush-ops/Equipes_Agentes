# Var-F7 - Resumo_Item_Incinerado_Comprador

- Arquivo SQL: `Aplicativos/gerenciamento_sql/querys/Resumo_Item_Incinerado_Comprador.sql`

## Objetivo
Listar os produtos com notas fiscais de saída para incineração (`CGO 821 e 831`) no período informado, com seleção dinâmica de comprador via `LS1` (ou todos os compradores).

## Variáveis para cadastrar em Var - F7

### DT1
- Tipo: Data
- Descrição: Data Inicial
- Valor padrão: Primeiro dia do mês atual (ou desejado)
- Instrução p/ o usuário: Informe a data inicial de emissão das notas de incineração.

### DT2
- Tipo: Data
- Descrição: Data Final
- Valor padrão: Data atual (ou último dia do mês)
- Instrução p/ o usuário: Informe a data final de emissão das notas de incineração.

### LS1
- Tipo: Lista (Retorno: Literal)
- Descrição: Comprador
- Valor padrão: `0 - TODOS`
- Instrução p/ o usuário: Selecione o comprador desejado ou deixe `0 - TODOS` para listar todos.

## SQL da lista LS1 (Comprador - 130 caracteres)
Cole esta SQL em uma única linha dentro do quadro da variável `LS1` na tela `Var - F7`:

```sql
SELECT '0 - TODOS' FROM DUAL UNION SELECT C.SEQCOMPRADOR||' - '||C.COMPRADOR FROM MAX_COMPRADOR C WHERE C.SEQCOMPRADOR IS NOT NULL
```

## Passo a passo operacional
1. Abrir a tela **Consulta Criação** no Totvs Consinco.
2. Colar ou carregar o SQL de `Resumo_Item_Incinerado_Comprador.sql`.
3. Clicar em **Var - F7** para cadastrar as variáveis.
4. Cadastrar `DT1` e `DT2` na aba **Data**.
5. Cadastrar `LS1` na aba **Lista** com retorno **Literal**, colando a SQL de Comprador acima (130 caracteres, dentro do limite de 145 caracteres do Consinco).
6. Salvar as configurações e executar com **Run (F8)**.
