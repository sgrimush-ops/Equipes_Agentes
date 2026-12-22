# Aprendizado: Investigação de Custo Médio, Créditos (`MRL_PRODUTOEMPRESA`) e Auditoria `CFOP` x `CGO` (Bonificações)

Este documento consolida as regras técnicas, colunas validadas no banco Oracle do TOTVS Consinco e conclusões de negócio obtidas na investigação dos produtos `24473` (Loja `17`) e `10337` (Loja `6`) e na auditoria de entradas `CFOP` x `CGO`.

---

## 1. Relação entre Tela de Custos (`MRL_PRODUTOEMPRESA`) e NF (`MLF_NFITEM`)

### A. Fórmula da Tela de Custos
Na aba **Custos** do produto (`MRL_PRODUTOEMPRESA`), os valores exibidos correspondem exatamente a:
* **`Créditos*`:** `CMULTCREDICMS + CMULTCREDPIS + CMULTCREDCOFINS`
* **`Custo Líquido`:** `CMULTVLRNF + CMULTIPI - CMULTCREDICMS + CMULTICMSST + CMULTDESPNF + CMULTDESPFORANF - CMULTDCTOFORANF - CMULTCREDPIS - CMULTCREDCOFINS - CMULTVLRVERBA`

### B. Colunas Fiscais Validadas em `MLF_NFITEM` (Trace `MAX0100`)
* **ICMS:** `BASCALCICMS`, `PERALIQUOTAICMS`, `VLRICMS`
* **IPI:** `BASCALCIPI`, `PERALIQUOTAIPI`, `VLRIPI`
* **PIS / COFINS:** `BASCALCPIS`, `ALIQPISCALC`, `VLRPISCALC`, `SITUACAONFPIS`, `BASCALCOFINS`, `ALIQCOFINSCALC`, `VLRCOFINSCALC`, `SITUACAONFCOFINS`
* **Classificação:** `CODTRIBUTACAO`, `CFOP`, `CFOPORIGEM`, `TIPPEDCOMPRAITEM`

---

## 2. Por que Créditos e IPI Podem Aparecer Reduzidos na Tela de Custos Sem Erro na NF

1. **Média Ponderada com Saldo Anterior Sem Crédito (`MRL_CUSTODIA` + `MRL_LANCTOESTOQUE`):**
   * Entradas como **`CGO 402` (`Producao entrada`)** gravam o valor bruto cheio no custo sem destacar IPI ou créditos de ICMS/PIS/COFINS.
   * Quando entra uma compra normal (`CGO 1`) sobre um saldo remanescente do `CGO 402`, o Consinco calcula a **média ponderada** entre o saldo antigo (crédito `0`) e a compra nova (crédito cheio), diluindo proporcionalmente `CMULTCREDICMS`, `CMULTCREDPIS`, `CMULTCREDCOFINS` e `CMULTIPI` e incorporando a diferença do IPI no `CMULTVLRNF`.
   * **Impacto:** Apenas visual/gerencial na tela de Custos e Margem (`MRL_PRODUTOEMPRESA`). A escrituração fiscal (SPED/livros) lê `MLF_NFITEM`, onde os créditos da NF de compra permanecem integrais.
   * **Cuidado:** Não reprocessar retroativamente períodos fiscais já fechados por conta de fechamento contábil/CMV.

2. **Comportamento do `CGO 100` (`Bonif de mercadoria sem incidencia custo`):**
   * Mesmo quando a NF de bonificação destaca ICMS e IPI na entrada (`MLF_NFITEM`), o `CGO 100` **não repassa custos nem créditos** para `MRL_PRODUTOEMPRESA`, mantendo congelada a média anterior.
   * Em notas do `CGO 100`, PIS e COFINS entram zerados (`VLRPISCALC = 0`, `VLRCOFINSCALC = 0`).

---

## 3. Auditoria de Divergência `CFOP` x `CGO` (Compras vs. Bonificações)

### A. CFOPs de Referência
* **Exclusivos de Bonificação, Doação ou Brinde (final `910`):**
  * Origem/Fornecedor (`CFOPORIGEM`): `5910` (dentro do estado) e `6910` (interestadual).
  * Entrada (`CFOP`): `1910` (dentro do estado) e `2910` (interestadual).
* **Venda Normal (NÃO é bonificação):** `5101` / `6101` (Venda de produção do estabelecimento), `5102` / `6102` (Venda de mercadoria adquirida).
* **Genéricos (exigem análise de caso):** `5949` / `6949` (Outras saídas), `5912` / `6912` (Demonstração), `5911` / `6911` (Amostra grátis).

### B. Riscos Monitorados
1. **`BONIF_EM_CGO_COMPRA`:** NF com `CFOPORIGEM` ou `CFOP` final `910` que deu entrada em CGO de revenda (`TIPUSO = 'R'`) que não é bonificação (ex.: `CGO 1`). Risco de gerar título indevido no Contas a Pagar e distorcer o custo médio.
2. **`VENDA_EM_CGO_BONIF`:** NF emitida pelo fornecedor com CFOP de venda (`101`, `102`, `103`, `401`, `403`, `405`) que deu entrada em CGO de bonificação (`CGO 100`).
3. **`NF_MISTA_COMPRA_E_BONIF`:** Mesma NF contendo itens de compra normal e itens bonificados. Se o item bonificado não estiver marcado como `TIPPEDCOMPRAITEM = 'B'` (que aciona `CGO_ENTR_BONIF_NFCOMPRA`) ou abatido via desconto na NF, o sistema pode tentar gerar financeiro sobre o total bruto da nota.

---

## 4. Scripts Relacionados
* [investigacao_credito_custo_24473_10337.sql](file:///c:/Users/usr/Downloads/Equipes_Agentes/Aplicativos/gerenciamento_sql/querys/investigacao_credito_custo_24473_10337.sql)
* [rastreio_movimento_custo_10337_lj6_24473_lj17.sql](file:///c:/Users/usr/Downloads/Equipes_Agentes/Aplicativos/gerenciamento_sql/querys/rastreio_movimento_custo_10337_lj6_24473_lj17.sql)
* [auditoria_divergencia_cfop_vs_cgo_entradas.sql](file:///c:/Users/usr/Downloads/Equipes_Agentes/Aplicativos/gerenciamento_sql/querys/auditoria_divergencia_cfop_vs_cgo_entradas.sql)
