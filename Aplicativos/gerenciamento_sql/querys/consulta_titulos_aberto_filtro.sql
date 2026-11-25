SELECT
    A.SEQTITULO,
    A.SEQPESSOA,
    A.NOMERAZAO,
    A.NROEMPRESA,
    A.NROBANCO,
    A.NOMEAGENCIA,
    A.CODESPECIE,
    A.NROTITULO,
    A.SERIETITULO,
    A.NROPARCELA,
    TO_CHAR(A.DTAEMISSAO, 'DD/MM/YY') AS DTAEMISSAO,
    TO_CHAR(A.DTAPROGRAMADA, 'DD/MM/YY') AS DTAPROGRAMADA,
    A.PRAZOEFETIVO,
    A.SITCREDITO,
    A.SITJURIDICA,
    A.DIASATRASO,
    A.VLRMULTA,
    A.VLRJUROS,
    A.VLRORIGINAL,
    A.VLREMABERTO,
    A.VLRDESCFIN,
    A.VLRDESCFINDISP,
    A.DTAVIAGEM,
    A.NROCARGA,
    A.CODBARRA,
    TO_CHAR(A.DTAMOVIMENTO, 'DD/MM/YY') AS DTAMOVIMENTO,
    A.IMPLETRAA,
    A.IMPLETRAP,
    A.VLRTAXAS,
    A.PCTDESCFINANC,
    0 AS VLR_ZERO,
    SUBSTR(
        (SELECT
            C5_COMPLEXIN.C5INSTRING(
                CAST(
                    COLLECT(
                        B.APELIDO
                    ) AS c5instrtable
                ),
                ', ',
                1,
                15
            )
        FROM
            MAX_COMPRADOR B
        WHERE
            B.SEQCOMPRADOR IN (
                SELECT
                    C.SEQCOMPRADOR
                FROM
                    FI_TITCOMPRADOR C
                WHERE
                    C.SEQTITULO = A.SEQTITULO
            )
        ),
        1,
        250
    ) AS APELIDO,
    A.SEQDEPOSITARIO || ' - ' || A.DEPOSITARIO AS DEPOSITARIO
FROM
    FIV_TITULOS_EM_ABERTO A
WHERE
    A.OBRIGDIREITO = 'D'
    AND A.CODIGOFATOR IS NULL
    AND A.NROEMPRESAMAE IN (
        SELECT DISTINCT P.NROEMPRESAMAE
        FROM FI_PARAMETRO P
        WHERE P.NROEMPRESA IN (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 50, 900)
    )
    AND A.NROEMPRESA IN (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 50, 900)
    AND A.DTAPROGRAMADA >= TRUNC(:DT1)
    AND A.DTAPROGRAMADA < TRUNC(:DT2) + 1
    AND (NVL(TO_NUMBER(:NR1), 0) = 0 OR A.SEQPESSOA = TO_NUMBER(:NR1))
    AND (NVL(TRIM(:LT1), 'TODOS') IN ('TODOS', '0', '') OR INSTR(',' || UPPER(REPLACE(:LT1, ' ', '')) || ',', ',' || UPPER(TRIM(A.CODESPECIE)) || ',') > 0)
    AND (NVL(TRIM(:LS1), 'TODAS AS REDES') IN ('TODOS', '0', ' TODAS AS REDES', 'TODAS AS REDES') OR EXISTS (
        SELECT 1
        FROM
            GE_REDEPESSOA RP
        INNER JOIN
            GE_REDE R ON R.SEQREDE = RP.SEQREDE
        WHERE
            RP.SEQPESSOA = A.SEQPESSOA
            AND UPPER(TRIM(R.DESCRICAO)) = UPPER(TRIM(:LS1))
    ))
    AND (NVL(TRIM(:LS2), '0 - TODOS') IN ('0 - TODOS', 'TODOS', '0', '') OR EXISTS (
        SELECT 1
        FROM
            FI_TITCOMPRADOR TC
        WHERE
            TC.SEQTITULO = A.SEQTITULO
            AND TC.SEQCOMPRADOR = TO_NUMBER(SUBSTR(:LS2, 1, INSTR(:LS2, ' - ') - 1))
    ))
ORDER BY
    A.DTAPROGRAMADA,
    A.SEQTITULO,
    A.NOMERAZAO