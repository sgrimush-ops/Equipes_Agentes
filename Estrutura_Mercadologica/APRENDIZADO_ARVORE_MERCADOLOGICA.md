# Aprendizado e Governança — Árvore Mercadológica de Varejo (V4.0)

Este documento consolida todas as decisões de negócio, padrões de mercado, análises de dados reais e regras de governança definidas durante a construção da **Árvore Mercadológica (versão 4.0)**.

---

## 1. Estrutura Hierárquica Obrigatória (5 Níveis)

Toda a árvore segue uma lógica estrita do **macro (gestão comercial/loja)** para o **micro (decisão do shopper/BI)**:

1. **DEPARTAMENTO (Nível 1):** Grande área de gestão, compras e layout da loja.
2. **GRUPO (Nível 2):** Divisão lógica por afinidade operacional ou grande comportamento de consumo (ex.: `BEBIDAS ALCOÓLICAS` vs. `BEBIDAS NÃO ALCOÓLICAS`).
3. **SUBGRUPO (Nível 3):** Família física ou de matéria-prima/composição (ex.: `CERVEJAS`, `MASSA COM OVOS`, `MASSA GRANO DURO`, `ARROZ`).
4. **CATEGORIA (Nível 4 — Coração do Gerenciamento por Categorias):** Produtos que o consumidor percebe como substitutos ou complementares para uma necessidade (ex.: `CERVEJA PILSEN`, `REFRIGERANTE REGULAR`, `ESPAGUETE`, `RECHEADO`).
5. **SUBCATEGORIA (Nível 5):** Atributo gerencial de decisão de compra e análise em BI (embalagem, volume exato, faixa de gramagem, formato de venda).

---

## 2. Regras de Ouro e Aprendizados de Negócio (Sessão 2.0 → 4.0)

### 2.1. Separação Estrita: Revenda vs. Consumo Interno (`ALMOXARIFADO`)
- Tudo que **não é revenda** — consumo interno da loja/escritório, embalagens operacionais (sacolas de checkout, bobinas, bandejas de açougue/padaria), EPIs, uniformes, manutenção, materiais e estruturas de montagem/reforma, equipamentos/imobilizado, TI e vasilhames retornáveis — fica isolado no departamento **`ALMOXARIFADO`**.

### 2.2. Simetria em `1 - BEBIDAS` e Calibragem por Embalagem Real
- **Simetria de Grupos:** Se existe `BEBIDAS NÃO ALCOÓLICAS`, deve existir obrigatoriamente `BEBIDAS ALCOÓLICAS` no mesmo nível (Nível 2), agrupando Cervejas, Chopes, Vinhos/Espumantes, Destilados e Bebidas Mistas Prontas (RTD). Cervejas e drinks zero álcool ficam em `BEBIDAS NÃO ALCOÓLICAS`.
- **Proibição de Faixas Genéricas que Misturam Públicos:** Em vez de faixas genéricas como *"acima de 350 ml"* (que misturam 600 ml individual, 2 L familiar e 3 L festa na mesma vala comum), as subcategorias foram calibradas pelo histórico real de 90 dias (`abase.parquet`, 7.795 SKUs):
  - **Refrigerantes:** `MINI 200 ML / 220 ML`, `LATA 350 ML`, `PET 600 ML`, `PET 1 L / 1,5 L`, `PET 2 L`, `PET 3 L`.
  - **Cervejas:** `LATA 269 ML`, `LATA 350 ML`, `LATÃO 473 ML`, `LONG NECK 330 ML`, `LONG NECK 355 ML`, `LITRINHO 300 ML`, `GARRAFA 600 ML`, `LITRÃO 1 L`.
  - **Águas:** `CAIXA 200 ML`, `LATA 350 ML`, `GARRAFA 350 ML / 500 ML`, `GARRAFA 1 L / 1,5 L`, `GARRAFA 2 L`, `GALÃO 5 L`, `GALÃO 20 L`.
  - **Energéticos:** `LATA 250 ML / 269 ML`, `EMBALAGEM 355 ML`, `LATÃO 473 ML`, `EMBALAGEM 1 L`, `PET 2 L`.

### 2.3. Bebidas Lácteas / Achocolatados Prontos para Beber
- Achocolatados e bebidas lácteas UHT prontas para beber (ex.: Toddynho, Nescau Prontinho) **não pertencem a `1 - BEBIDAS`** nesta operação; pertencem a **`3 - MERCEARIA COMPLEMENTAR` → `MATINAIS E CEREAIS` → `ACHOCOLATADOS E BEBIDAS LÁCTEAS PRONTAS PARA BEBER`**.

### 2.4. Hierarquia de `MASSAS` Orientada a Relatórios Gerenciais
- Para análises de tendência de consumo (ex.: crescimento de massa com ovos, integral ou grano duro), a **composição vem antes do corte**:
  - **Subgrupo (Composição):** `MASSA COM OVOS`, `MASSA DE SÊMOLA`, `MASSA GRANO DURO`, `MASSA INTEGRAL`, `MASSA SEM GLÚTEN`, `MASSA PARA LASANHA`, `MASSA INSTANTÂNEA`
  - **Categoria (Corte/Formato):** `ESPAGUETE`, `PARAFUSO/PENNE`, `NINHO/TALHARIM`, `SOPA`, etc.
  - **Subcategoria (Gramagem real):** `PACOTE 400 G`, `PACOTE 500 G`, `PACOTE 1 KG`, `60 G - 85 G`.

