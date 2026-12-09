# Consulta Criação: Produtos Exclusivos Loja (Sem CD)

## 1. Objetivo da consulta
Identificar produtos ativos que entraram (foram comprados e recebidos) diretamente nas lojas (CGO 1) dentro do período parametrizado (`:NR1` dias) e que **nunca** tiveram entrada em um CD no mesmo período, caracterizando-os como produtos exclusivos das lojas (abastecimento direto). A finalidade é analisar o que pode/deve ser mudado no fluxo de abastecimento e pedidos, permitindo o expurgo dinâmico de departamentos e a visualização da última loja de recebimento.

## 2. SQL Principal
```sql
SELECT * FROM (
    WITH ENTRADAS_LOJA AS (
        SELECT /*+ MATERIALIZE */
            B.SEQPRODUTO,
            MAX(A.NROEMPRESA) KEEP (DENSE_RANK LAST ORDER BY A.DTAENTRADA, A.SEQAUXNOTAFISCAL) AS ULTIMA_LOJA_RECEBEU,
            MAX(A.DTAENTRADA) KEEP (DENSE_RANK LAST ORDER BY A.DTAENTRADA, A.SEQAUXNOTAFISCAL) AS DTA_ULTIMO_RECEBIMENTO,
            MAX(A.SEQPESSOA) KEEP (DENSE_RANK LAST ORDER BY A.DTAENTRADA, A.SEQAUXNOTAFISCAL) AS COD_FORNECEDOR,
            MAX(A.NUMERONF) KEEP (DENSE_RANK LAST ORDER BY A.DTAENTRADA, A.SEQAUXNOTAFISCAL) AS NRO_ULTIMA_NF
        FROM MLF_NOTAFISCAL A
        INNER JOIN MLF_NFITEM B ON A.SEQAUXNOTAFISCAL = B.SEQAUXNOTAFISCAL
        WHERE A.DTAENTRADA >= TRUNC(SYSDATE) - NVL(:NR1, 180)
          AND A.CODGERALOPER = 1
          AND A.STATUSNF != 'C'
          AND A.NROEMPRESA IN (1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 17, 18)
          AND (
              NVL(TRIM(:LT3), '0') IN ('0', 'TODAS', '')
              OR INSTR(',' || UPPER(REPLACE(TRIM(:LT3), ' ', '')) || ',', ',' || TO_CHAR(A.NROEMPRESA) || ',') > 0
          )
        GROUP BY B.SEQPRODUTO
    ),
    ENTRADAS_CD AS (
        SELECT /*+ MATERIALIZE */ DISTINCT B.SEQPRODUTO
        FROM MLF_NOTAFISCAL A
        INNER JOIN MLF_NFITEM B ON A.SEQAUXNOTAFISCAL = B.SEQAUXNOTAFISCAL
        WHERE A.DTAENTRADA >= TRUNC(SYSDATE) - NVL(:NR1, 180)
          AND A.CODGERALOPER = 1
          AND A.STATUSNF != 'C'
          AND A.NROEMPRESA NOT IN (1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 17, 18)
    ),
    PEND_COMPRA_CD AS (
        SELECT /*+ MATERIALIZE */
            X.SEQPRODUTO,
            SUM(NVL(X.QTDSOLICITADA, 0) - NVL(X.QTDRECCANC, 0)) AS QTD_PEND_PEDIDO_CD
        FROM MAXV_MSUPEDIDOSUPRIMREC X
        WHERE X.TIPPEDIDOSUPRIM = 'C'
          AND NVL(X.QTDSOLICITADA, 0) > NVL(X.QTDRECCANC, 0)
          AND X.NROEMPRESA NOT IN (1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 17, 18)
        GROUP BY X.SEQPRODUTO
    )
    SELECT DISTINCT
        P.SEQPRODUTO AS COD_PRODUTO,
        P.DESCCOMPLETA AS DESC_PRODUTO,
        TO_CHAR(TRUNC(P.DTAHORINCLUSAO), 'DD/MM/YYYY') AS DATA_CADASTRO_PRODUTO,
        C.CATEGORIA AS DEPARTAMENTO,
        COMP.COMPRADOR AS COMPRADOR,
        EL.COD_FORNECEDOR AS COD_FORNECEDOR,
        GP.NOMERAZAO AS FORNECEDOR,
        FD.FORMAABASTECIMENTO AS FORMA_ABASTECIMENTO,
        EL.ULTIMA_LOJA_RECEBEU AS ULTIMA_LOJA_RECEBEU,
        EL.NRO_ULTIMA_NF AS NRO_ULTIMA_NF,
        TO_CHAR(EL.DTA_ULTIMO_RECEBIMENTO, 'DD/MM/YYYY') AS DATA_ULTIMO_RECEBIMENTO,
        NVL(EST_CD.ESTOQUE_CD, 0) AS ESTOQUE_CD,
        NVL(PCD.QTD_PEND_PEDIDO_CD, 0) AS QTD_PEND_PEDIDO_CD,
        CASE WHEN NVL(PCD.QTD_PEND_PEDIDO_CD, 0) > 0 THEN 'SIM' ELSE 'NAO' END AS TEM_PEDIDO_PEND_CD
    FROM MAP_PRODUTO P
    INNER JOIN MAP_FAMILIA F ON P.SEQFAMILIA = F.SEQFAMILIA
    INNER JOIN ENTRADAS_LOJA EL ON P.SEQPRODUTO = EL.SEQPRODUTO
    LEFT JOIN GE_PESSOA GP ON EL.COD_FORNECEDOR = GP.SEQPESSOA
    LEFT JOIN ENTRADAS_CD ECD ON P.SEQPRODUTO = ECD.SEQPRODUTO
    LEFT JOIN PEND_COMPRA_CD PCD ON P.SEQPRODUTO = PCD.SEQPRODUTO
    LEFT JOIN (
        SELECT FDC.SEQFAMILIA, C.CATEGORIA
        FROM MAP_FAMDIVCATEG FDC
        INNER JOIN MAP_CATEGORIA C ON FDC.SEQCATEGORIA = C.SEQCATEGORIA AND C.NRODIVISAO = 1
        WHERE FDC.NRODIVISAO = 1 AND FDC.STATUS = 'A' AND C.TIPCATEGORIA = 'M' AND C.NIVELHIERARQUIA = 1
        GROUP BY FDC.SEQFAMILIA, C.CATEGORIA
    ) C ON C.SEQFAMILIA = F.SEQFAMILIA
    LEFT JOIN MAP_FAMDIVISAO FD ON F.SEQFAMILIA = FD.SEQFAMILIA AND FD.NRODIVISAO = 1
    LEFT JOIN MAX_COMPRADOR COMP ON FD.SEQCOMPRADOR = COMP.SEQCOMPRADOR
    LEFT JOIN (
        SELECT 
            SEQPRODUTO,
            SUM(NVL(ESTQLOJA, 0) + NVL(ESTQDEPOSITO, 0) - NVL(QTDRESERVADAVDA, 0) - NVL(QTDRESERVADARECEB, 0) - NVL(QTDRESERVADAFIXA, 0)) AS ESTOQUE_CD
        FROM MRL_PRODUTOEMPRESA
        WHERE NROEMPRESA NOT IN (1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 17, 18)
        GROUP BY SEQPRODUTO
    ) EST_CD ON P.SEQPRODUTO = EST_CD.SEQPRODUTO
    WHERE ECD.SEQPRODUTO IS NULL
      AND (:LS2 = '0 - TODOS' OR NVL(FD.SEQCOMPRADOR, 0) = TO_NUMBER(SUBSTR(:LS2, 1, INSTR(:LS2, ' - ') - 1)))
      AND EXISTS (
          SELECT 1 
          FROM MRL_PRODUTOEMPRESA PE
          WHERE PE.SEQPRODUTO = P.SEQPRODUTO
            AND PE.STATUSCOMPRA = 'A'
            AND PE.NROEMPRESA IN (1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 17, 18)
            AND (
                NVL(TRIM(:LT3), '0') IN ('0', 'TODAS', '')
                OR INSTR(',' || UPPER(REPLACE(TRIM(:LT3), ' ', '')) || ',', ',' || TO_CHAR(PE.NROEMPRESA) || ',') > 0
            )
      )
      AND INSTR(UPPER(NVL(:LT1, 'L,M,C,I')), UPPER(FD.FORMAABASTECIMENTO)) > 0
      AND (
          NVL(TRIM(:LT2), '0') IN ('0', 'NENHUM', '')
          OR NOT REGEXP_LIKE(
              REPLACE(TRANSLATE(UPPER(NVL(C.CATEGORIA, ' ')), 'ÁÉÍÓÚÀÈÌÒÙÃÕÂÊÎÔÛÇ', 'AEIOUAEIOUAOAEIOUC'), ' ', ''),
              REPLACE(REPLACE(TRANSLATE(UPPER(TRIM(:LT2)), 'ÁÉÍÓÚÀÈÌÒÙÃÕÂÊÎÔÛÇ', 'AEIOUAEIOUAOAEIOUC'), ' ', ''), ',', '|'),
              'i'
          )
      )
)
ORDER BY DEPARTAMENTO ASC, COMPRADOR ASC, DESC_PRODUTO ASC
```

