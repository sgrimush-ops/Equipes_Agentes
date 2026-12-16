# Aprendizado: Norma de Paletização WMS (Espécie de Endereço) no Consinco

## 1. Origem Real no Banco (`MAD_PRODESPENDERECO` + `MAD_ESPECIEENDERECO`)
- A tela **Espécie de Endereço** do Consinco (que exibe `APANHA`, `AVARIA`, `PULMAO`, `SELECAO INVERSA`, `Lastro`, `Altura`, `Normas Paletização`, `Est. Min.`) é alimentada pelas tabelas:
  - `MAD_PRODESPENDERECO` (`SEQPRODUTO`, `NROEMPRESA`, `CODESPECENDERECO`, `QTDEMBALAGEM`, `PALETELASTRO`, `PALETEALTURA`, `ESTQMINREPOSICAO`)
  - `MAD_ESPECIEENDERECO` (`CODESPECENDERECO`, `NROEMPRESA`, `DESCRICAO`)
- **Não existe coluna física pronta** de Norma de Paletização na `MAD_PRODESPENDERECO`. A tela calcula dinamicamente `PALETELASTRO * PALETEALTURA`.
- No ambiente atual (CD 15), os campos `PALETELASTRO` e `PALETEALTURA` da tabela `MRL_PRODEMPRESAWM` ficam zerados (`0`), portanto a fonte oficial é `MAD_PRODESPENDERECO`.

## 2. Regras de Performance e Segurança na Query
1. **Evitar Multiplicação de Linhas:** Um mesmo produto no CD possui múltiplas linhas em `MAD_PRODESPENDERECO` (uma por espécie de endereço e embalagem). Nunca faça `LEFT JOIN` direto sem `GROUP BY SEQPRODUTO` e filtro de espécie.
2. **CTE Materializada:** Isole em uma CTE com `/*+ MATERIALIZE */` cruzada com a base de produtos já filtrada (`PRODUTOS_BASE`), filtrando `MP.NROEMPRESA = 15` e `UPPER(ME.DESCRICAO) LIKE '%PULM%'`.
3. **Replicação para Lojas:** Como o cadastro de paletização fica no CD (`NROEMPRESA = 15`), ao cruzar a CTE no `SELECT` principal apenas por `SEQPRODUTO` (`LEFT JOIN NORMA_PALETIZACAO NP ON NP.SEQPRODUTO = PB.SEQPRODUTO`), todas as lojas recebem a informação de quantas unidades/caixas vêm em um palete sem impacto relevante de performance.

## 3. Impacto no Pipeline `abase.parquet`
- O script [1.0-data_base.py](file:///c:/Users/usr/Downloads/Equipes_Agentes/Aplicativos/import_querys/1.0-data_base.py) lê `abase.txt` dinamicamente e não depende de quantidade fixa de colunas.
- Os consumidores locais (`GAM`, `min_e_max`, `sem_venda`, `Apoio`) acessam colunas por nome e não por índice posicional, portanto novas colunas numéricas como `PALETIZACAO` são compatíveis.
