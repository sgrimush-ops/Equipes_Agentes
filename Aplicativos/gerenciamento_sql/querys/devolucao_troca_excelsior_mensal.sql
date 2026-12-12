SELECT TIPO,
       NROEMPRESA,
       NOMEREDUZIDO,
       NUMERONF,
       DATA_EMISSAO,
       CODGERALOPER,
       VLR_DEVOLUCAO_802,
       VLR_TROCA_860,
       VLR_TOTAL,
       OBSERVACAO
FROM (
    WITH REDE_EXCELSIOR AS (
        SELECT /*+ MATERIALIZE */ DISTINCT P.SEQPESSOA
        FROM GE_PESSOA P
        LEFT JOIN GE_REDEPESSOA RP
            ON RP.SEQPESSOA = P.SEQPESSOA
        LEFT JOIN GE_REDE R
            ON R.SEQREDE = RP.SEQREDE
        WHERE UPPER(NVL(R.DESCRICAO, ' ')) LIKE '%EXCELSIOR%'
           OR UPPER(NVL(P.NOMERAZAO, ' ')) LIKE '%EXCELSIOR%'
    ),
    NOTAS_DEVOLUCAO AS (
        SELECT /*+ MATERIALIZE */
               N.NROEMPRESA,
               E.NOMEREDUZIDO,
               N.NUMERONF,
               TRUNC(N.DTAEMISSAO) AS DTAEMISSAO,
               TRUNC(N.DTAEMISSAO, 'MM') AS MES_REF,
               N.CODGERALOPER,
               SUM(
                   CASE
                       WHEN N.CODGERALOPER = 802 THEN (NVL(I.VLRITEM, 0) + NVL(I.VLRIPI, 0) + NVL(I.VLRICMSST, 0))
                       ELSE 0
                   END
               ) AS VLR_DEVOLUCAO_802,
               SUM(
                   CASE
                       WHEN N.CODGERALOPER = 860 THEN (NVL(I.VLRITEM, 0) + NVL(I.VLRIPI, 0) + NVL(I.VLRICMSST, 0))
                       ELSE 0
                   END
               ) AS VLR_TROCA_860,
               SUM(
                   CASE
                       WHEN I.VLRITEM IS NULL
                        AND I.VLRIPI IS NULL
                        AND I.VLRICMSST IS NULL THEN 0
                       ELSE (NVL(I.VLRITEM, 0) + NVL(I.VLRIPI, 0) + NVL(I.VLRICMSST, 0))
                   END
               ) AS VLR_TOTAL,
               MAX(
                   COALESCE(
                       NULLIF(TRIM(I.OBSERVACAO), ''),
                       NULLIF(TRIM(N.OBSERVACAOLF), '')
                   )
               ) AS OBSERVACAO
        FROM MLFV_BASENFE N
        INNER JOIN MFLV_BASEDFITEM I
            ON I.NROEMPRESA = N.NROEMPRESA
           AND I.SEQNF = N.SEQNF
           AND I.TIPNOTAFISCAL = N.TIPNOTAFISCAL
        INNER JOIN REDE_EXCELSIOR F
            ON F.SEQPESSOA = N.SEQPESSOA
        LEFT JOIN MAX_EMPRESA E
            ON E.NROEMPRESA = N.NROEMPRESA
        WHERE N.TIPNOTAFISCAL = 'S'
          AND I.TIPNOTAFISCAL = 'S'
          AND N.CODGERALOPER IN (802, 860)
          AND I.CODGERALOPER IN (802, 860)
          AND NVL(N.STATUSNF, 'A') <> 'C'
          AND NVL(I.STATUSITEM, 'V') <> 'C'
          AND N.NROEMPRESA IN (1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 16, 17, 18)
          AND N.DTAEMISSAO >= TRUNC(:DT1)
          AND N.DTAEMISSAO < TRUNC(:DT2) + 1
          AND I.DTAEMISSAO >= TRUNC(:DT1)
          AND I.DTAEMISSAO < TRUNC(:DT2) + 1
        GROUP BY N.NROEMPRESA,
                 E.NOMEREDUZIDO,
                 N.NUMERONF,
                 TRUNC(N.DTAEMISSAO),
                 TRUNC(N.DTAEMISSAO, 'MM'),
                 N.CODGERALOPER
    )
    SELECT CAST('NF' AS VARCHAR2(20)) AS TIPO,
           NROEMPRESA,
           NOMEREDUZIDO,
           NUMERONF,
           TO_CHAR(DTAEMISSAO, 'DD-MM-YY') AS DATA_EMISSAO,
           CODGERALOPER,
           VLR_DEVOLUCAO_802,
           VLR_TROCA_860,
           VLR_TOTAL,
           OBSERVACAO,
           1 AS ORDEM_GERAL,
           MES_REF,
           1 AS ORDEM_MES,
           DTAEMISSAO AS DTA_ORDEM
    FROM NOTAS_DEVOLUCAO
    UNION ALL
    SELECT 'SUBTOTAL ' || TO_CHAR(MES_REF, 'MM/YYYY') AS TIPO,
           TO_NUMBER(NULL) AS NROEMPRESA,
           CAST(NULL AS VARCHAR2(40)) AS NOMEREDUZIDO,
           TO_NUMBER(NULL) AS NUMERONF,
           TO_CHAR(MES_REF, 'MM/YYYY') AS DATA_EMISSAO,
           TO_NUMBER(NULL) AS CODGERALOPER,
           SUM(VLR_DEVOLUCAO_802) AS VLR_DEVOLUCAO_802,
           SUM(VLR_TROCA_860) AS VLR_TROCA_860,
           SUM(VLR_TOTAL) AS VLR_TOTAL,
           CAST(NULL AS VARCHAR2(500)) AS OBSERVACAO,
           1 AS ORDEM_GERAL,
           MES_REF,
           2 AS ORDEM_MES,
           TRUNC(MES_REF) AS DTA_ORDEM
    FROM NOTAS_DEVOLUCAO
    GROUP BY MES_REF
    UNION ALL
    SELECT CAST('TOTAL GERAL' AS VARCHAR2(20)) AS TIPO,
           TO_NUMBER(NULL) AS NROEMPRESA,
           CAST(NULL AS VARCHAR2(40)) AS NOMEREDUZIDO,
           TO_NUMBER(NULL) AS NUMERONF,
           CAST(NULL AS VARCHAR2(20)) AS DATA_EMISSAO,
           TO_NUMBER(NULL) AS CODGERALOPER,
           NVL(SUM(VLR_DEVOLUCAO_802), 0) AS VLR_DEVOLUCAO_802,
           NVL(SUM(VLR_TROCA_860), 0) AS VLR_TROCA_860,
           NVL(SUM(VLR_TOTAL), 0) AS VLR_TOTAL,
           CAST(NULL AS VARCHAR2(500)) AS OBSERVACAO,
           2 AS ORDEM_GERAL,
           TO_DATE('31/12/2999', 'DD/MM/YYYY') AS MES_REF,
           3 AS ORDEM_MES,
           TO_DATE('31/12/2999', 'DD/MM/YYYY') AS DTA_ORDEM
    FROM NOTAS_DEVOLUCAO
)
ORDER BY ORDEM_GERAL, MES_REF, ORDEM_MES, NROEMPRESA, DTA_ORDEM, NUMERONF