### 2.5. Fim da Pulverização por Sabores e Fragrâncias
- **Regra Geral de BI:** Nunca quebrar `SUBCATEGORIA` por sabores específicos (ex.: *Sabor Morango*, *Sabor Chocolate*, *Frango*, *Salmão*, *Lavanda*), pois isso pulveriza o cadastro e inviabiliza relatórios consolidados.
- Em Biscoitos, Salgadinhos, Chocolates, Gelatinas, Refrescos em Pó, Iogurtes, Sorvetes e Rações, a quebra deve ser por **tipo/funcionalidade, embalagem e gramagem/peso real** (ex.: Biscoitos `60G-90G`, `100G-140G`, `250G-350G`, `MULTIPACK`; Rações `65G-100G`, `500G-1KG`, `3KG-5KG`, `10,1KG-15KG+`).

### 2.6. Departamentos Dedicados
- **`4 - LIMPEZA` vs. `5 - PERFUMARIA`:** Separados em departamentos distintos (limpeza doméstica + celulose de cozinha/mesa + utensílios em `4 - LIMPEZA`; higiene pessoal, papel higiênico por quantidade de rolos, beleza, infantil, bucal e primeiros socorros em `5 - PERFUMARIA`).
- **`2 - MERCEARIA COMMODITIES` vs. `3 - MERCEARIA COMPLEMENTAR`:** Itens básicos de giro e cesta básica (arroz, feijão, açúcares, farináceos, óleos, cafés, erva-mate 500g/1kg, sal) separados de itens de conveniência, indulgência e preparo.
- **`6 - PET CARE`**, **`7 - ATACADO`** (caixas fechadas/fardos/food service), **`8 - PERECÍVEIS`** (diferenciando balança/peso variável vs. peso fixo) e **`9 - NÃO ALIMENTOS`** (revenda com código de barras + serviços/vales de caixa).

---

## 3. Inventário dos Arquivos desta Pasta

| Arquivo | Descrição |
| :--- | :--- |
| `Estrutura Mercadológica.4.0.xlsx` | **Versão final para apresentação**, com 3 abas: `Resumo Gerencial` (escopo de negócio e contagens), `Árvore Mercadológica` (726 linhas) e `Produtos Classificados` (7.795 SKUs do `abase.parquet` direcionados às novas subcategorias). |
| `Estrutura Mercadológica.3.0.xlsx` | Versão intermediária gerada durante a calibragem com o `abase.parquet`. |
| `Estrutura Mercadológica.2.0.xlsx` | Planilha original de referência (`Sheet1` e `Sheet2`). |
| `insumos/` | Arquivos CSV gerados pelo motor **ISMA GPU** (`gpt-6.2-sol`) e scripts Python de consolidação/atualização (`gerar_planilha_final.py`, `atualizar_resumo_40.py`, `gerar_aba_produtos_40.py`). |
| `.gitignore` | Regras para ignorar temporários do Excel (`~$*.xlsx`), caches Python e arquivos `.parquet`/logs pesados. |

---

## 4. Como Evoluir ou Revisar via ISMA GPU

Sempre que novos SKUs ou categorias surgirem no ERP:
1. Extraia as descrições e volumes reais de venda (ex.: via `abase.parquet`).
2. Acione o motor **ISMA GPU** (`orquestracao/scripts/executor_ia.py executar --categoria dados`) passando os trios `DEPARTAMENTO;GRUPO;SUBGRUPO` fixos e as embalagens reais observadas.
3. Valide ausência de categorias genéricas (`Outros`/`Diversos`) e de quebras por sabor antes de atualizar a planilha e rodar `insumos/atualizar_resumo_40.py`.

---

## 5. Classificação de Produtos em Massa (`abase.parquet` → Aba `Produtos Classificados`)

Na etapa final da V4.0, todos os **7.795 SKUs únicos** do `abase.parquet` (histórico de 90 dias) foram direcionados para a nova estrutura na aba `Produtos Classificados` da `Estrutura Mercadológica.4.0.xlsx`:
- **7.704 SKUs (98,83%)** classificados diretamente pelo **ISMA GPU** (`gpt-6.2-sol`).
- **91 SKUs (1,17%)** sinalizados como `REVISÃO SUGERIDA` na coluna `ORIGEM_CLASSIFICACAO` para conferência pontual.

### Boas Práticas Descobertas para Classificação em Massa no ISMA GPU
1. **Indexação Numérica do Catálogo (`ID|CAMINHO`):** Em vez de pedir que a IA reescreva os 5 níveis em texto para milhares de SKUs (o que gera erros de digitação e estouro de tokens), indexar cada folha da árvore com um ID (`1` a `726`) e pedir resposta compacta `CODIGO_PRODUTO;ID_CATEGORIA` garante **100% de integridade referencial** no join final.
2. **Baldes Enxutos por Afinidade (Sem Catálogos Gigantes):** Enviar 185–240 linhas de catálogo no mesmo prompt ou disparar múltiplas requisições simultâneas causa contenção de sessão/timeout no ISMA. Segmentar por família/afinidade (`30` a `110` linhas de catálogo por lote, com `50` a `140` SKUs) e rodar **sequencialmente** garante respostas rápidas (~5–45s por lote) e alta estabilidade.
3. **Auditoria de Cobertura e Transparência:** Sempre validar a cobertura pós-execução comparando os códigos retornados com a lista total de SKUs e registrar a coluna `ORIGEM_CLASSIFICACAO` (`ISMA GPU` vs. `REVISÃO SUGERIDA`) na planilha final.
