SELECT
    COMPRADOR,
    VLR_COMPRA_LOJAS,
    VLR_COMPRA_CD15,
    VLR_COMPRA_CD16,
    VLR_COMPRA,
    VLR_COMPRA_LIQUIDA,
    VLR_VENDA_LIQUIDA,
    PERC_COMPRA_VENDA,
    QUEBRA_REGISTRADA,
    MARGEM_DEPOIS_QUEBRA,
    VLR_INCINERACAO,
    MARGEM_LIQ_COM_INCINERACAO,
    VLR_ACORDO,
    MARGEM_FINAL_RECOMPOSICAO
FROM (
    WITH PRODUTOS_FILTRADOS AS (
        SELECT /*+ MATERIALIZE */
            A.SEQPRODUTO,
            NVL(COMP.COMPRADOR, 'SEM GESTOR') AS COMPRADOR
        FROM MAP_PRODUTO A
        JOIN MAP_FAMDIVISAO FD
            ON FD.SEQFAMILIA = A.SEQFAMILIA
           AND FD.NRODIVISAO = 1
        LEFT JOIN MAX_COMPRADOR COMP
            ON COMP.SEQCOMPRADOR = FD.SEQCOMPRADOR
        WHERE NOT EXISTS (
            SELECT 1
            FROM MAP_FAMDIVCATEG XF
            JOIN MAP_CATEGORIA YF
                ON XF.SEQCATEGORIA = YF.SEQCATEGORIA
            WHERE XF.SEQFAMILIA = A.SEQFAMILIA
              AND XF.STATUS = 'A'
              AND YF.NIVELHIERARQUIA = 1
              AND YF.TIPCATEGORIA = 'M'
              AND UPPER(YF.CATEGORIA) = 'ALMOXARIFADO'
              AND NOT EXISTS (
                  SELECT 1
                  FROM MAP_FAMDIVCATEG XF2
                  JOIN MAP_CATEGORIA YF2
                      ON XF2.SEQCATEGORIA = YF2.SEQCATEGORIA
                  WHERE XF2.SEQFAMILIA = A.SEQFAMILIA
                    AND XF2.STATUS = 'A'
                    AND YF2.NIVELHIERARQUIA = 1
                    AND YF2.TIPCATEGORIA = 'M'
                    AND UPPER(YF2.CATEGORIA) <> 'ALMOXARIFADO'
              )
        )
    ),
    DADOS_COMPRADOR AS (
        SELECT /*+ MATERIALIZE */
            R.COMPRADOR,
            SUM(R.VLR_COMPRA_LOJAS) AS VLR_COMPRA_LOJAS,
            SUM(R.VLR_COMPRA_CD15) AS VLR_COMPRA_CD15,
            SUM(R.VLR_COMPRA_CD16) AS VLR_COMPRA_CD16,
            SUM(R.VLR_COMPRA) AS VLR_COMPRA,
            SUM(R.VLR_DEV_TROCA_COMPRA) AS VLR_DEV_TROCA_COMPRA,
            SUM(R.VLR_VENDA_LIQ) AS VLR_VENDA_LIQ,
            SUM(R.VLR_IMPOSTOS_VDA) AS VLR_IMPOSTOS_VDA,
            SUM(R.VLR_CMV_LIQ) AS VLR_CMV_LIQ,
            SUM(R.VLR_QUEBRA) AS VLR_QUEBRA,
            SUM(R.VLR_INCINERACAO) AS VLR_INCINERACAO,
            SUM(R.VLR_ACORDO) AS VLR_ACORDO
        FROM (
        SELECT
            PR.COMPRADOR,
            SUM(NVL(V.VLRTOTALVDA, 0)) AS VLR_VENDA_LIQ,
            SUM(
                NVL(V.VLRICMSVDA, 0) +
                NVL(V.VLRPISVDA, 0) +
                NVL(V.VLRCOFINSVDA, 0) +
                NVL(V.VLRIPIVDA, 0) +
                NVL(V.VLRISSVDA, 0)
            ) AS VLR_IMPOSTOS_VDA,
            SUM(NVL(V.VLRCUSLIQUIDOVDA, 0)) AS VLR_CMV_LIQ,
            0 AS VLR_COMPRA_LOJAS,
            0 AS VLR_COMPRA_CD15,
            0 AS VLR_COMPRA_CD16,
            0 AS VLR_COMPRA,
            0 AS VLR_DEV_TROCA_COMPRA,
            0 AS VLR_QUEBRA,
            0 AS VLR_INCINERACAO,
            0 AS VLR_ACORDO
        FROM MRL_CUSTODIA V
        JOIN PRODUTOS_FILTRADOS PR
            ON PR.SEQPRODUTO = V.SEQPRODUTO
        WHERE V.DTAENTRADASAIDA >= TRUNC(:DT1)
          AND V.DTAENTRADASAIDA < TRUNC(:DT2) + 1
          AND V.NROEMPRESA IN (1,2,3,4,5,6,7,8,11,12,13,14,15,16,17,18,50)
        GROUP BY PR.COMPRADOR
        UNION ALL
        SELECT
            PR.COMPRADOR,
            0 AS VLR_VENDA_LIQ,
            0 AS VLR_IMPOSTOS_VDA,
            0 AS VLR_CMV_LIQ,
            SUM(
                CASE
                    WHEN NF.NROEMPRESA NOT IN (15,16) AND (
                        CASE
                            WHEN N.TIPPEDCOMPRAITEM = 'B'
                             AND NF.TIPPEDIDOCOMPRA = 'C'
                             AND REGEXP_LIKE(MP.VALOR, '^[0-9]+$')
                            THEN TO_NUMBER(MP.VALOR)
                            ELSE NF.CODGERALOPER
                        END
                    ) IN (1,28,32,200,290) THEN NVL(N.VLRITEM, 0)
                    ELSE 0
                END
            ) AS VLR_COMPRA_LOJAS,
            SUM(
                CASE
                    WHEN NF.NROEMPRESA = 15 AND (
                        CASE
                            WHEN N.TIPPEDCOMPRAITEM = 'B'
                             AND NF.TIPPEDIDOCOMPRA = 'C'
                             AND REGEXP_LIKE(MP.VALOR, '^[0-9]+$')
                            THEN TO_NUMBER(MP.VALOR)
                            ELSE NF.CODGERALOPER
                        END
                    ) IN (1,28,32,200,290) THEN NVL(N.VLRITEM, 0)
                    ELSE 0
                END
            ) AS VLR_COMPRA_CD15,
            SUM(
                CASE
                    WHEN NF.NROEMPRESA = 16 AND (
                        CASE
                            WHEN N.TIPPEDCOMPRAITEM = 'B'
                             AND NF.TIPPEDIDOCOMPRA = 'C'
                             AND REGEXP_LIKE(MP.VALOR, '^[0-9]+$')
                            THEN TO_NUMBER(MP.VALOR)
                            ELSE NF.CODGERALOPER
                        END
                    ) IN (1,28,32,200,290) THEN NVL(N.VLRITEM, 0)
                    ELSE 0
                END
            ) AS VLR_COMPRA_CD16,
            SUM(
                CASE
                    WHEN (
                        CASE
                            WHEN N.TIPPEDCOMPRAITEM = 'B'
                             AND NF.TIPPEDIDOCOMPRA = 'C'
                             AND REGEXP_LIKE(MP.VALOR, '^[0-9]+$')
                            THEN TO_NUMBER(MP.VALOR)
                            ELSE NF.CODGERALOPER
                        END
                    ) IN (1,28,32,200,290) THEN NVL(N.VLRITEM, 0)
                    ELSE 0
                END
            ) AS VLR_COMPRA,
            SUM(
                CASE
                    WHEN (
                        CASE
                            WHEN N.TIPPEDCOMPRAITEM = 'B'
                             AND NF.TIPPEDIDOCOMPRA = 'C'
                             AND REGEXP_LIKE(MP.VALOR, '^[0-9]+$')
                            THEN TO_NUMBER(MP.VALOR)
                            ELSE NF.CODGERALOPER
                        END
                    ) IN (802,860) THEN NVL(N.VLRITEM, 0)
                    ELSE 0
                END
            ) AS VLR_DEV_TROCA_COMPRA,
            0 AS VLR_QUEBRA,
            0 AS VLR_INCINERACAO,
            0 AS VLR_ACORDO
        FROM MLF_NFITEM N
        JOIN MLF_NOTAFISCAL NF
            ON NF.NUMERONF = N.NUMERONF
           AND NF.SERIENF = N.SERIENF
           AND NF.NROEMPRESA = N.NROEMPRESA
           AND NF.TIPNOTAFISCAL = N.TIPNOTAFISCAL
           AND NF.SEQPESSOA = N.SEQPESSOA
        JOIN PRODUTOS_FILTRADOS PR
            ON PR.SEQPRODUTO = N.SEQPRODUTO
        LEFT JOIN MAX_PARAMETRO MP
            ON MP.NROEMPRESA = NF.NROEMPRESA
           AND MP.PARAMETRO = 'CGO_ENTR_BONIF_NFCOMPRA'
        WHERE NF.TIPNOTAFISCAL = 'E'
          AND NF.NROEMPRESA IN (1,2,3,4,5,6,7,8,11,12,13,14,15,16,17,18,21,50)
          AND NF.DTAENTRADA >= TRUNC(:DT1)
          AND NF.DTAENTRADA < TRUNC(:DT2) + 1
          AND NF.STATUSNF <> 'C'
          AND N.TIPNOTAFISCAL = 'E'
          AND N.TIPITEM = 'R'
        GROUP BY PR.COMPRADOR
        UNION ALL
        SELECT
            PR.COMPRADOR,
            0 AS VLR_VENDA_LIQ,
            0 AS VLR_IMPOSTOS_VDA,
            0 AS VLR_CMV_LIQ,
            0 AS VLR_COMPRA_LOJAS,
            0 AS VLR_COMPRA_CD15,
            0 AS VLR_COMPRA_CD16,
            0 AS VLR_COMPRA,
            0 AS VLR_DEV_TROCA_COMPRA,
            SUM(
                CASE
                    WHEN NVL(L.VALORVLRNF, 0) > 0 THEN L.VALORVLRNF
                    ELSE (NVL(L.QTDLANCTO, 0) * NVL(C.CMDIACUSLIQUIDOEMP, 0))
                END
            ) AS VLR_QUEBRA,
            0 AS VLR_INCINERACAO,
            0 AS VLR_ACORDO
        FROM MRL_LANCTOESTOQUE L
        JOIN PRODUTOS_FILTRADOS PR
            ON PR.SEQPRODUTO = L.SEQPRODUTO
        LEFT JOIN MRL_CUSTODIA C
            ON C.NROEMPRESA = L.NROEMPRESA
           AND C.SEQPRODUTO = L.SEQPRODUTO
           AND C.DTAENTRADASAIDA = TRUNC(L.DTAENTRADASAIDA)
        WHERE L.DTAENTRADASAIDA >= TRUNC(:DT1)
          AND L.DTAENTRADASAIDA < TRUNC(:DT2) + 1
          AND L.TIPLANCTO = 'S'
          AND L.CODGERALOPER = 823
          AND L.NROEMPRESA IN (1,2,3,4,5,6,7,8,11,12,13,14,15,16,17,18,50)
        GROUP BY PR.COMPRADOR
        UNION ALL
        SELECT
            PR.COMPRADOR,
            0 AS VLR_VENDA_LIQ,
            0 AS VLR_IMPOSTOS_VDA,
            0 AS VLR_CMV_LIQ,
            0 AS VLR_COMPRA_LOJAS,
            0 AS VLR_COMPRA_CD15,
            0 AS VLR_COMPRA_CD16,
            0 AS VLR_COMPRA,
            SUM(
                CASE
                    WHEN N.CODGERALOPER IN (802,860) THEN NVL(I.VLRITEM, 0) + NVL(I.VLRIPI, 0) + NVL(I.VLRICMSST, 0)
                    ELSE 0
                END
            ) AS VLR_DEV_TROCA_COMPRA,
            0 AS VLR_QUEBRA,
            SUM(
                CASE
                    WHEN N.CODGERALOPER IN (821,831) AND NVL(N.MODELO, '0') <> '65' THEN NVL(I.VLRITEM, 0)
                    ELSE 0
                END
            ) AS VLR_INCINERACAO,
            0 AS VLR_ACORDO
        FROM MLFV_BASENFE N
        JOIN MFLV_BASEDFITEM I
            ON I.SEQNF = N.SEQNF
           AND I.NROEMPRESA = N.NROEMPRESA
           AND I.TIPNOTAFISCAL = N.TIPNOTAFISCAL
        JOIN PRODUTOS_FILTRADOS PR
            ON PR.SEQPRODUTO = I.SEQPRODUTO
        WHERE N.TIPNOTAFISCAL = 'S'
          AND N.CODGERALOPER IN (802,860,821,831)
          AND N.DTAEMISSAO >= TRUNC(:DT1)
          AND N.DTAEMISSAO < TRUNC(:DT2) + 1
          AND N.STATUSNF != 'C'
          AND N.NROEMPRESA IN (1,2,3,4,5,6,7,8,9,11,12,13,14,15,16,17,18,21,50)
        GROUP BY PR.COMPRADOR
        UNION ALL
        SELECT
            NVL(COMP.COMPRADOR, 'SEM GESTOR') AS COMPRADOR,
            0 AS VLR_VENDA_LIQ,
            0 AS VLR_IMPOSTOS_VDA,
            0 AS VLR_CMV_LIQ,
            0 AS VLR_COMPRA_LOJAS,
            0 AS VLR_COMPRA_CD15,
            0 AS VLR_COMPRA_CD16,
            0 AS VLR_COMPRA,
            0 AS VLR_DEV_TROCA_COMPRA,
            0 AS VLR_QUEBRA,
            0 AS VLR_INCINERACAO,
            SUM(NVL(AC.VLRACORDO, 0)) AS VLR_ACORDO
        FROM MSU_ACORDOPROMOC AC
        LEFT JOIN MAX_COMPRADOR COMP
            ON COMP.SEQCOMPRADOR = AC.SEQCOMPRADOR
        WHERE AC.DTAEMISSAO >= TRUNC(:DT1)
          AND AC.DTAEMISSAO < TRUNC(:DT2) + 1
          AND NVL(AC.SITUACAOACORDO, 'A') <> 'C'
          AND NVL(AC.CODTIPOACORDO, 0) NOT IN (9, 10)
          AND AC.NROEMPRESA IN (1,2,3,4,5,6,7,8,11,12,13,14,15,16,17,18,21,50)
        GROUP BY NVL(COMP.COMPRADOR, 'SEM GESTOR')
        ) R
        GROUP BY R.COMPRADOR
        HAVING SUM(R.VLR_COMPRA) > 0
            OR SUM(R.VLR_DEV_TROCA_COMPRA) > 0
            OR SUM(R.VLR_VENDA_LIQ) > 0
            OR SUM(R.VLR_QUEBRA) > 0
            OR SUM(R.VLR_INCINERACAO) > 0
            OR SUM(R.VLR_ACORDO) > 0
    )
    SELECT
        1 AS ORDEM_LINHA,
        D.VLR_VENDA_LIQ AS VLR_ORDEM,
        D.COMPRADOR AS COMPRADOR,
        'R$ ' || TO_CHAR(ROUND(D.VLR_COMPRA_LOJAS, 2), '999G999G999G990D00') AS VLR_COMPRA_LOJAS,
        'R$ ' || TO_CHAR(ROUND(D.VLR_COMPRA_CD15, 2), '999G999G999G990D00') AS VLR_COMPRA_CD15,
        'R$ ' || TO_CHAR(ROUND(D.VLR_COMPRA_CD16, 2), '999G999G999G990D00') AS VLR_COMPRA_CD16,
        'R$ ' || TO_CHAR(ROUND(D.VLR_COMPRA, 2), '999G999G999G990D00') AS VLR_COMPRA,
        'R$ ' || TO_CHAR(ROUND(D.VLR_COMPRA - D.VLR_DEV_TROCA_COMPRA, 2), '999G999G999G990D00') AS VLR_COMPRA_LIQUIDA,
        'R$ ' || TO_CHAR(ROUND(D.VLR_VENDA_LIQ, 2), '999G999G999G990D00') AS VLR_VENDA_LIQUIDA,
        TO_CHAR(
            CASE
                WHEN D.VLR_VENDA_LIQ > 0 THEN
                    ROUND((((D.VLR_COMPRA - D.VLR_DEV_TROCA_COMPRA) / D.VLR_VENDA_LIQ) * 100), 2)
                ELSE 0
            END,
            '999G990D00'
        ) || '%' AS PERC_COMPRA_VENDA,
        'R$ ' || TO_CHAR(ROUND(D.VLR_QUEBRA, 2), '999G999G999G990D00') AS QUEBRA_REGISTRADA,
        TO_CHAR(
            CASE
                WHEN D.VLR_VENDA_LIQ > 0 THEN
                    ROUND((((D.VLR_VENDA_LIQ - D.VLR_IMPOSTOS_VDA - D.VLR_CMV_LIQ - D.VLR_QUEBRA) / D.VLR_VENDA_LIQ) * 100), 2)
                ELSE 0
            END,
            '990D00'
        ) || '%' AS MARGEM_DEPOIS_QUEBRA,
        'R$ ' || TO_CHAR(ROUND(D.VLR_INCINERACAO, 2), '999G999G999G990D00') AS VLR_INCINERACAO,
        TO_CHAR(
            CASE
                WHEN D.VLR_VENDA_LIQ > 0 THEN
                    ROUND((((D.VLR_VENDA_LIQ - D.VLR_IMPOSTOS_VDA - D.VLR_CMV_LIQ - D.VLR_QUEBRA - D.VLR_INCINERACAO) / D.VLR_VENDA_LIQ) * 100), 2)
                ELSE 0
            END,
            '990D00'
        ) || '%' AS MARGEM_LIQ_COM_INCINERACAO,
        'R$ ' || TO_CHAR(ROUND(D.VLR_ACORDO, 2), '999G999G999G990D00') AS VLR_ACORDO,
        TO_CHAR(
            CASE
                WHEN D.VLR_VENDA_LIQ > 0 THEN
                    ROUND((((D.VLR_VENDA_LIQ - D.VLR_IMPOSTOS_VDA - D.VLR_CMV_LIQ - D.VLR_QUEBRA - D.VLR_INCINERACAO + D.VLR_ACORDO) / D.VLR_VENDA_LIQ) * 100), 2)
                ELSE 0
            END,
            '999G990D00'
        ) || '%' AS MARGEM_FINAL_RECOMPOSICAO
    FROM DADOS_COMPRADOR D
    UNION ALL
    SELECT
        2 AS ORDEM_LINHA,
        0 AS VLR_ORDEM,
        'TOTAL GERAL ->' AS COMPRADOR,
        'R$ ' || TO_CHAR(ROUND(NVL(SUM(D.VLR_COMPRA_LOJAS), 0), 2), '999G999G999G990D00') AS VLR_COMPRA_LOJAS,
        'R$ ' || TO_CHAR(ROUND(NVL(SUM(D.VLR_COMPRA_CD15), 0), 2), '999G999G999G990D00') AS VLR_COMPRA_CD15,
        'R$ ' || TO_CHAR(ROUND(NVL(SUM(D.VLR_COMPRA_CD16), 0), 2), '999G999G999G990D00') AS VLR_COMPRA_CD16,
        'R$ ' || TO_CHAR(ROUND(NVL(SUM(D.VLR_COMPRA), 0), 2), '999G999G999G990D00') AS VLR_COMPRA,
        'R$ ' || TO_CHAR(ROUND(NVL(SUM(D.VLR_COMPRA) - SUM(D.VLR_DEV_TROCA_COMPRA), 0), 2), '999G999G999G990D00') AS VLR_COMPRA_LIQUIDA,
        'R$ ' || TO_CHAR(ROUND(NVL(SUM(D.VLR_VENDA_LIQ), 0), 2), '999G999G999G990D00') AS VLR_VENDA_LIQUIDA,
        TO_CHAR(
            CASE
                WHEN NVL(SUM(D.VLR_VENDA_LIQ), 0) > 0 THEN
                    ROUND((((SUM(D.VLR_COMPRA) - SUM(D.VLR_DEV_TROCA_COMPRA)) / SUM(D.VLR_VENDA_LIQ)) * 100), 2)
                ELSE 0
            END,
            '999G990D00'
        ) || '%' AS PERC_COMPRA_VENDA,
        'R$ ' || TO_CHAR(ROUND(NVL(SUM(D.VLR_QUEBRA), 0), 2), '999G999G999G990D00') AS QUEBRA_REGISTRADA,
        TO_CHAR(
            CASE
                WHEN NVL(SUM(D.VLR_VENDA_LIQ), 0) > 0 THEN
                    ROUND((((SUM(D.VLR_VENDA_LIQ) - SUM(D.VLR_IMPOSTOS_VDA) - SUM(D.VLR_CMV_LIQ) - SUM(D.VLR_QUEBRA)) / SUM(D.VLR_VENDA_LIQ)) * 100), 2)
                ELSE 0
            END,
            '990D00'
        ) || '%' AS MARGEM_DEPOIS_QUEBRA,
        'R$ ' || TO_CHAR(ROUND(NVL(SUM(D.VLR_INCINERACAO), 0), 2), '999G999G999G990D00') AS VLR_INCINERACAO,
        TO_CHAR(
            CASE
                WHEN NVL(SUM(D.VLR_VENDA_LIQ), 0) > 0 THEN
                    ROUND((((SUM(D.VLR_VENDA_LIQ) - SUM(D.VLR_IMPOSTOS_VDA) - SUM(D.VLR_CMV_LIQ) - SUM(D.VLR_QUEBRA) - SUM(D.VLR_INCINERACAO)) / SUM(D.VLR_VENDA_LIQ)) * 100), 2)
                ELSE 0
            END,
            '990D00'
        ) || '%' AS MARGEM_LIQ_COM_INCINERACAO,
        'R$ ' || TO_CHAR(ROUND(NVL(SUM(D.VLR_ACORDO), 0), 2), '999G999G999G990D00') AS VLR_ACORDO,
        TO_CHAR(
            CASE
                WHEN NVL(SUM(D.VLR_VENDA_LIQ), 0) > 0 THEN
                    ROUND((((SUM(D.VLR_VENDA_LIQ) - SUM(D.VLR_IMPOSTOS_VDA) - SUM(D.VLR_CMV_LIQ) - SUM(D.VLR_QUEBRA) - SUM(D.VLR_INCINERACAO) + SUM(D.VLR_ACORDO)) / SUM(D.VLR_VENDA_LIQ)) * 100), 2)
                ELSE 0
            END,
            '999G990D00'
        ) || '%' AS MARGEM_FINAL_RECOMPOSICAO
    FROM DADOS_COMPRADOR D
)
ORDER BY ORDEM_LINHA ASC, VLR_ORDEM DESC, COMPRADOR ASC