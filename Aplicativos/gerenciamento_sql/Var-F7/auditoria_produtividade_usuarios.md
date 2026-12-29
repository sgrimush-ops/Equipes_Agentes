# Auditoria de Produtividade de Usuários — Var - F7

## 1. Cadastrar as variáveis

Na tela **Consulta Criação** do ERP TOTVS Consinco, abra o cadastro da consulta **Auditoria de Produtividade de Usuários** e acesse **Var - F7**. Cadastre as três variáveis abaixo.

| Variável | Descrição | Tipo | Preenchimento |
|---|---|---|---|
| `:DT1` | Data Inicial | Data | Informe a data de início do período de auditoria. |
| `:DT2` | Data Final | Data | Informe a data de fim do período de auditoria. |
| `:LT1` | Logins dos usuários | Literal | Informe os logins separados por vírgula ou digite `TODOS` para consultar sem filtrar por login. |
| `:LT2` | Grupos / Funções | Literal | Informe os grupos separados por vírgula (aceita `%`, ex: `comer%, receb%`) ou `TODOS` para não filtrar. |

**Exemplo de preenchimento de `:LT1`:** `alsoares,raquines,diovf,lusena,anvieira`
**Exemplo de preenchimento de `:LT2`:** `comer%, receb%` ou `supply`

Não cadastre variáveis `LSx`. O filtro de usuários é preenchido diretamente em `:LT1`, sem SQL de lista de seleção.

## 2. Salvar e validar o cadastro

1. Salve as três variáveis no **Var - F7**.
2. Execute a consulta com um período conhecido, usando uma data inicial igual ou anterior à data final.
3. Preencha `:LT1` com um ou mais logins conhecidos e confirme que o resultado não inclui usuários fora da lista.
4. Repita a execução com `TODOS` no mesmo período e confirme que a consulta não restringe o resultado aos logins do teste anterior.

## 3. Pilares da consulta

| Pilar | Fonte | Critério |
|---|---|---|
| Grupos/Setores | `CONSINCO.GEV_RELUSUGRUPOPERM` | Vínculos dos usuários a grupos/setores. |
| Pedidos de Compra | `MSU_PEDIDOSUPRIM` e `MSU_PSITEMRECEBER` | Pedidos de compra e respectivos itens a receber. |
| Acordos Comerciais | `MSU_ACORDOPROMOC` | Acordos comerciais. |
| Manutenção Produto/Empresa | `MRL_PRODUTOEMPRESA` | Contagem de produtos distintos. |
| Preço Normal | `MAD_PRODLOGPRECO` | Contagem de produtos distintos com registro de preço normal. |
| Preço Promocional | `MAD_PRODLOGPRECO` | Contagem de produtos distintos com registro de preço promocional. |
| Cadastro de Produtos | `MAP_PRODUTO` | Registros de cadastro de produtos. |
| Cadastro de Famílias | `MAP_FAMILIA` | Registros de cadastro de famílias. |
| Cadastro de Pessoas | `GE_PESSOA` | Registros de cadastro de pessoas. |

### Regra do totalizador

Para evitar somar duas vezes os indicadores de produto, o totalizador usa `GREATEST` entre as contagens de **Manutenção Produto/Empresa** (`MRL_PRODUTOEMPRESA`) e **Cadastro de Produtos** (`MAP_PRODUTO`). Apenas o maior dos dois valores entra no total, em vez da soma. Na validação, confira esse comportamento em um resultado em que as duas contagens sejam diferentes e maiores que zero.

## Query Vinculada

- Arquivo SQL: Aplicativos/gerenciamento_sql/querys/auditoria_produtividade_usuarios.sql