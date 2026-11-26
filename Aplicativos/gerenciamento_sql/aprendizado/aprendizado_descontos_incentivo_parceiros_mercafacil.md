# Aprendizado: Descontos por Incentivo de Parceiros Externos / Mercafácil no PDV (Consinco + Monitor)

## Contexto da Descoberta
Durante investigação de margem negativa no produto `40289` (lojas `3, 5, 7 e 14`), identificou-se que os cupons passaram pelo preço normal (`R$ 11,69`), mas receberam desconto exato de `R$ 6,20` (`VLRDESCONTO`) resultando em `R$ 5,49` líquido — sem registro em `TB_LOGSEGURANCAPDV` (desconto de fiscal), sem promoção em `MRLV_BASEPRODPROMOC` e com `INDPROMOCAO = 'N'` na `MFL_DFITEM`.

---

## 1. Mapeamento das Tabelas e Fluxo Real

### A. Armadilha de Join entre `MFL_CUPOMFISCAL` e `MFL_DOCTOFISCAL`
* Na **`CONSINCO.MFL_CUPOMFISCAL`** e na **`CONSINCOMONITOR.TB_DOCTO`**, os campos `NUMERODF` / `COO` armazenam o **COO** (ex.: `47705`).
* Na **`CONSINCO.MFL_DOCTOFISCAL`**, o campo `NUMERODF` armazena o **número da NFC-e** (ex.: `23184`).
* **Regra:** Nunca cruzar `MFL_CUPOMFISCAL` com `MFL_DOCTOFISCAL` diretamente por `NUMERODF`. Para ligar as tabelas fiscais de desconto, parta de `MFL_DOCTOFISCAL` -> `MFL_DFITEM` (`SEQNF`, `NROEMPRESA`) -> `MFL_DFITEMACRESCDESCTO` (`SEQNF`, `NROEMPRESA`, `SEQITEMDF`).

### B. Rastreio no `CONSINCOMONITOR` (Frente de Caixa)
1. **`CONSINCOMONITOR.TB_DOCTO`** (`NROEMPRESA`, `NROCHECKOUT`, `SEQDOCTO`, `DTAMOVIMENTO`, `COO`)
2. **`CONSINCOMONITOR.TB_DOCTOITEM`** (`NROEMPRESA`, `NROCHECKOUT`, `SEQDOCTO`, `SEQITEM`, `PROMOCAO`, `VLRDESCONTO`)
3. **`CONSINCOMONITOR.TB_DOCTOACRESCDESCTOITEM`** (`NROEMPRESA`, `NROCHECKOUT`, `SEQDOCTO`, `SEQITEM`, `SEQACRESCDESCTO`)
4. **`CONSINCOMONITOR.TB_DOCTOACRESCDESCTO`** (`NROEMPRESA`, `NROCHECKOUT`, `SEQDOCTO`, `SEQACRESCDESCTO`, `SEQTIPOACRESCDESCTO`, `VALOR`, **`SEQDESTINO`**)
5. **`CONSINCOMONITOR.TB_DESTINOEXPORTACAO`** (`SEQDESTINO`, `DESCRICAO`, `ATIVO`):
   * **Descoberta Crítica:** `SEQDESTINO = 1030` corresponde a **`MERCAFACIL`** (`ATIVO = 'S'`).

### C. Reflexo no `CONSINCO` (Retaguarda Fiscal)
* **`CONSINCO.MFL_DFITEMACRESCDESCTO`**: grava `SEQTIPOACRESCDESCTO = 21` (`Desconto por incentivo no item` na `MFL_TIPOACRESCDESCTO`), `VALOR`, **`CODPARCEIRO = 1030`** e os campos de acordo (`QTDGEROUACORDO`, `VALORGEROUACORDO`, `NROACORDO`).
* **Armadilha de ID (`CODPARCEIRO` vs `GE_PESSOA`):** Nunca assumir que `CODPARCEIRO` aponta para `GE_PESSOA.SEQPESSOA`. No caso analisado, `GE_PESSOA.SEQPESSOA = 1030` era apenas uma coincidência de ID de um cadastro comum; a origem real de `1030` é `TB_DESTINOEXPORTACAO.SEQDESTINO = 1030` (`MERCAFACIL`).
* **Impacto na Margem:** Quando `NROACORDO` está `NULL` na `MFL_DFITEMACRESCDESCTO`, o desconto concedido no caixa não possui verba/acordo compensando o valor e entra integralmente como perda de margem do produto.

---

## 2. Integração em Tempo Real (API) vs. Tabelas Pré-Importadas
Quando o desconto vem via API em tempo real da plataforma parceira (ex.: **Mercafácil**) no momento da venda no PDV:
* Não há registro pré-importado para `SEQDESTINO = 1030` nas tabelas:
  * `CONSINCOMONITOR.TB_PARCEIRO` (contém apenas parceiros locais, ex.: `1 - Joya`)
  * `CONSINCOMONITOR.TB_REGRAINCENTIVO` / `CONSINCO.MFL_REGRAINCENTIVO`
  * `CONSINCOMONITOR.TB_REGRADESTINO`
  * `CONSINCOMONITOR.TB_PRODPRECO`
  * `CONSINCOMONITOR.TB_PRODPRECOAPARTIRDESTINO`
  * `CONSINCOMONITOR.TB_CODPROMOCIONAL`
* O PDV recebe o desconto direto da API da parceira e grava apenas o resultado financeiro na `TB_DOCTOACRESCDESCTO` e na `MFL_DFITEMACRESCDESCTO`.

---

## 3. Notas de Schema Confirmadas (`ORA-00904` evitados)
* `CONSINCO.MFL_DFITEMACRESCDESCTO` **não** possui `USUALTERACAO`.
* `CONSINCO.MFL_DOCTOFIDELIDADE` **não** possui `DTAMOVIMENTO`.
* `CONSINCO.MAD_SEGMENTO` **não** possui coluna `SEGMENTO`.
* `CONSINCO.MFL_CUPOMFISCAL` possui `NROSEGMENTO`, `SEQPROMOCPDV`, `TIPOPROMOCPDV`, `VLRDESCONTO`, `VLRDESCSUBTOTAL`.
* `CONSINCO.MFL_DFITEM` possui `INDPROMOCAO`, `SEQPROMOCAO`, `SEQCAMPANHA`, `VLRDESCONTO`, `VLRDIFCAMPANHAPRECO`, `VLRITEMTABPROMOC`.
