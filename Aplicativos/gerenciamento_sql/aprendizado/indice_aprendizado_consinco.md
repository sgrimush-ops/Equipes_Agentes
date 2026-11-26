# Indice Mestre de Aprendizado Consinco

## Objetivo
Este indice organiza os arquivos uteis da pasta `aprendizado` por assunto, para consulta rapida por agentes e manutentores.

## Comece Por Aqui
- `guia_util_consinco.md`: visao geral do que deve ser mantido e do que e estrutural no projeto.
- `catalogo_tabelas_uteis_consinco.md`: catalogo consolidado das tabelas, categorias e regras-base do ambiente.
- `roteiro_investigacao_consinco.md`: caminho rapido por tipo de problema (margem, custo, estoque, venda, categoria, fornecedor e performance).

## Regras Operacionais de SQL
- `regras_imutaveis_sql.md`: regras que nao devem ser quebradas em queries do Consinco.
- `aprendizado_otimizacao_ctes_materialize.md`: guia obrigatorio de performance sobre CTEs com hint /*+ MATERIALIZE */, funcoes analiticas e bypass de validacao (SELECT Fantasma), proibindo fallbacks sem CTE.
- `aprendizado_erro_sql.md`: licoes de validacao de dicionario, tipos e joins.
- `aprendizado_filtros_categorias_embalagem.md`: filtros seguros de categoria, divisao e embalagem.
- `aprendizado_filtros_formatacao_faturamento.md`: boas práticas de filtro único (LS sem NR redundante), ordenação correta com formatação monetária (TO_CHAR) e filtros de lista de texto (LT via INSTR).
- `aprendizado_ordenacao_texto_vs_numero_e_filtros_hierarquia.md`: guia sobre a armadilha de ordenação alfabética em aliases formatados com `TO_CHAR`, ordenação por agregação numérica, extração/exibição de Nível 5 (`SUBGRUPO`) e listas `LSx` com `0 - TODOS` (e validador `ORDER BY 1`).
- `aprendizado_compras_transferencias_segregadas.md`: separacao e segregacao tecnica de compras de fornecedores (recebimento) e transferencias internas (CD e expedicao).
- `aprendizado_pendencias_transferencia_recebimento_fantasma.md`: logica de performance, joins (SEQNF vs SEQNOTAFISCAL) e tratamento de notas de transferencia pendentes ("Ped Receber") antigas.
- `aprendizado_pedidos_suprimento_transferencia_status.md`: arquitetura de pedidos de transferencia (MSU_PEDIDOSUPRIM vs MSU_PSITEMRECEBER), soberania do status do item sobre a capa, tratamento de data de expedicao nula e contorno do corte de caracteres em listas LS1 no Delphi (Constantes da Lista e CAST SYS.ODCIVARCHAR2LIST).
- `aprendizado_auditoria_compras_devolucoes_trocas.md`: tratamento de trocas/devolucoes como deducoes, capturas unificadas (Entrada vs Saida), filtros globais em rankings e rastreio de NFs referenciadas em devolucoes via `:LT1` no `HAVING` (Fornecedor vs Transportadora).
- `aprendizado_estoque_em_transito.md`: desmistificacao da coluna QTDTRANSITO enganosa e a rota correta via MSU_PSITEMRECEBER para encontrar estoques rodando no caminhao.
- `aprendizado_filtros_consulta_criacao.md`: guia sobre criacao de filtros antes do Run no Totvs Consinco (Var-F7, LT1, LS1, NR1, DT1).
- `aprendizado_abc_vendas_formato_comprador_filtros.md`: regras praticas de filtros e corte por quantidade (`NR1`) em subqueries previas antes de joins pesados.
- `aprendizado_auditoria_precos_promocoes.md`: como espelhar a tela nativa de histórico via `MAD_PRODLOGPRECO`, a mecânica do registro automático zero para fim de promoção e o efeito cascata de defasagem de preço base.
- `aprendizado_acordos_verbas_financeiro_sellout.md`: arquitetura de fechamento financeiro em 2 níveis (Acordo + Produto) para monitor de acordos e verbas (`MSUV_ACORDOPROMOC` e `FI_TITULO`), fidelidade literal aos status do ERP (`Aprovado`, `Financeiro`, `Direito`, `Quitado`), regra estrita de quitação financeira real (NF de compra Sell-In não é quitação), isolamento estrito entre filiais e matriz, e resolução de erros ORA-00979, ORA-00904, ORA-00937 e ORA-00936.
- `aprendizado_acordos_verbas_movimentacao_parcelas.md`: guia definitivo anti-erros de SQL no Consinco (resolução de ORA-00936 em expressões CASE com operadores aritméticos externos, prevenção de ORA-01790 por desalinhamento em UNION ALL, contorno de CONNECT BY com INSTR em binds `:LT3`, compatibilidade com Var - F7, exibição única de valores totais por acordo via `RN_ACORDO = 1` para bater soma de Excel, arquitetura de desduplicação em `FI_TITOPERACAO` com expurgo coordenado das Operações 16 e 18 quando existirem baixas e valor financeiro zerado para títulos abertos, arquitetura cross-company para acordos na matriz e títulos baixados na filial via `SEQPROCESSO` com tag de auditoria `[Lj X]`, e prevenção de ORA-00904 por aliases no mesmo SELECT e Erro nº 0 por ponto e vírgula no parser).
- `aprendizado_auditoria_acordos_centralizados_e_cancelados.md`: auditoria de acordos comerciais vs financeiro no Totvs Consinco; arquitetura de vinculação de títulos faturados e centralizados na Loja 3 (Matriz/Centralizadora) para acordos rateados por filial através de correlação matemática exata por valor nominal (`ABS(VLRORIGINAL - VLRACORDO) < 0.05` e parcelas) evitando ambiguidade; papel do relatório como auditoria contábil ativa para identificar títulos cancelados indevidamente no Contas a Receber (`T.SITUACAO != 'C'`) ou pendentes de emissão.
- `aprendizado_otimizacao_subquery_compradores_ativos_fornecedor.md`: resolução de travamentos e lentidões superiores a 1 hora em buscas globais ("Todos" / :NR1 = 0) causados por explosão combinatória com MRL_PRODUTOEMPRESA e LISTAGG, aplicando pré-redução de famílias ativas em CTEs materializadas (/*+ MATERIALIZE */).
- `aprendizado_comparativo_estoque_wms_vs_erp_e_expurgo_departamentos.md`: arquitetura completa do comparativo de estoque WMS vs ERP Comercial (bypass do bloqueio LOG0085), apuração de recebimento e separação em trânsito, granularidade FULL OUTER JOIN, contorno de truncamento Delphi em listas LSx, expurgo dinâmico LT2 imune a acentos/espaços e prevenção de erros ORA-00904.
- `aprendizado_piramide_afunilamento_filtros_iniciais.md`: regra de ouro da pirâmide de afunilamento e pesquisa inteligente inicial (códigos de produtos/fornecedores/lojas e expurgos de departamentos de não-venda/perecíveis sempre no topo da pirâmide antes de varrer `MRL_CUSTODIA`, inclusão obrigatória do Nível 2 na hierarquia mercadológica e Curva ABC particionada por departamento via `PARTITION BY DEPARTAMENTO`).
- `aprendizado_pedidos_pendentes_status_entrega_e_combobox_delphi.md`: prevenção de truncamento de 3 letras em ComboBox Delphi no Consinco (solução DECODE + CONNECT BY LEVEL em <=145 chars), prevalência do status do item (MSU_PSITEMRECEBER.STATUSITEM) sobre a capa do pedido e regras de classificação de status de entrega (TOT_ATEND, ATEND_PARC, NÃO_ATENDIDO, ATRASO, AGUARDANDO).
- `aprendizado_auditoria_descontos_pdv_fiscal_monitor.md`: arquitetura completa de auditoria de descontos no PDV (Manual/Fiscal de Caixa via `CONSINCOMONITOR.TB_LOGSEGURANCAPDV` vs. Automático/Sistema via `CONSINCO.MFL_DFITEMACRESCDESCTO` + `MFL_TIPOACRESCDESCTO`), identificação do Fiscal autorizador (`GE_USUARIO`), auto-liberação (`Operador = Fiscal`), expurgo de itens abortados/cancelados (`STATUSCF != 'C'`) e nomes oficiais de colunas (`CF.CODPRODUTO`, `T.TIPOACRESCDESCTO`, `AD.VALOR`).
- `aprendizado_troco_solidario_pdv_monitor.md`: arquitetura e ranking de arrecadação de Troco Solidário por Operadora de Caixa e Instituição de Caridade no PDV via fonte primária exclusiva (`CONSINCOMONITOR.TB_DOCTOTROCOSOLIDARIO` + `TB_DOCTO` + `TB_DOCTOPAGTO` - `TB_DOCTOESTORNO`), prevenção de duplicidade com a Tesouraria (`FI_TSMOVENTRADAOUTROSOPER`) e prevenção de `ORA-00904` (`NROEMPRESA` vs `NROEMPRESAERP`).
- `aprendizado_descontos_incentivo_parceiros_mercafacil.md`: rastreio de descontos por incentivo no PDV (`SEQTIPOACRESCDESCTO = 21`, `CODPARCEIRO`/`SEQDESTINO = 1030` -> `TB_DESTINOEXPORTACAO` = `MERCAFACIL`), diferença entre `NUMERODF` (COO na `MFL_CUPOMFISCAL` vs NFC-e na `MFL_DOCTOFISCAL`), armadilha de coincidência de ID com `GE_PESSOA`, fluxo via API em tempo real sem tabela pré-importada e colunas confirmadas sem `ORA-00904`.


