# Resumo dos Projetos - Pasta Aplicativos

Este documento serve como referência rápida para o sistema de agentes sobre os projetos que o usuário executa localmente. Ele mapeia os subdiretórios encontrados em `C:\Users\Alessandro.soares.BAKLIZI\Downloads\Todos_Projetos\Equipes_Agentes\Aplicativos\`.

## 1. BancoDadosSW
* **Propósito:** Conversão e extração de dados brutos provenientes de sistemas baseados em banco de dados/Totvs.
* **Principais Arquivos:** `convert_txt_to_excel.py`, arquivos de texto de origem (ex: `banco_de_dados_*.txt`).
* **Funcionamento:** Converte bases em `.txt` para arquivos Excel tabulados.

## 2. GAM (Gerenciador de Automações e Macros)
* **Propósito:** Aplicação de automação de interface com o usuário (RPA) com alta performance.
* **Principais Arquivos:** `main.py` (Interface Tkinter baseada em sequências JSON), e diversos scripts orientados à ação em `actions/*.py` e `core/*.py`.
* **Funcionalidades:** Possui dezenas de automações otimizadas (ex: Supply e Mix) com:
  - Baixa latência de execução e detecção robusta de colunas em inputs.
  - Logs de interface enriquecidos com descrições das planilhas e tracking visual em tempo real de itens faltantes.
  - `acao_digitar_pedido_CD_016.py`, `acao_digitar_pedido_supply.py`
  - **Módulos de calibração de clique e integração com Visão OpenCV.**
  - **Mapeamento de Lojas Inteligente:** Imunidade à formatação do Excel (zeros à esquerda).
  - **Matriz de Regras Estratégicas:** Suporte a grupos dinâmicos (**G, M, P**) via siglas na planilha para manutenção em massa.
  - **Exclusividade CD 15:** Inteligência de faturamento que bloqueia automaticamente os CDs 16 e 50 caso o 15 esteja selecionado como ativo.
  - **Hierarquia de Inativação:** Distinção entre **TI Global** (varejo) e **TI Total** (varejo + CDs).
  - **Detecção de Colunas Flexível:** Busca automática por sinônimos em cabeçalhos (Ex: 'Produto' ou 'Nome').
  - **Verificação Pós-F3:** Após salvar, verifica comprador via clipboard e corrige se necessário antes de avançar lojas.
  - **pynput obrigatório:** Todos os cliques calibrados usam `pynput.mouse.Controller` (nunca pyautogui) para evitar miss-clicks em ambientes multi-monitor.

## 3. Pendencias
* **Propósito:** Consolidação de relatórios fragmentados gerados por loja.
* **Principais Arquivos:** `consolidado.py`, `converter_pdfs.py`, `resumo.py`.
* **Funcionamento:** Pega múltiplos relatórios `.xlsx` (ex: `Loja *.xlsx`), concatena-os através do Pandas e gera um `consolidado.csv` final ordenado.

## 4. consumo
* **Propósito:** Conversão para formato estruturado columnar (Parquet).
* **Principais Arquivos:** `ap.py`, `check_parquet.py`.
* **Funcionamento:** Lê bases de consumo Excel e converte para `consumo.parquet` visando desempenho de dados massivos.

## 5. cruzamento
* **Propósito:** Núcleo de cruzamento inteligente baseando-se em bases Parquet.
* **Principais Arquivos:** `ap.py`, `processamento.py`, `consulta_codigo.py`, `update_gerencial_v2.py`.
* **Funcionamento:** Lê `.parquet` do diretório `bd` e efetua conciliações gerenciais organizadas.

## 6. mix
* **Propósito:** Trabalha estritamente com dados do Mix de produtos/lojas de forma integrada.
* **Principais Arquivos:** `convert_to_parquet.py`, `inspect_parquet.py`.
* **Funcionamento:** Transformação dos dados do Mix de produtos em `.parquet`.

## 7. ruptura
* **Propósito:** Análise de rupturas e geração inteligente de Dashboards Dinâmicos baseados no Mix ativo das filiais.
* **Principais Arquivos:** `rp.py` (Execução Principal), `gerar_dashboard_comprador.py`.
* **Funcionamento:** Lê a tabela `query.parquet`. Classifica a "Culpa" da ruptura entre [CD] vs [Loja]. Consolida métricas em um painel HTML **No-Server (<10MB)**, interativo e autossuficiente (JSON embutido), com filtros dinâmicos via JavaScript (Loja e Comprador) e geração automática de **snapshots históricos** diários para rastreabilidade de performance.

## 8. import_querys (Pipeline de Dados e Sincronização)
* **Propósito:** Núcleo de ingestão e sincronização de dados mestres (EAN, DUN, Estoque, Venda) com Google Sheets e AppSheet.
* **Principais Arquivos:** `barras.py`, `sync_google_sheet.py`, `sync_appsheet.py`, `1-data_query.py`.
* **Funcionamento:** 
  - **barras.py:** Lê `ean_dun.txt` (4 colunas), saneia EAN/DUN para inteiro puro, filtra produtos ativos e salva em `ean_dun.parquet`.
  - **sync_google_sheet.py:** Envia dados filtrados para Google Sheets, forçando EAN/DUN como **Texto** (preserva zeros à esquerda).
  - **1-data_query.py:** Prepara e envia os arquivos `.parquet` para o servidor remoto.
* **Regra Crítica:** Dataset deve ser filtrado para produtos ativos (Estoque > 0 ou Venda Recente) antes do upload para evitar erro `exceeds grid limits`.

## 9. integracao_google
* **Propósito:** Orquestração de autenticação OAuth2 para serviços Google.
* **Principais Arquivos:** `autenticacao_google.py`, `modulo_drive.py`, `modulo_gmail.py`.
* **Funcionamento:** Mantém a autenticação persistente via `token.json` e fornece wrappers para manipulação de arquivos e e-mails.

## 10. export / temporario / trabalho
* **Propósito:** Diretórios auxiliares para exportação final ou arquivos `tmp`.

## 11. gerenciamento_sql
* **Propósito:** Ambiente assistido para estruturação e geração de queries (Oracle SQL) para o ERP TOTVS Consinco.
* **Principais Arquivos:** `ap.py`, `dicionario_consinco.json` e a hierarquia da pasta `querys/`.
* **Funcionamento:** O usuário aciona o agente neste diretório fornecendo filtros e lógicas. O agente utiliza a skill `gerar_consultas_consinco` e o dicionário de dados local para formatar queries de acordo com o padrão TOTVS Consinco.
  - **Sucesso (V4.3):** Validado o template `abc_vendas_subgrupo.sql` com agregação de rede (14 lojas) e exclusão blindada via `NOT EXISTS`.



## 14. min_e_max
* **Propósito:** Cálculo e parametrização de estoques mínimos e máximos da rede.
* **Principais Arquivos:** `1-min_max.py`, `2-incluir_excecao.py`, `excecoes_dias_seguranca.json`, `acao_ajustar_estoque.py`, `acao_preparar_manual_supply.py`, e subpasta `Redefinir_Capacidades/`.
* **Funcionamento:** Lógica para garantir a fluidez do abastecimento baseando-se em vendas e coberturas.
* **Exceções de Dias de Segurança (`excecoes_dias_seguranca.json` + `2-incluir_excecao.py`):** Suporta regras por `lojas` (`["*"]` para todas, aceitando `"todas"`/`"todos"` em minúsculas no `2-incluir_excecao.py`), `departamento`, `prefixos` (iniciais da descrição, ex.: `["VH"]`, `["SARDI"]`, `["ATUM"]`), `termos_todos` e `termos_excluir`.
* **Regra Crítica (Min/Max):** As colunas de Min/Max no Consinco são **baseadas em CAIXAS** (unidade de embalagem), não em unidades avulsas. Ao comparar estoque disponível (em unidades) com Min/Max, SEMPRE converta para a mesma unidade multiplicando Min/Max pelo fator da embalagem (`EMBL_COMPRA`). Nunca compare unidades vs caixas diretamente.
* **Filtro Multi-Lojas e Formatação:** Entrada de lojas suporta múltiplos formatos e zeros à esquerda (ex: `01, 02, 03`). A extração utiliza Regex numérico e deduplicação de inteiros, com filtragem via `.isin()`.
* **Opção de Relatório Recomendada:** O padrão operacional foca em `[1] APENAS sugestões para AUMENTAR`, prevenindo rupturas imediatas de gôndola.

## 15. Apoio (Painel Unificado de Apoio Operacional)
* **Propósito:** Hub gráfico desktop (Tkinter moderno com identidade visual do GAM) para orquestração da cadeia de suprimentos e execução simplificada de pipelines.
* **Principais Arquivos:** `app_apoio.py`, `iniciar_apoio.bat`, `README.md`.
* **Funcionalidades Principais:**
  - **1º Botão (Importação de Dados):** Executa `Aplicativos/import_querys/1-data_query.py` com streaming assíncrono de logs em tempo real (`PYTHONUNBUFFERED=1`).
  - **2º Botão (Cálculo de Mínimo e Máximo):** Executa `Aplicativos/min_e_max/1-min_max.py` com diálogo modal para seleção de lojas e filtros (`[1] Aumentar (Recomendado)`). Ao término, abre automaticamente a planilha de digitação de pedidos (`GAM/bd_saida/digitar.xlsx`) e o relatório de ajuste (`ajustepp.xlsx`).
  - **3º Botão (Capacidade):** Abre diretamente a planilha `Aplicativos/min_e_max/capacidade.xlsx` no Excel.
  - **4º Botão (Handover GAM):** Dispara `Aplicativos/GAM/gam.py` em processo desacoplado (`DETACHED_PROCESS`) e fecha a janela do Painel de Apoio com encerramento limpo.
  - **Console Interativo Bidirecional:** Captura de prompts interativos com barra de envio de comandos ao stdin do processo em execução.

## 16. min_e_max/Redefinir_Capacidades
* **Propósito:** Submódulo complementar do `min_e_max` para reconstruir e ampliar a cobertura de `CAPACIDADE_GONDOLA` combinando média por porte de loja (`P`, `M`, `G`) com análise semântica via **ISMA GPU**.
* **Principais Arquivos:** `gerar_capacidades.py`, `preencher_capacidade_isma.py`, `README.md`, `capacidade.xlsx`, `isma_matches_capacidade.xlsx`.
* **Funcionamento:**
  - `gerar_capacidades.py`: Lê `import_querys/query.parquet` e `min_e_max/capacidade.xlsx`, mantém apenas as 14 lojas de venda (exclui CDs `15, 16`), elimina produtos em `<= 3` lojas e preenche lacunas pela média do porte (`P=[1,4,5,7]` com `PP=1` `-20%`; `M=[8,13,14]`; `G=[2,3,6,11,12,17,18]` com `GG=3` `+10%`).
  - `preencher_capacidade_isma.py`: Para produtos 100% vazios, pré-filtra candidatos por `(DEPARTAMENTO, GRAMAGEM, RANK, PALAVRA1)`, envia lotes ao **ISMA GPU** (`executor_ia.chamar_isma`) para validar equivalência real ao consumidor e copia capacidades loja a loja + média `P/M/G`, registrando auditoria em `isma_matches_capacidade.xlsx`.
* **Compatibilidade:** A saída usa obrigatoriamente a coluna `EMPRESA` (junto com `CODIGO_PRODUTO` e `CAPACIDADE_GONDOLA`), pronta para substituir `Aplicativos/min_e_max/capacidade.xlsx` no `1-min_max.py`.

---
> **Nota de Contexto:** Estes projetos seguem `rules.md` e `AGENTS.md` deste ecossistema (usam Pandas, SQLAlchemy, PostgreSQL, ReportLab, Parquet e automação via GAM).

