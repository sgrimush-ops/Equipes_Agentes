SELECT
    DEPARTAMENTO,
    ESTQ_BRUTO_LOJAS,
    ESTQ_LIQUIDO_LOJAS,
    ESTQ_OUTROS_LOJAS,
    ESTQ_BRUTO_CD15,
    ESTQ_LIQUIDO_CD15,
    ESTQ_OUTROS_CD15,
    ESTQ_BRUTO_CD16,
    ESTQ_LIQUIDO_CD16,
    ESTQ_OUTROS_CD16,
    ESTQ_BRUTO_TOTAL,
    ESTQ_LIQUIDO_TOTAL,
    ESTQ_OUTROS_TOTAL,
    VENDIDO_BRUTO_PERIODO,
    VENDIDO_LIQUIDO_PERIODO,
    VENDIDO_BRUTO_COMPARATIVO,
    VENDIDO_LIQUIDO_COMPARATIVO
FROM (
    WITH CTE_PRODUTOS AS (
        SELECT /*+ MATERIALIZE */
            P.SEQPRODUTO,
            MAX(C.CATEGORIA) AS DEPARTAMENTO
        FROM CONSINCO.MAP_PRODUTO P
        INNER JOIN CONSINCO.MAP_FAMDIVISAO FD
            ON FD.SEQFAMILIA = P.SEQFAMILIA
           AND FD.NRODIVISAO = 1
        INNER JOIN CONSINCO.MAP_FAMDIVCATEG FC
            ON FC.SEQFAMILIA = FD.SEQFAMILIA
           AND FC.NRODIVISAO = FD.NRODIVISAO
           AND FC.STATUS = 'A'
        INNER JOIN CONSINCO.MAP_CATEGORIA C
            ON C.SEQCATEGORIA = FC.SEQCATEGORIA
           AND C.NRODIVISAO = FC.NRODIVISAO
           AND C.TIPCATEGORIA = 'M'
           AND C.NIVELHIERARQUIA = 1
           AND C.STATUSCATEGOR = 'A'
        GROUP BY P.SEQPRODUTO
    ),
    CTE_DEPARTAMENTOS AS (
        SELECT /*+ MATERIALIZE */
            P.DEPARTAMENTO
        FROM CTE_PRODUTOS P
        GROUP BY P.DEPARTAMENTO
    ),
    CTE_ESTOQUE AS (
        SELECT /*+ MATERIALIZE */
            P.DEPARTAMENTO,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL AND E.NROEMPRESA NOT IN (15, 16) THEN (
                        (NVL(E.ESTQLOJA, 0) + NVL(E.ESTQDEPOSITO, 0)) * (
                            NVL(E.CMULTVLRNF, 0) + NVL(E.CMULTIPI, 0)
                            + NVL(E.CMULTICMSST, 0) + NVL(E.CMULTDESPNF, 0)
                            + NVL(E.CMULTDESPFORANF, 0) - NVL(E.CMULTDCTOFORANF, 0)
                        )
                    )
                    ELSE 0
                END
            ) AS ESTQ_BRUTO_LOJAS,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL AND E.NROEMPRESA NOT IN (15, 16) THEN (
                        (NVL(E.ESTQLOJA, 0) + NVL(E.ESTQDEPOSITO, 0))
                        * NVL(E.CMULTCUSLIQUIDOEMP, 0)
                    )
                    ELSE 0
                END
            ) AS ESTQ_LIQUIDO_LOJAS,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL AND E.NROEMPRESA NOT IN (15, 16) THEN (
                        (NVL(E.ESTQTROCA, 0) + NVL(E.ESTQOUTRO, 0))
                        * NVL(E.CMULTCUSLIQUIDOEMP, 0)
                    )
                    ELSE 0
                END
            ) AS ESTQ_OUTROS_LOJAS,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL AND E.NROEMPRESA = 15 THEN (
                        (NVL(E.ESTQLOJA, 0) + NVL(E.ESTQDEPOSITO, 0)) * (
                            NVL(E.CMULTVLRNF, 0) + NVL(E.CMULTIPI, 0)
                            + NVL(E.CMULTICMSST, 0) + NVL(E.CMULTDESPNF, 0)
                            + NVL(E.CMULTDESPFORANF, 0) - NVL(E.CMULTDCTOFORANF, 0)
                        )
                    )
                    ELSE 0
                END
            ) AS ESTQ_BRUTO_CD15,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL AND E.NROEMPRESA = 15 THEN (
                        (NVL(E.ESTQLOJA, 0) + NVL(E.ESTQDEPOSITO, 0))
                        * NVL(E.CMULTCUSLIQUIDOEMP, 0)
                    )
                    ELSE 0
                END
            ) AS ESTQ_LIQUIDO_CD15,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL AND E.NROEMPRESA = 15 THEN (
                        (NVL(E.ESTQTROCA, 0) + NVL(E.ESTQOUTRO, 0))
                        * NVL(E.CMULTCUSLIQUIDOEMP, 0)
                    )
                    ELSE 0
                END
            ) AS ESTQ_OUTROS_CD15,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL AND E.NROEMPRESA = 16 THEN (
                        (NVL(E.ESTQLOJA, 0) + NVL(E.ESTQDEPOSITO, 0)) * (
                            NVL(E.CMULTVLRNF, 0) + NVL(E.CMULTIPI, 0)
                            + NVL(E.CMULTICMSST, 0) + NVL(E.CMULTDESPNF, 0)
                            + NVL(E.CMULTDESPFORANF, 0) - NVL(E.CMULTDCTOFORANF, 0)
                        )
                    )
                    ELSE 0
                END
            ) AS ESTQ_BRUTO_CD16,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL AND E.NROEMPRESA = 16 THEN (
                        (NVL(E.ESTQLOJA, 0) + NVL(E.ESTQDEPOSITO, 0))
                        * NVL(E.CMULTCUSLIQUIDOEMP, 0)
                    )
                    ELSE 0
                END
            ) AS ESTQ_LIQUIDO_CD16,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL AND E.NROEMPRESA = 16 THEN (
                        (NVL(E.ESTQTROCA, 0) + NVL(E.ESTQOUTRO, 0))
                        * NVL(E.CMULTCUSLIQUIDOEMP, 0)
                    )
                    ELSE 0
                END
            ) AS ESTQ_OUTROS_CD16,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL THEN (
                        (NVL(E.ESTQLOJA, 0) + NVL(E.ESTQDEPOSITO, 0)) * (
                            NVL(E.CMULTVLRNF, 0) + NVL(E.CMULTIPI, 0)
                            + NVL(E.CMULTICMSST, 0) + NVL(E.CMULTDESPNF, 0)
                            + NVL(E.CMULTDESPFORANF, 0) - NVL(E.CMULTDCTOFORANF, 0)
                        )
                    )
                    ELSE 0
                END
            ) AS ESTQ_BRUTO_TOTAL,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL THEN (
                        (NVL(E.ESTQLOJA, 0) + NVL(E.ESTQDEPOSITO, 0))
                        * NVL(E.CMULTCUSLIQUIDOEMP, 0)
                    )
                    ELSE 0
                END
            ) AS ESTQ_LIQUIDO_TOTAL,
            SUM(
                CASE
                    WHEN E.SEQPRODUTO IS NOT NULL THEN (
                        (NVL(E.ESTQTROCA, 0) + NVL(E.ESTQOUTRO, 0))
                        * NVL(E.CMULTCUSLIQUIDOEMP, 0)
                    )
                    ELSE 0
                END
            ) AS ESTQ_OUTROS_TOTAL
        FROM CONSINCO.MRL_PRODUTOEMPRESA E
        INNER JOIN CTE_PRODUTOS P
            ON P.SEQPRODUTO = E.SEQPRODUTO
        GROUP BY P.DEPARTAMENTO
    ),
    CTE_VENDAS AS (
        SELECT /*+ MATERIALIZE */
            P.DEPARTAMENTO,
            SUM(
                CASE
                    WHEN V.DTAENTRADASAIDA BETWEEN :DT1 AND :DT2
                    THEN NVL(V.VLRTOTALVDA, 0)
                    ELSE 0
                END
            ) AS VENDIDO_BRUTO_PERIODO,
            SUM(
                CASE
                    WHEN V.DTAENTRADASAIDA BETWEEN :DT1 AND :DT2
                    THEN NVL(V.VLRTOTALVDA, 0) - NVL(V.VLRTOTALDEVOL, 0)
                         - (
                             NVL(V.VLRICMSVDA, 0) + NVL(V.VLRPISVDA, 0)
                             + NVL(V.VLRCOFINSVDA, 0) + NVL(V.VLRIPIVDA, 0)
                             + NVL(V.VLRISSVDA, 0)
                         )
                         + (
                             NVL(V.VLRICMSDEVOL, 0) + NVL(V.VLRPISDEVOL, 0)
                             + NVL(V.VLRCOFINSDEVOL, 0)
                         )
                    ELSE 0
                END
            ) AS VENDIDO_LIQUIDO_PERIODO,
            SUM(
                CASE
                    WHEN V.DTAENTRADASAIDA BETWEEN :DT3 AND :DT4
                    THEN NVL(V.VLRTOTALVDA, 0)
                    ELSE 0
                END
            ) AS VENDIDO_BRUTO_COMPARATIVO,
            SUM(
                CASE
                    WHEN V.DTAENTRADASAIDA BETWEEN :DT3 AND :DT4
                    THEN NVL(V.VLRTOTALVDA, 0) - NVL(V.VLRTOTALDEVOL, 0)
                         - (
                             NVL(V.VLRICMSVDA, 0) + NVL(V.VLRPISVDA, 0)
                             + NVL(V.VLRCOFINSVDA, 0) + NVL(V.VLRIPIVDA, 0)
                             + NVL(V.VLRISSVDA, 0)
                         )
                         + (
                             NVL(V.VLRICMSDEVOL, 0) + NVL(V.VLRPISDEVOL, 0)
                             + NVL(V.VLRCOFINSDEVOL, 0)
                         )
                    ELSE 0
                END
            ) AS VENDIDO_LIQUIDO_COMPARATIVO
        FROM CONSINCO.MRL_CUSTODIA V
        INNER JOIN CTE_PRODUTOS P
            ON P.SEQPRODUTO = V.SEQPRODUTO
        WHERE (
            V.DTAENTRADASAIDA BETWEEN :DT1 AND :DT2
            OR V.DTAENTRADASAIDA BETWEEN :DT3 AND :DT4
        )
        GROUP BY P.DEPARTAMENTO
    ),
    CTE_RESULTADO AS (
        SELECT /*+ MATERIALIZE */
            D.DEPARTAMENTO,
            ROUND(NVL(E.ESTQ_BRUTO_LOJAS, 0), 2) AS ESTQ_BRUTO_LOJAS,
            ROUND(NVL(E.ESTQ_LIQUIDO_LOJAS, 0), 2) AS ESTQ_LIQUIDO_LOJAS,
            ROUND(NVL(E.ESTQ_OUTROS_LOJAS, 0), 2) AS ESTQ_OUTROS_LOJAS,
            ROUND(NVL(E.ESTQ_BRUTO_CD15, 0), 2) AS ESTQ_BRUTO_CD15,
            ROUND(NVL(E.ESTQ_LIQUIDO_CD15, 0), 2) AS ESTQ_LIQUIDO_CD15,
            ROUND(NVL(E.ESTQ_OUTROS_CD15, 0), 2) AS ESTQ_OUTROS_CD15,
            ROUND(NVL(E.ESTQ_BRUTO_CD16, 0), 2) AS ESTQ_BRUTO_CD16,
            ROUND(NVL(E.ESTQ_LIQUIDO_CD16, 0), 2) AS ESTQ_LIQUIDO_CD16,
            ROUND(NVL(E.ESTQ_OUTROS_CD16, 0), 2) AS ESTQ_OUTROS_CD16,
            ROUND(NVL(E.ESTQ_BRUTO_TOTAL, 0), 2) AS ESTQ_BRUTO_TOTAL,
            ROUND(NVL(E.ESTQ_LIQUIDO_TOTAL, 0), 2) AS ESTQ_LIQUIDO_TOTAL,
            ROUND(NVL(E.ESTQ_OUTROS_TOTAL, 0), 2) AS ESTQ_OUTROS_TOTAL,
            ROUND(NVL(V.VENDIDO_BRUTO_PERIODO, 0), 2) AS VENDIDO_BRUTO_PERIODO,
            ROUND(NVL(V.VENDIDO_LIQUIDO_PERIODO, 0), 2) AS VENDIDO_LIQUIDO_PERIODO,
            ROUND(NVL(V.VENDIDO_BRUTO_COMPARATIVO, 0), 2) AS VENDIDO_BRUTO_COMPARATIVO,
            ROUND(NVL(V.VENDIDO_LIQUIDO_COMPARATIVO, 0), 2) AS VENDIDO_LIQUIDO_COMPARATIVO
        FROM CTE_DEPARTAMENTOS D
        LEFT JOIN CTE_ESTOQUE E
            ON E.DEPARTAMENTO = D.DEPARTAMENTO
        LEFT JOIN CTE_VENDAS V
            ON V.DEPARTAMENTO = D.DEPARTAMENTO
    )
    SELECT
        1 AS ORDEM,
        DEPARTAMENTO,
        ESTQ_BRUTO_LOJAS,
        ESTQ_LIQUIDO_LOJAS,
        ESTQ_OUTROS_LOJAS,
        ESTQ_BRUTO_CD15,
        ESTQ_LIQUIDO_CD15,
        ESTQ_OUTROS_CD15,
        ESTQ_BRUTO_CD16,
        ESTQ_LIQUIDO_CD16,
        ESTQ_OUTROS_CD16,
        ESTQ_BRUTO_TOTAL,
        ESTQ_LIQUIDO_TOTAL,
        ESTQ_OUTROS_TOTAL,
        VENDIDO_BRUTO_PERIODO,
        VENDIDO_LIQUIDO_PERIODO,
        VENDIDO_BRUTO_COMPARATIVO,
        VENDIDO_LIQUIDO_COMPARATIVO
    FROM CTE_RESULTADO

    UNION ALL

    SELECT
        2 AS ORDEM,
        'TOTAL GERAL' AS DEPARTAMENTO,
        ROUND(NVL(SUM(ESTQ_BRUTO_LOJAS), 0), 2) AS ESTQ_BRUTO_LOJAS,
        ROUND(NVL(SUM(ESTQ_LIQUIDO_LOJAS), 0), 2) AS ESTQ_LIQUIDO_LOJAS,
        ROUND(NVL(SUM(ESTQ_OUTROS_LOJAS), 0), 2) AS ESTQ_OUTROS_LOJAS,
        ROUND(NVL(SUM(ESTQ_BRUTO_CD15), 0), 2) AS ESTQ_BRUTO_CD15,
        ROUND(NVL(SUM(ESTQ_LIQUIDO_CD15), 0), 2) AS ESTQ_LIQUIDO_CD15,
        ROUND(NVL(SUM(ESTQ_OUTROS_CD15), 0), 2) AS ESTQ_OUTROS_CD15,
        ROUND(NVL(SUM(ESTQ_BRUTO_CD16), 0), 2) AS ESTQ_BRUTO_CD16,
        ROUND(NVL(SUM(ESTQ_LIQUIDO_CD16), 0), 2) AS ESTQ_LIQUIDO_CD16,
        ROUND(NVL(SUM(ESTQ_OUTROS_CD16), 0), 2) AS ESTQ_OUTROS_CD16,
        ROUND(NVL(SUM(ESTQ_BRUTO_TOTAL), 0), 2) AS ESTQ_BRUTO_TOTAL,
        ROUND(NVL(SUM(ESTQ_LIQUIDO_TOTAL), 0), 2) AS ESTQ_LIQUIDO_TOTAL,
        ROUND(NVL(SUM(ESTQ_OUTROS_TOTAL), 0), 2) AS ESTQ_OUTROS_TOTAL,
        ROUND(NVL(SUM(VENDIDO_BRUTO_PERIODO), 0), 2) AS VENDIDO_BRUTO_PERIODO,
        ROUND(NVL(SUM(VENDIDO_LIQUIDO_PERIODO), 0), 2) AS VENDIDO_LIQUIDO_PERIODO,
        ROUND(NVL(SUM(VENDIDO_BRUTO_COMPARATIVO), 0), 2) AS VENDIDO_BRUTO_COMPARATIVO,
        ROUND(NVL(SUM(VENDIDO_LIQUIDO_COMPARATIVO), 0), 2) AS VENDIDO_LIQUIDO_COMPARATIVO
    FROM CTE_RESULTADO
)
ORDER BY ORDEM, DEPARTAMENTO