## Arquitetura do Consinco e do BI
- `arquitetura_monitor_consico_totvs.md`: fluxo real das telas Consinco e uso de `SEQCONSULTA`.
- `aprendizado_curva_abc_lucratividade.md`: como o Consinco calcula ABC, lucratividade e margem com funcoes nativas e tabelas BI.
- `aprendizado_configuracoes_comerciais_fornecedor.md`: estrutura das regras de negocio, prazos de pagamento, forma de pagamento e restricoes sintaticas (Inline View vs CTE) em consultas do modulo de fornecedores.
- `aprendizado_vendas_mrl_custodia.md`: descoberta critica provando que `MRL_CUSTODIA` (e nao `MRL_PRODVENDADIA`) e a fonte oficial consolidada de vendas no Consinco.
- `aprendizado_performance_vendas_mrl_custodia_vs_documentos_fiscais.md`: padrao oficial de alta performance para vendas via `MRL_CUSTODIA` (VLRTOTALVDA/QTDVDA), eliminando leituras de documentos fiscais e unificando rotas de saida.

## Modelos de Consulta e Calculo
- `referencia_abc_vendas_consico.sql`: exemplo de query ABC de vendas.
- `modelo_calculos_custos_consinco.sql`: referencia de campos de custo, estoque e metricas relacionadas.
- `modelo_calculos_vendas_varejo_consinco.sql`: referencia das metricas de `MBI_TABCVAREJO`.
- `modelo_calculos_cliente_distrib_consinco.sql`: referencia das metricas de `MBI_TABCDISTRIB`.
- `aprendizado_grade_pedido_lojas_pivoteamento.md`: arquitetura para consultas de grade horizontal por loja (Venda, Estoque e Linha de Compra) com pivoteamento em CTEs independentes.
- `aprendizado_relatorios_grade_pedidos_pivoteados.md`: padrao ouro para relatorios em grade pivoteada com linha 0 de cabecalho (`UNION ALL`) para exibir o numero dos pedidos sem misturar strings no grid numérico.
- `aprendizado_simulador_precificacao_otimizacao_plsql.md`: guia de arquitetura para simuladores de precificação/margem condensados por produto, regras para expurgar transferências em custos brutos (`MAX`), e otimização extrema de performance chamando funções PL/SQL após a agregação SQL.
- `regra_homologada_max0147_preco_sugerido_margem_realizada.md`: regra homologada com formulas obrigatorias e caso validado para o simulador de precificacao MAX0147 (Margem Objetiva, Preco Sugerido e Margem Realizada).
- `aprendizado_precos_dia_e_comprador.md`: regras e query canônica para consulta de preços vigentes (normal, promocional e praticado via NVL/NULLIF em MRL_PRODEMPSEG) com filtro LS1 por Comprador.

## Regras Especificas do Projeto
- `regras_consolidadas_abc_vendas_subgrupo.md`: regras finais da query `abc_vendas_subgrupo` e da variante de 40 dias.

## Ordem Recomendada de Consulta
1. Ler `guia_util_consinco.md` para contexto geral.
2. Ler `catalogo_tabelas_uteis_consinco.md` para identificar tabelas e regras do ambiente.
3. Ler `roteiro_investigacao_consinco.md` para escolher o fluxo por tipo de problema.
4. Ler `regras_imutaveis_sql.md` antes de editar qualquer SQL.
5. Ler o arquivo especifico do tema: arquitetura, custo, varejo, distribuicao ou regra do relatorio alvo.

## Convencao de Uso
- Antes de criar ou alterar query, validar primeiro se a tabela/coluna ja esta documentada.
- Para relatorios Consinco, preferir bases `MBI_` e `MBIX_` quando o calculo nativo ja existir.
- Para manutencao da ABC por subgrupo, usar primeiro `regras_consolidadas_abc_vendas_subgrupo.md`.
