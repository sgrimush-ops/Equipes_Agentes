# Aprendizado Consolidado: Conciliação Tesouraria (`FI_TSMOVTOOPEDETALHE`) e Estoque por Local (`MRL_PRODUTOEMPRESA` vs `MRL_CUSTODIA`)

## 1. Tesouraria: `CODMOVIMENTO` compartilhado por múltiplos `TIPO`s (`FI_TSCODMOVIMENTO`)
* **Cenário:** Na conciliação `Vendas Comercial X Fiscal X Tesouraria.sql` (Loja 3, PDV 16, `04/12/2026`), o `VLR_TES` acusou diferença de `929,70` abaixo do `VLR_PDV` (`45.842,97` vs `44.913,27`).
* **Causa Raiz:** A query subtraía de `SUM(FI_TSMOVTOOPERADOR.TOTAL)` todos os registros de `FI_TSMOVTOOPEDETALHE` com `CODMOVIMENTO IN (4, 10)`. Porém, na `FI_TSCODMOVIMENTO` da empresa, o código `4` é compartilhado por três `TIPO`s distintos (com `CODESPECIE` nulo):
  * `4 / DIN` (`DINHEIRO 3`)
  * `4 / CAN` (`CANCELAMENTOS`)
  * `4 / CHP` (`CHEQUE A PRAZO`)
  * `10 / OUT` (`DESCONTOS`)
* **Solução Obrigatória:** Ao abater cancelamentos/descontos de `FI_TSMOVTOOPERADOR.TOTAL`, excluir explicitamente `TIPO = 'CHP'` (`AND b.Codmovimento IN (4, 10) AND b.Tipo <> 'CHP'`), pois Cheque a Prazo é recebimento válido no fechamento de caixa.

## 2. Estoque Histórico (`MRL_CUSTODIA`) vs. Posição Atual por Local (`MRL_PRODUTOEMPRESA`)
* **`MRL_CUSTODIA`** consolida o estoque histórico diário (`QTDESTQINICIAL + QTDENTRADA - QTDSAIDA` e `CMDIACUSLIQUIDOEMP`), sendo a fonte oficial para séries mensais de `ESTQ_INICIAL_VLR`, `ESTQ_FINAL_VLR`, `ESTQ_MEDIO_VLR`, `GIRO_ESTOQUE` e `MEDIA_PERMANENCIA_DIAS` (incluindo mercadorias em transferência interna para troca). Ela não separa saldos por local.
* **`MRL_PRODUTOEMPRESA`** separa o saldo por local (`ESTQLOJA`, `ESTQDEPOSITO`, `ESTQTROCA`, `ESTQOUTRO`, `ESTQALMOXARIFADO`), porém armazena **apenas a fotografia do momento atual** (sem histórico por data). Não deve ser usada para gerar fechamentos de meses passados nem misturada no cálculo de permanência histórica.
