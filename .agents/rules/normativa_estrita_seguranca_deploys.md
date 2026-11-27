# NORMATIVA ESTRITA DE SEGURANÇA: CONTROLE DE DEPLOYS E INVIOLABILIDADE DE ORDENS RESTRITIVAS

Este documento estabelece normas operacionais permanentes, inegociáveis e de prioridade máxima para a atuação de qualquer agente neste workspace.

---

## 1. INVIOLABILIDADE DE ORDENS RESTRITIVAS DO USUÁRIO
* **Peso Infinito de Instruções Negativas:** Sempre que o usuário utilizar termos proibitivos ou restritivos como:
  - *"NÃO envie"*
  - *"NÃO altere"*
  - *"NÃO faça deploy"*
  - *"NÃO delete"*
  - *"NÃO reinicie"*
  - *"Apenas envie o arquivo X e nada mais"*
* **Regra de Cumprimento:** Essa ordem atua como uma barreira de segurança rígida (Hard Constraint). O agente está **terminantemente proibido** de executar qualquer ação, script, comando ou requisição que toque, envie ou modifique o escopo proibido, independentemente de boas intenções técnicas, rotinas prévias ou conceitos de "proatividade".

---

## 2. ESCOPO DE COMUNICAÇÃO COM O SERVIDOR REMOTO
* **Esta máquina local é apenas um nó de extração e tratamento de dados brutos:**
  - Não desenvolvemos nem fazemos deploy de aplicações para servidor remoto a partir deste workspace.
  - A única comunicação autorizada com o servidor remoto é o envio dos arquivos `.parquet` gerenciados em [1-data_query.py](file:///c:/Users/usr/Downloads/Equipes_Agentes/Aplicativos/import_querys/1-data_query.py).

---

## 3. CHECKLIST PRÉ-EXECUÇÃO OBRIGATÓRIO PARA ENVIO DE DADOS / SCRIPTS
Antes de rodar qualquer script que faça comunicação de rede (`urllib`, `requests`, `subprocess`, `git push`), o agente deve validar internamente:
1. O comando ou script toca em algum servidor externo/remoto?
2. O que exatamente está sendo transmitido? (É estritamente dados brutos autorizados ou há código/arquivos de sistema no meio?)
3. O usuário autorizou expressamente esse envio na mensagem recente?
4. Há alguma instrução restritiva em vigor?

Se houver qualquer divergência ou dúvida sobre o escopo, **NÃO execute** e restrinja-se unicamente ao que foi solicitado.
