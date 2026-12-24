# Consinco — Auditoria de produtividade e grupos de usuários

Este documento consolida as descobertas validadas para identificar os grupos exibidos no Cadastro de Usuário Web e apurar atividades de cadastro, manutenção e alteração de preços no Oracle.

## 1. Grupos e setores no Cadastro de Usuário Web

`GE_USUARIOGRUPO` e `GE_USUARIOPERFIL` podem retornar vazios mesmo quando o usuário tem grupos configurados pela TI. Para reproduzir os grupos exibidos na tela Web, use a view oficial `CONSINCO.GEV_RELUSUGRUPOPERM`: `SEQUSUARIO` identifica o usuário e `PERMGRUPO` contém o grupo, por exemplo `supply` ou `cd_operacao`.

Aplique `SELECT DISTINCT` ao par `(SEQUSUARIO, PERMGRUPO)` **antes** do `LISTAGG`, para que cada grupo apareça uma única vez por usuário.

```sql
WITH grupos_distintos AS (
    SELECT DISTINCT SEQUSUARIO, PERMGRUPO
    FROM CONSINCO.GEV_RELUSUGRUPOPERM
)
SELECT
    SEQUSUARIO,
    LISTAGG(PERMGRUPO, ', ') WITHIN GROUP (ORDER BY PERMGRUPO) AS GRUPOS
FROM grupos_distintos
GROUP BY SEQUSUARIO;
```

## 2. Histórico de alterações de preço

Use `MAD_PRODLOGPRECO` como fonte do histórico. `USUALTERACAO` identifica o usuário, `DTAHORALTERACAO` registra a data e a hora, e `TIPOALTPRECO` distingue preço normal (`'N'`) de promocional (`'P'`).

Aplique `INDGERAPRECO != 'I'` e mantenha apenas registros aprovados (`APROVADOREPROVADO = 'A'`) ou sem valor nesse campo (`APROVADOREPROVADO IS NULL`). Em Oracle, `INDGERAPRECO != 'I'` também exclui registros em que `INDGERAPRECO` é `NULL`.

O exemplo conta produtos distintos por usuário e tipo de preço no período. Repetições do mesmo produto dentro desse recorte não aumentam a contagem.

```sql
SELECT
    p.USUALTERACAO,
    p.TIPOALTPRECO,
    COUNT(DISTINCT p.SEQPRODUTO) AS QTD_PRODUTOS
FROM CONSINCO.MAD_PRODLOGPRECO p
WHERE p.DTAHORALTERACAO >= :DT1
  AND p.DTAHORALTERACAO <  :DT2 + 1
  AND p.TIPOALTPRECO IN ('N', 'P')
  AND p.INDGERAPRECO != 'I'
  AND (p.APROVADOREPROVADO = 'A' OR p.APROVADOREPROVADO IS NULL)
GROUP BY p.USUALTERACAO, p.TIPOALTPRECO;
```

Se o indicador precisar de produtos únicos independentemente do tipo de preço, calcule o `COUNT(DISTINCT SEQPRODUTO)` sem agrupar por `TIPOALTPRECO`. Somar normal e promocional pode contar o mesmo produto duas vezes.

## 3. Campos de auditoria de cadastros e manutenção

| Tabela | Atividade | Usuário | Data/hora |
|---|---|---|---|
| `MAP_PRODUTO` | Inclusão de produto | `USUARIOINCLUSAO` | `DTAHORINCLUSAO` |
| `MAP_PRODUTO` | Alteração de produto | `USUARIOALTERACAO` | `DTAHORALTERACAO` |
| `MAP_FAMILIA` | Inclusão de família | `USUARIOINCLUSAO` | `DTAHORINCLUSAO` |
| `GE_PESSOA` | Inclusão de pessoa | `USUINCLUSAO` | `DTAINCLUSAO` |
| `GE_PESSOA` | Alteração de pessoa | `USUALTERACAO` | `DTAALTERACAO` |

## 4. Prevenção de multiplicação por empresa e dupla contagem

Em `MRL_PRODUTOEMPRESA`, use `COUNT(DISTINCT SEQPRODUTO)` em vez de `COUNT(*)` para medir **produtos**, não linhas por empresa. Se a mesma manutenção gerar uma linha por loja em 26 lojas, `COUNT(*)` retornará 26; a contagem de produtos distintos retornará 1.

No totalizador de atividades, aplique a regra abaixo às métricas já agregadas no mesmo recorte do relatório, por exemplo, por usuário no período:

```sql
GREATEST(
    NVL(QTD_PROD_DISTINTOS_EMP, 0),
    NVL(QTD_PROD_ALTERADOS, 0)
)
```

`QTD_PROD_DISTINTOS_EMP` vem de `MRL_PRODUTOEMPRESA`; `QTD_PROD_ALTERADOS` vem de `MAP_PRODUTO`. As duas tabelas costumam ser atualizadas na mesma manutenção, por isso o totalizador usa a maior das duas contagens em vez de somá-las. Essa é uma regra do indicador, não uma deduplicação exata: se as fontes tiverem produtos diferentes, o resultado não representa a união dos conjuntos.

## 5. Desempenho das consultas Oracle

- **Datas:** não use `TRUNC(coluna) BETWEEN :DT1 AND :DT2`. Para parâmetros `DATE` sem componente de hora, use `coluna >= :DT1 AND coluna < :DT2 + 1`. O limite superior exclusivo inclui todo o último dia sem aplicar função à coluna.
- **Junções:** não use `UPPER(TRIM(coluna))` no `JOIN` de tabelas grandes. Compare a coluna de auditoria diretamente com `CODUSUARIO_ORIG` da CTE `USUARIOS_ALVO`. Por exemplo, para `MAD_PRODLOGPRECO` com o alias `p`:

  ```sql
  JOIN USUARIOS_ALVO u
    ON p.USUALTERACAO = u.CODUSUARIO_ORIG
  ```

Manter as colunas sem funções nos filtros e nas junções permite ao otimizador considerar índices sobre essas colunas. Confirme o acesso escolhido no plano de execução.

## Checklist de validação

- Compare os grupos da view com a tela Web para um usuário com grupos conhecidos; confirme que não há repetição no `LISTAGG`.
- No histórico de preços, confira a separação entre normal e promocional, os filtros de geração e aprovação e a contagem distinta por produto.
- Teste os limites do período: o início de `:DT1` deve entrar e o início do dia seguinte a `:DT2` deve ficar de fora.
- Confirme que um produto replicado em várias empresas conta uma vez em `MRL_PRODUTOEMPRESA` e que a mesma manutenção registrada nas duas fontes não tem suas contagens somadas no totalizador.