SELECT * FROM (
    WITH CTE_TRANSF_SAIDA AS (
        SELECT /*+ MATERIALIZE */
            N.NROEMPRESA,
            E.NOMEREDUZIDO,
            N.SEQNF,
            N.NUMERONF,
            N.SERIENF,
            N.DTAEMISSAO,
            N.CODGERALOPER,
            N.SEQPESSOA,
            N.APPORIGEM,
            DF.NROCARGA,
            I.SEQPRODUTO,
            P.DESCCOMPLETA,
            I.QUANTIDADE,
            I.VLRITEM,
            ROUND(
                CASE
                    WHEN I.QUANTIDADE > 0 THEN (I.VLRITEM / NULLIF(I.QUANTIDADE, 0))
                END,
                4
            ) AS VLR_UNIT_NF
        FROM MLFV_BASENFE N
        INNER JOIN MFLV_BASEDFITEM I
            ON I.NROEMPRESA = N.NROEMPRESA
           AND I.SEQNF = N.SEQNF
           AND I.TIPNOTAFISCAL = N.TIPNOTAFISCAL
        INNER JOIN MAX_EMPRESA E
            ON E.NROEMPRESA = N.NROEMPRESA
        INNER JOIN MAP_PRODUTO P
            ON P.SEQPRODUTO = I.SEQPRODUTO
        LEFT JOIN MFL_DOCTOFISCAL DF
            ON DF.NROEMPRESA = N.NROEMPRESA
           AND DF.SEQNF = N.SEQNF
        WHERE N.DTAEMISSAO >= TRUNC(:DT1)
          AND N.DTAEMISSAO < TRUNC(:DT2) + 1
          AND (
              NVL(TRIM(:LT1), '0') IN ('0', 'TODOS', 'TODAS', '')
              OR INSTR(
                  ',' || REPLACE(TRIM(:LT1), ' ', '') || ',',
                  ',' || TO_CHAR(N.SEQPESSOA) || ','
              ) > 0
          )
          AND (
              NVL(TRIM(:LT2), '0') IN ('0', 'TODOS', 'TODAS', '')
              OR INSTR(
                  ',' || REPLACE(TRIM(:LT2), ' ', '') || ',',
                  ',' || TO_CHAR(N.NROEMPRESA) || ','
              ) > 0
          )
          AND (NVL(:NR1, 0) = 0 OR I.SEQPRODUTO = :NR1)
          AND N.CODGERALOPER = 850
          AND N.TIPNOTAFISCAL = 'S'
          AND NVL(N.STATUSNF, 'A') != 'C'
          AND NVL(N.MODELO, '0') <> '65'
          AND NVL(I.QUANTIDADE, 0) > 0
    ),
    CTE_PRODUTOS_LJS AS (
        SELECT /*+ MATERIALIZE */ DISTINCT
            NROEMPRESA,
            SEQPRODUTO
        FROM CTE_TRANSF_SAIDA
    ),
    CTE_CUSTO_DIA AS (
        SELECT /*+ MATERIALIZE */
            C.NROEMPRESA,
            C.SEQPRODUTO,
            C.DTAENTRADASAIDA,
            MAX(NVL(C.CMDIACUSLIQUIDOEMP, 0)) AS CUSTO_MEDIO_DIA
        FROM MRL_CUSTODIA C
        INNER JOIN CTE_PRODUTOS_LJS L
            ON L.NROEMPRESA = C.NROEMPRESA
           AND L.SEQPRODUTO = C.SEQPRODUTO
        WHERE C.DTAENTRADASAIDA <= TRUNC(:DT2)
        GROUP BY
            C.NROEMPRESA,
            C.SEQPRODUTO,
            C.DTAENTRADASAIDA
    ),
    CTE_CUSTO_ATUAL AS (
        SELECT /*+ MATERIALIZE */
            PE.NROEMPRESA,
            PE.SEQPRODUTO,
            CASE
                WHEN PE.SEQPRODUTO IS NOT NULL THEN (
                    NVL(PE.CMULTVLRNF, 0)
                    + NVL(PE.CMULTIPI, 0)
                    - NVL(PE.CMULTCREDICMS, 0)
                    + NVL(PE.CMULTICMSST, 0)
                    + NVL(PE.CMULTDESPNF, 0)
                    + NVL(PE.CMULTDESPFORANF, 0)
                    - NVL(PE.CMULTDCTOFORANF, 0)
                    - NVL(PE.CMULTCREDPIS, 0)
                    - NVL(PE.CMULTCREDCOFINS, 0)
                    - NVL(PE.CMULTVLRVERBA, 0)
                )
            END AS CUSTO_LIQ_ATUAL
        FROM MRL_PRODUTOEMPRESA PE
        INNER JOIN CTE_PRODUTOS_LJS L
            ON L.NROEMPRESA = PE.NROEMPRESA
           AND L.SEQPRODUTO = PE.SEQPRODUTO
    ),
    CTE_PRECO_VENDA AS (
        SELECT /*+ MATERIALIZE */
            S.NROEMPRESA,
            S.SEQPRODUTO,
            ROUND(
                AVG(
                    CASE
                        WHEN NVL(NULLIF(S.PRECOVALIDPROMOC, 0), S.PRECOVALIDNORMAL) > 0
                        THEN NVL(NULLIF(S.PRECOVALIDPROMOC, 0), S.PRECOVALIDNORMAL)
                    END
                ),
                2
            ) AS PRECO_PRATICADO
        FROM MRL_PRODEMPSEG S
        INNER JOIN CTE_PRODUTOS_LJS L
            ON L.NROEMPRESA = S.NROEMPRESA
           AND L.SEQPRODUTO = S.SEQPRODUTO
        GROUP BY
            S.NROEMPRESA,
            S.SEQPRODUTO
    ),
    CTE_CARGAS_TRANSF AS (
        SELECT /*+ MATERIALIZE */ DISTINCT
            NROEMPRESA,
            NROCARGA,
            SEQPESSOA,
            SEQPRODUTO
        FROM CTE_TRANSF_SAIDA
        WHERE NROCARGA IS NOT NULL
    ),
    CTE_PEDIDOS_CARGA AS (
        SELECT /*+ MATERIALIZE */
            CT.NROEMPRESA,
            CT.NROCARGA,
            CT.SEQPESSOA,
            CT.SEQPRODUTO,
            MAX(MV.NROPEDVENDA) AS NROPEDVENDA
        FROM CTE_CARGAS_TRANSF CT
        INNER JOIN MAD_PEDVENDA MV
            ON MV.NROEMPRESA = CT.NROEMPRESA
           AND MV.NROCARGA = CT.NROCARGA
           AND MV.SEQPESSOA = CT.SEQPESSOA
        INNER JOIN MSU_PSITEMEXPEDIDO PE
            ON PE.NROEMPRESAPEDVENDA = MV.NROEMPRESA
           AND PE.NROPEDVENDA = MV.NROPEDVENDA
           AND PE.SEQPRODUTO = CT.SEQPRODUTO
        GROUP BY
            CT.NROEMPRESA,
            CT.NROCARGA,
            CT.SEQPESSOA,
            CT.SEQPRODUTO
    )
    SELECT
        TO_CHAR(A.DTAEMISSAO, 'DD/MM/YYYY') AS DATA_EMISSAO,
        A.NOMEREDUZIDO AS EMPRESA_ORIGEM,
        A.LOJA_DESTINO,
        A.NUMERONF,
        A.SERIENF,
        A.CODGERALOPER AS CGO,
        A.APPORIGEM,
        A.NROCARGA,
        A.NROPEDVENDA,
        CASE
            WHEN A.NROPEDVENDA IS NOT NULL THEN 'COM PEDIDO'
            ELSE 'SEM PEDIDO'
        END AS VINCULO_PEDIDO,
        A.SEQPRODUTO AS COD_PRODUTO,
        A.DESCCOMPLETA AS DESCRICAO_PRODUTO,
        A.QUANTIDADE AS QTDE,
        A.VLR_UNIT_NF,
        A.CUSTO_LIQ_REF AS CUSTO_LIQ_DATA,
        A.PRECO_PRATICADO AS PRECO_VENDA_PRATICADO,
        ROUND(A.DIFERENCA_UNIT, 4) AS DIF_UNITARIA,
        ROUND(
            CASE
                WHEN A.DIFERENCA_UNIT IS NOT NULL THEN (A.DIFERENCA_UNIT * A.QUANTIDADE)
            END,
            2
        ) AS IMPACTO_TOTAL,
        CASE
            WHEN ABS(A.DIFERENCA_UNIT) <= 0.05 THEN 'OK - CUSTO CORRETO'
            WHEN A.PRECO_PRATICADO > 0 AND ABS(A.DIFERENCA_PRECO) <= 0.05
                THEN 'ERRO - FATURADO A PRECO DE VENDA'
            ELSE 'DIVERGENTE - VERIFICAR'
        END AS STATUS_AUDITORIA
    FROM (
        SELECT
            R.*,
            CASE
                WHEN R.VLR_UNIT_NF IS NOT NULL THEN (R.VLR_UNIT_NF - R.CUSTO_LIQ_REF)
            END AS DIFERENCA_UNIT,
            CASE
                WHEN R.PRECO_PRATICADO > 0 THEN (R.VLR_UNIT_NF - R.PRECO_PRATICADO)
            END AS DIFERENCA_PRECO
        FROM (
            SELECT
                T.DTAEMISSAO,
                T.NOMEREDUZIDO,
                NVL(ED.NOMEREDUZIDO, TO_CHAR(T.SEQPESSOA)) AS LOJA_DESTINO,
                T.NUMERONF,
                T.SERIENF,
                T.CODGERALOPER,
                T.APPORIGEM,
                T.NROCARGA,
                PC.NROPEDVENDA,
                T.SEQPRODUTO,
                T.DESCCOMPLETA,
                T.QUANTIDADE,
                T.VLR_UNIT_NF,
                PV.PRECO_PRATICADO,
                ROUND(
                    COALESCE(
                        NULLIF(
                            (
                                SELECT MAX(CD.CUSTO_MEDIO_DIA)
                                       KEEP (DENSE_RANK LAST ORDER BY CD.DTAENTRADASAIDA)
                                FROM CTE_CUSTO_DIA CD
                                WHERE CD.NROEMPRESA = T.NROEMPRESA
                                  AND CD.SEQPRODUTO = T.SEQPRODUTO
                                  AND CD.DTAENTRADASAIDA <= TRUNC(T.DTAEMISSAO)
                            ),
                            0
                        ),
                        CA.CUSTO_LIQ_ATUAL,
                        0
                    ),
                    4
                ) AS CUSTO_LIQ_REF
            FROM CTE_TRANSF_SAIDA T
            LEFT JOIN MAX_EMPRESA ED
                ON ED.NROEMPRESA = T.SEQPESSOA
            LEFT JOIN CTE_CUSTO_ATUAL CA
                ON CA.NROEMPRESA = T.NROEMPRESA
               AND CA.SEQPRODUTO = T.SEQPRODUTO
            LEFT JOIN CTE_PRECO_VENDA PV
                ON PV.NROEMPRESA = T.NROEMPRESA
               AND PV.SEQPRODUTO = T.SEQPRODUTO
            LEFT JOIN CTE_PEDIDOS_CARGA PC
                ON PC.NROEMPRESA = T.NROEMPRESA
               AND PC.NROCARGA = T.NROCARGA
               AND PC.SEQPESSOA = T.SEQPESSOA
               AND PC.SEQPRODUTO = T.SEQPRODUTO
        ) R
    ) A
    WHERE (
        (NVL(:NR2, 0) = 1 AND A.PRECO_PRATICADO > 0 AND ABS(A.DIFERENCA_PRECO) <= 0.05 AND ABS(A.DIFERENCA_UNIT) > 0.10)
        OR (NVL(:NR2, 0) = 2 AND A.NROPEDVENDA IS NULL AND A.PRECO_PRATICADO > 0 AND ABS(A.DIFERENCA_PRECO) <= 0.05 AND ABS(A.DIFERENCA_UNIT) > 0.10)
        OR (NVL(:NR2, 0) = 3 AND A.NROPEDVENDA IS NULL)
        OR (NVL(:NR2, 0) = 0 AND (NVL(:NR1, 0) > 0 OR ABS(A.DIFERENCA_UNIT) > 0.10))
    )
    ORDER BY
        A.DTAEMISSAO DESC,
        CASE
            WHEN A.DIFERENCA_UNIT IS NOT NULL THEN (ABS(A.DIFERENCA_UNIT) * A.QUANTIDADE)
        END DESC NULLS LAST,
        A.NUMERONF DESC
)