## 3. Variáveis para cadastrar em `Var - F7`

### Filtro 1: Dias Histórico Entradas
- **Variável**: `NR1`
- **Tipo**: Numérico
- **Descrição**: Dias Histórico Pesquisa Entradas
- **Valor padrão**: `180`

### Filtro 2: Tipo de Abastecimento
- **Variável**: `LT1`
- **Tipo**: Literal
- **Descrição**: Tipo Abastecimento (L,M,C,I)
- **Valor padrão**: `L,M,C,I`

### Filtro 3: Expurgo de Departamentos
- **Variável**: `LT2`
- **Tipo**: Literal
- **Descrição**: Expurgo Departamentos (sep. por virgula, 0 p/ todos)
- **Valor padrão**: `PERECIVEIS`

### Filtro 4: Comprador
- **Variável**: `LS2`
- **Tipo**: Lista
- **Descrição**: Selecione o Comprador
- **Valor padrão**: `0 - TODOS`

### Filtro 5: Lojas
- **Variável**: `LT3`
- **Tipo**: Literal
- **Descrição**: Lojas (Ex: 1,2,5 ou 0=Todas)
- **Valor padrão**: `0`

## 4. SQL da Lista LS2 (Compradores)

```sql
SELECT '0 - TODOS' FROM DUAL UNION ALL SELECT SEQCOMPRADOR || ' - ' || COMPRADOR FROM MAX_COMPRADOR WHERE STATUS = 'A'
```

## 5. Passo a Passo de Configuração

1. Acesse o **Totvs Consinco > SGI > Consulta Criação**.
2. Cole o **SQL Principal** na área de texto.
3. Clique em **Var - F7** no menu superior.
4. Cadastre as variáveis conforme a tabela acima:
   - **`NR1`** (Numérico): valor padrão `180`.
   - **`LT1`** (Literal): valor padrão `L,M,C,I`.
   - **`LT2`** (Literal): valor padrão `PERECIVEIS` (ou digite múltiplos termos separados por vírgula como `PERECIVEIS, FLV, ACOUGUE` ou `0` para desativar).
   - **`LT3`** (Literal): valor padrão `0` (ou digite os códigos das lojas separados por vírgula como `1, 5, 12`; `0` ou `TODAS` traz todas as lojas).
   - **`LS2`** (Lista): cole o SQL da lista acima no campo de instrução da variável.
5. Pressione **Ok** e depois **Executar (F8)**.
