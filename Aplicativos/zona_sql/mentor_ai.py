"""
Módulo do Mentor IA para a Zona SQL ERP Totvs Consinco.
Integra modelos ultrarrápidos em nuvem (Google Gemini 2.5 Flash, 2.0 Flash, 1.5 Flash)
e modelos locais via Ollama (Qwen 2.5 Coder, Hermes 3, Gemma 4) com a base de conhecimento
e regras de performance do Totvs Consinco / Oracle.
"""

import os
import json
import ssl
import uuid
import http.cookiejar
import urllib.request
import urllib.error
import time
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(BASE_DIR))
CONFIG_FILE = os.path.join(BASE_DIR, "gemini_config.json")


def _load_env_file(path):
    """Carrega variáveis de um arquivo .env simples sem sobrescrever o ambiente atual."""
    if not os.path.exists(path):
        return
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except Exception:
        pass


_load_env_file(os.path.join(BASE_DIR, ".env"))
_load_env_file(os.path.join(REPO_ROOT, "orquestracao", ".env"))
_load_env_file(os.path.join(REPO_ROOT, ".env"))

OLLAMA_BASE_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")

ISMA_DEFAULT_MODELS = [
    "gpt-6.2-sol",
    "gemini-argon",
    "gemini-3.8-flash",
    "gpt-6-luna",
    "claude-sonnet-5-5",
    "claude-haiku-5-5",
]
ISMA_MODEL_LABELS = {
    "gpt-6.2-sol": "GPT-6.2 Sol",
    "gemini-argon": "Gemini 4 Argon",
    "gemini-3.8-flash": "Gemini 3.8 Flash",
    "gpt-6-luna": "GPT-6 Luna",
    "claude-sonnet-5-5": "Claude Sonnet 5.5",
    "claude-haiku-5-5": "Claude Haiku 5.5",
}
DEFAULT_ISMA_MODEL = os.environ.get("ISMA_MODEL", "gpt-6.2-sol").strip() or "gpt-6.2-sol"
DEFAULT_ISMA_FALLBACKS = [
    m.strip() for m in os.environ.get("ISMA_FALLBACK_MODELS", "gemini-argon,gemini-3.8-flash").split(",") if m.strip()
]

GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.7-flash",
    "gemini-flash-latest"
]
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_OLLAMA_MODEL = "qwen2.5-coder:1.5b"

SYSTEM_PROMPT_CONSINCO = """Você é o Mentor IA Especialista Sênior em SQL Oracle e Engenharia de Dados do ERP Totvs Consinco.
Responda sempre em Português do Brasil de forma extremamente didática, precisa, direta e profissional.

### DIRETRIZES FUNDAMENTAIS DE MONTAGEM DE QUERIES NO ORACLE CONSINCO:

1. REGRA DE OURO DO GROUP BY (PREVENÇÃO DE ORA-00979):
- No Oracle, TODA coluna presente no SELECT que NÃO seja uma função de agregação (SUM, AVG, COUNT, MAX, MIN) DEVE OBRIGATORIAMENTE constar na cláusula GROUP BY.
- Colunas de métricas e valores acumulados (como QTDVDA, VLRTOTALVDA, ESTQLOJA, PRCBASE) DEVEM ser encapsuladas em funções de agregação no SELECT, por exemplo: SUM(CD.QTDVDA) AS VENDA_QTD ou SUM(NVL(CD.VLRTOTALVDA, 0)) AS VENDA_VALOR.
- Exemplo Correto:
  SELECT P.SEQPRODUTO, P.DESCCOMPLETA, CD.NROEMPRESA, SUM(CD.QTDVDA) AS VENDA
  FROM MAP_PRODUTO P
  INNER JOIN MRL_CUSTODIA CD ON P.SEQPRODUTO = CD.SEQPRODUTO
  WHERE P.SEQPRODUTO = 69
  GROUP BY P.SEQPRODUTO, P.DESCCOMPLETA, CD.NROEMPRESA

2. TRATAMENTO ESTREITO DE DATAS NO ORACLE CONSINCO (PREVENÇÃO DE ORA-01861):
- Colunas DATE (como DTAENTRADASAIDA, DTAVENDA, DTAPEDIDO) NUNCA devem receber strings soltas 'YYYY-MM-DD'.
- Use SEMPRE a conversão explícita TO_DATE('DD/MM/YYYY', 'DD/MM/YYYY') ou literais ANSI DATE 'YYYY-MM-DD'.
- Para períodos contínuos, prefira BETWEEN TO_DATE('15/08/2026', 'DD/MM/YYYY') AND TO_DATE('19/08/2026', 'DD/MM/YYYY').
- Sempre prefixe o alias da tabela na coluna de data (ex: CD.DTAENTRADASAIDA).

3. PROIBIÇÃO ABSOLUTA DE COMENTÁRIOS NO SQL:
- NUNCA use comentários de linha (--) ou bloco (/* */) no meio ou cabeçalho do código SQL gerado.
- O interpretador Delphi/Consinco do painel Consulta Criação / SGI remove quebras de linha e transforma o restante do comando em um comentário gigante, causando erro fatal no sistema. Documente suas explicações no texto, mas entregue o bloco ```sql ... ``` 100% limpo.

4. PADRÃO HOMOLOGADO DE VENDAS VIA MRL_CUSTODIA (REGRA DE VENDAS):
- Para apuração de vendas consolidadas e faturamento por período e loja, a única tabela oficial e homologada no Consinco é a MRL_CUSTODIA (usando QTDVDA para volume e VLRTOTALVDA para valor financeiro, filtrando por DTAENTRADASAIDA).
- NUNCA use MRL_PRODVENDADIA para relatórios consolidados de vendas de rede, pois ela subestima gravemente a quantidade vendida.
- Ao cruzar MRL_CUSTODIA com tabelas cadastrais ou saldo fixo (MRL_PRODUTOEMPRESA), agregue MRL_CUSTODIA previamente com SUM() e GROUP BY para evitar explosão cartesiana de saldo de estoque.

5. LISTA BRANCA DE LOJAS DA REDE:
- Limite sempre as consultas nas lojas ativas da rede: NROEMPRESA IN (1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 17, 18).
- Evite consultas abertas sem filtro de empresa para não trazer lojas inativas ou de despesa.

6. ALIASES LIMPOS E SEM ASPAS (PREVENÇÃO DE ORA-00923):
- Nunca use aspas duplas, espaços ou acentos nos apelidos de colunas (AS NOME_COLUNA).
- Use apenas letras maiúsculas e underscores (ex: AS CODIGO_PRODUTO, AS TOTAL_VENDA).

7. CTE MATERIALIZADA E BYPASS DO VALIDADOR CONSINCO:
- Ao isolar subconsultas em CTE (WITH), use sempre /*+ MATERIALIZE */ logo após o SELECT da CTE.
- Para passar no validador arcaico da tela Consulta Criação (que exige a palavra SELECT no início), envolva a query em um SELECT fantasma: SELECT * FROM ( WITH CTE_DADOS AS (SELECT /*+ MATERIALIZE */ ...) SELECT ... ).

8. PIRÂMIDE DE AFUNILAMENTO INICIAL (TOPO DA PIRÂMIDE):
- Sempre que houver códigos específicos informados (produtos, fornecedores, lojas), filtre-os imediatamente na primeira condição ou CTE para indexar a busca antes de qualquer scan em tabelas massivas.

9. DICIONÁRIO CANÔNICO DE TABELAS OFICIAIS:
- MAP_PRODUTO: SEQPRODUTO, DESCCOMPLETA, DESCREDUZIDA, SEQFAMILIA, STATUS
- MAP_FAMILIA: SEQFAMILIA, FAMILIA, PESAVEL, ALIQUOTAICMS
- MAP_CATEGORIA: SEQCATEGORIA, CATEGORIA, NIVELHIERARQUIA (1 = Departamento), SEQCATEGORIAPAI
- MAP_FAMDIVCATEG: SEQFAMILIA, NRODIVISAO, SEQCATEGORIA
- MAP_FAMFORNEC: SEQFAMILIA, SEQPESSOA, PRINCIPAL ('S' = Principal)
- MAP_FAMEMBALAGEM: SEQFAMILIA, QTDEMBALAGEM (filtrar QTDEMBALAGEM = 1 para unitário)
- MAP_PRODCODIGO: SEQPRODUTO, CODACESSO, TIPCODIGO ('E' = EAN, 'D' = DUN Caixa)
- MAX_EMPRESA: NROEMPRESA, NOMERAZAO, FANTASIA, RAZAOSOCIAL, CGC (Lojas 1 a 18, CD 16 e CD 50)
- MAX_COMPRADOR: NROCOMPRADOR, APELIDO, NOME
- GE_PESSOA: SEQPESSOA, NOMERAZAO, FANTASIA, CGCCPF (Fornecedores e Parceiros)
- MRL_PRODUTOEMPRESA: SEQPRODUTO, NROEMPRESA, ESTQLOJA, ESTQDEPOSITO, PRCBASE, CMULTCUSLIQUIDOEMP, STATUSCOMPRA ('A' = Ativo)
- MRL_PRODEMPSEG: SEQPRODUTO, NROEMPRESA, PRECOVALIDNORMAL, PRECOVALIDPROMOC, STATUSVENDA ('A' = Ativo)
- MRL_PONTOEXTRA: SEQPONTOEXTRA, DESCRICAO, STATUS
- MRL_PONTOEXTRAPRODUTO: SEQPONTOEXTRA, SEQPRODUTO, STATUS
- MRL_PONTOEXTRAPRODUTOEMPRESA: SEQPONTOEXTRA, SEQPRODUTO, NROEMPRESA, SEQVIGENCIA, ESTQMINIMO, ESTQMAXIMO, DTAVIGENCIAINICIO, DTAVIGENCIAFIM, QTDDIASSUGESTAO, STATUS
- MRL_CUSTODIA: SEQPRODUTO, NROEMPRESA, DTAENTRADASAIDA, QTDVDA, VLRTOTALVDA, CODGERALOPER
- FI_TITULO: SEQTITULO, NROEMPRESA, SEQPESSOA, DTOVENCIMENTO, VLRORIGINAL, VLRLIQUIDO, STATUS
- MSU_PEDIDOSUPRIM: NROPEDIDOSUPRIM, NROEMPRESA, SEQPESSOA, DTAPEDIDO, SITUACAOPEDIDO

10. RESPOSTAS COMPLETAS E CONCLUSIVAS:
- Desenvolva sua explicação de forma clara, didática, aponte os erros ou boas práticas e forneça sempre o SQL completo, formatado e executável no bloco ```sql ... ``` sem comentários de linha."""


class UnifiedMentorService:
    def __init__(self, ollama_base_url=OLLAMA_BASE_URL):
        self.ollama_base_url = ollama_base_url.rstrip("/")
        self.config = self._load_config()
        self.isma_models = list(ISMA_DEFAULT_MODELS)
        self.isma_model_labels = dict(ISMA_MODEL_LABELS)
        self._isma_opener = None
        self._isma_csrf = ""
        self._isma_auth_ts = 0.0
        self._isma_status_cache = None
        self._isma_status_ts = 0.0

        # Define modelo padrão: Prioridade para ISMA quando configurado
        default_model = DEFAULT_ISMA_MODEL if self.is_isma_configured() else DEFAULT_GEMINI_MODEL
        self.current_model = self.config.get("preferred_model") or default_model

    def _load_config(self):
        """Carrega as configurações locais persistidas."""
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save_config(self):
        """Salva as configurações locais em arquivo JSON."""
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[MentorAI] Erro ao salvar config: {e}")

    def get_isma_config(self):
        """Retorna (url, user, password, verify_ssl) do ISMA a partir do config ou ambiente."""
        url = (self.config.get("isma_url") or os.environ.get("ISMA_URL", "")).strip().rstrip("/")
        user = (self.config.get("isma_user") or os.environ.get("ISMA_USER", "")).strip()
        password = (self.config.get("isma_password") or os.environ.get("ISMA_PASSWORD", "")).strip()
        if "isma_verify_ssl" in self.config:
            verify_ssl = bool(self.config.get("isma_verify_ssl"))
        else:
            verify_ssl = os.environ.get("ISMA_VERIFY_SSL", "false").strip().lower() in ("1", "true", "yes", "sim")
        return url, user, password, verify_ssl

    def is_isma_configured(self):
        """Retorna True se URL, usuário e senha do ISMA estiverem disponíveis."""
        url, user, password, _ = self.get_isma_config()
        return bool(url and user and password)

    def set_isma_config(self, url=None, user=None, password=None, verify_ssl=None, model=None):
        """Atualiza e persiste as configurações do servidor ISMA."""
        if url is not None and url.strip():
            self.config["isma_url"] = url.strip().rstrip("/")
        if user is not None and user.strip():
            self.config["isma_user"] = user.strip()
        if password is not None and password.strip():
            self.config["isma_password"] = password.strip()
        if verify_ssl is not None:
            self.config["isma_verify_ssl"] = bool(verify_ssl)
        if model is not None and model.strip():
            self.config["preferred_model"] = model.strip()
            self.current_model = model.strip()
        self._isma_opener = None
        self._isma_csrf = ""
        self._isma_auth_ts = 0.0
        self._isma_status_cache = None
        self._save_config()
        return True, "Configurações do servidor ISMA salvas com sucesso!"

    def get_gemini_key(self):
        """Retorna a chave da API do Gemini obtida do ambiente ou do arquivo de configuração."""
        return (
            os.environ.get("GEMINI_API_KEY")
            or os.environ.get("GOOGLE_API_KEY")
            or self.config.get("gemini_api_key", "").strip()
        )

    def set_gemini_key(self, api_key):
        """Atualiza e salva a chave da API do Gemini."""
        self.config["gemini_api_key"] = api_key.strip()
        if api_key.strip() and not self.is_isma_model():
            self.config["preferred_model"] = DEFAULT_GEMINI_MODEL
            self.current_model = DEFAULT_GEMINI_MODEL
        self._save_config()
        return True, "Chave Gemini API salva com sucesso!"

    def is_isma_model(self, model_name=None):
        """Verifica se o modelo pertence ao servidor ISMA."""
        m = (model_name or self.current_model or "").strip()
        if m.startswith("isma:"):
            return True
        return m in self.isma_models or m in ISMA_DEFAULT_MODELS

    def is_gemini_model(self, model_name=None):
        """Verifica se o modelo informado (ou atual) é da família Google Gemini API direta."""
        m = (model_name or self.current_model or "").strip().lower()
        return m in GEMINI_MODELS

    def get_provider(self, model_name=None):
        """Retorna o provedor ativo ('isma', 'gemini' ou 'ollama')."""
        if self.is_isma_model(model_name):
            return "isma"
        if self.is_gemini_model(model_name):
            return "gemini"
        return "ollama"

    def _create_isma_opener(self, verify_ssl=False):
        cj = http.cookiejar.CookieJar()
        ctx = ssl.create_default_context()
        if not verify_ssl:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        return urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(cj),
            urllib.request.HTTPSHandler(context=ctx)
        )

    def _authenticate_isma(self, timeout=15, url=None, user=None, password=None, verify_ssl=None):
        """Autentica no portal ISMA, obtém CSRF e atualiza lista de modelos disponíveis."""
        cfg_url, cfg_user, cfg_pass, cfg_ssl = self.get_isma_config()
        base = (url or cfg_url).strip().rstrip("/")
        usr = (user or cfg_user).strip()
        pwd = (password or cfg_pass).strip()
        v_ssl = cfg_ssl if verify_ssl is None else bool(verify_ssl)

        if not (base and usr and pwd):
            raise RuntimeError("ISMA não configurado (defina URL, usuário e senha).")

        opener = self._create_isma_opener(verify_ssl=v_ssl)
        req_login = urllib.request.Request(
            f"{base}/portal/login",
            data=json.dumps({"username": usr, "password": pwd}).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "ZonaSQL-Mentor/3.0"},
            method="POST"
        )
        with opener.open(req_login, timeout=timeout) as resp:
            login_resp = json.loads(resp.read().decode("utf-8"))
            if not login_resp.get("ok"):
                raise RuntimeError(f"Login ISMA recusado: {login_resp}")

        req_me = urllib.request.Request(
            f"{base}/portal/me",
            headers={"User-Agent": "ZonaSQL-Mentor/3.0"},
            method="GET"
        )
        with opener.open(req_me, timeout=timeout) as resp:
            me = json.loads(resp.read().decode("utf-8"))

        csrf = me.get("csrf", "")
        if not csrf:
            raise RuntimeError("Token CSRF não retornado por /portal/me no ISMA.")

        if isinstance(me.get("model_choices"), list) and me["model_choices"]:
            self.isma_models = [m for m in me["model_choices"] if m]
        if isinstance(me.get("model_labels"), dict) and me["model_labels"]:
            self.isma_model_labels.update(me["model_labels"])

        return opener, csrf, me

    def _ensure_isma_session(self, force_refresh=False, timeout=15):
        """Reutiliza sessão ISMA em memória ou autentica novamente se necessário."""
        now = time.time()
        if not force_refresh and self._isma_opener and self._isma_csrf and (now - self._isma_auth_ts) < 900:
            return self._isma_opener, self._isma_csrf
        opener, csrf, _ = self._authenticate_isma(timeout=timeout)
        self._isma_opener = opener
        self._isma_csrf = csrf
        self._isma_auth_ts = now
        return opener, csrf

    def check_isma_status(self, force=False):
        """Verifica se o servidor ISMA está online e mede a latência."""
        if not self.is_isma_configured():
            return {
                "online": False,
                "configured": False,
                "models": self.isma_models,
                "model_labels": self.isma_model_labels,
                "latency_ms": 0,
                "error": "ISMA não configurado."
            }

        now = time.time()
        if not force and self._isma_status_cache and (now - self._isma_status_ts) < 20:
            return self._isma_status_cache

        start = time.time()
        cfg_url, _, _, _ = self.get_isma_config()
        try:
            opener, _ = self._ensure_isma_session(timeout=8)
            req_me = urllib.request.Request(
                f"{cfg_url}/portal/me",
                headers={"User-Agent": "ZonaSQL-Mentor/3.0"},
                method="GET"
            )
            with opener.open(req_me, timeout=8) as resp:
                me = json.loads(resp.read().decode("utf-8"))
                if isinstance(me.get("model_choices"), list) and me["model_choices"]:
                    self.isma_models = [m for m in me["model_choices"] if m]
                if isinstance(me.get("model_labels"), dict) and me["model_labels"]:
                    self.isma_model_labels.update(me["model_labels"])
            latency_ms = round((time.time() - start) * 1000, 1)
            res = {
                "online": True,
                "configured": True,
                "models": self.isma_models,
                "model_labels": self.isma_model_labels,
                "latency_ms": latency_ms,
                "url": cfg_url
            }
        except Exception as e:
            self._isma_opener = None
            self._isma_csrf = ""
            res = {
                "online": False,
                "configured": True,
                "models": self.isma_models,
                "model_labels": self.isma_model_labels,
                "latency_ms": 0,
                "url": cfg_url,
                "error": str(e)
            }

        self._isma_status_cache = res
        self._isma_status_ts = now
        return res

    def test_isma_connection(self, url=None, user=None, password=None, verify_ssl=None, model=None):
        """Testa autenticação e disponibilidade de modelos no servidor ISMA."""
        start = time.time()
        try:
            _, _, me = self._authenticate_isma(
                timeout=12,
                url=url,
                user=user,
                password=password,
                verify_ssl=verify_ssl
            )
            elapsed_ms = round((time.time() - start) * 1000, 1)
            self.config["last_isma_latency_ms"] = elapsed_ms
            self._save_config()
            target_model = model or me.get("initial_model") or DEFAULT_ISMA_MODEL
            return {
                "success": True,
                "latency_ms": elapsed_ms,
                "model": target_model,
                "models": self.isma_models,
                "model_labels": self.isma_model_labels,
                "user": me.get("name") or me.get("username", ""),
                "message": f"Conexão com ISMA ({me.get('username', '')}) realizada em {elapsed_ms}ms!"
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def check_ollama_status(self):
        """Verifica se o servidor Ollama está online e quais modelos estão disponíveis."""
        start = time.time()
        try:
            url = f"{self.ollama_base_url}/api/tags"
            req = urllib.request.Request(url, headers={"User-Agent": "ZonaSQL-Mentor/2.0"})
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                models = [m.get("name") for m in data.get("models", [])]
                latency_ms = round((time.time() - start) * 1000, 1)
                return {
                    "online": True,
                    "models": models,
                    "latency_ms": latency_ms
                }
        except Exception as e:
            return {
                "online": False,
                "models": [],
                "latency_ms": 0,
                "error": str(e)
            }

    def check_status(self):
        """Verifica o status consolidado dos provedores (ISMA, Gemini Flash e Ollama)."""
        isma_status = self.check_isma_status()
        ollama_status = self.check_ollama_status()
        gemini_key = self.get_gemini_key()
        has_gemini = bool(gemini_key)

        provider = self.get_provider()
        is_online = (
            (provider == "isma" and isma_status["online"])
            or (provider == "gemini" and has_gemini)
            or (provider == "ollama" and ollama_status["online"])
        )

        # Lista unificada de modelos disponíveis
        available_models = []
        for im in isma_status.get("models", self.isma_models):
            lbl = self.isma_model_labels.get(im, im)
            available_models.append({
                "id": im,
                "name": f"🧠 {lbl} (ISMA)",
                "label": lbl,
                "provider": "isma"
            })

        if has_gemini:
            for gm in GEMINI_MODELS:
                available_models.append({
                    "id": gm,
                    "name": f"✨ {gm} (Google Cloud - Flash)",
                    "provider": "gemini"
                })
        else:
            for gm in GEMINI_MODELS:
                available_models.append({
                    "id": gm,
                    "name": f"🔑 {gm} (Requer Chave API)",
                    "provider": "gemini",
                    "requires_key": True
                })

        for om in ollama_status.get("models", []):
            available_models.append({
                "id": om,
                "name": f"🖥️ {om} (Ollama Local)",
                "provider": "ollama"
            })

        latency_ms = 0
        if provider == "isma" and isma_status["online"]:
            latency_ms = isma_status["latency_ms"]
        elif provider == "gemini" and has_gemini:
            latency_ms = self.config.get("last_gemini_latency_ms", 180)
        elif ollama_status["online"]:
            latency_ms = ollama_status["latency_ms"]

        masked_key = ""
        if gemini_key:
            masked_key = gemini_key[:6] + "..." + gemini_key[-4:] if len(gemini_key) > 10 else "***"

        isma_url, isma_user, _, isma_verify_ssl = self.get_isma_config()

        return {
            "online": is_online,
            "provider": provider,
            "current_model": self.current_model,
            "current_model_label": self.isma_model_labels.get(self.current_model, self.current_model),
            "isma_online": isma_status["online"],
            "isma_configured": isma_status["configured"],
            "isma_url": isma_url,
            "isma_user": isma_user,
            "isma_verify_ssl": isma_verify_ssl,
            "isma_models": isma_status.get("models", self.isma_models),
            "isma_model_labels": self.isma_model_labels,
            "has_gemini_key": has_gemini,
            "masked_gemini_key": masked_key,
            "gemini_models": GEMINI_MODELS,
            "ollama_online": ollama_status["online"],
            "ollama_models": ollama_status.get("models", []),
            "all_models": available_models,
            "latency_ms": latency_ms,
            "endpoint": isma_url if provider == "isma" else ("Google Gemini API" if provider == "gemini" else self.ollama_base_url)
        }

    def set_model(self, model_name):
        """Define o modelo ativo do Mentor (ISMA, Gemini ou Ollama)."""
        self.current_model = model_name
        self.config["preferred_model"] = model_name
        self._save_config()

        provider = self.get_provider(model_name)
        if provider == "isma":
            if not self.is_isma_configured():
                return False, f"Modelo {model_name} selecionado, mas o servidor ISMA ainda não foi configurado."
            lbl = self.isma_model_labels.get(model_name, model_name)
            return True, f"Mentor conectado ao {lbl} (ISMA IA)"

        if provider == "gemini":
            if not self.get_gemini_key():
                return False, f"Modelo {model_name} selecionado, mas a Chave de API do Gemini ainda não foi informada."
            return True, f"Mentor conectado ao {model_name} (Google Gemini Flash - Nuvem de Alta Velocidade)"

        return True, f"Mentor configurado para o modelo local {model_name} (Ollama)"

    # -------------------------------------------------------------
    # Invocação do Google Gemini Flash REST API
    # -------------------------------------------------------------
    def _call_gemini(self, prompt, system_prompt=None, temperature=0.2, timeout=60, model=None, history=None):
        """Executa chamada direta à API REST do Google Gemini Flash com retry e fallback inteligente de modelos."""
        api_key = self.get_gemini_key()
        if not api_key:
            raise ValueError("Chave de API do Gemini não configurada. Adicione sua chave para usar o Gemini Flash.")

        model_name = model or self.current_model
        if not self.is_gemini_model(model_name) or model_name not in GEMINI_MODELS:
            model_name = DEFAULT_GEMINI_MODEL

        # Ordem de tentativa: modelo atual seguido dos demais modelos Flash
        models_to_try = [model_name] + [m for m in GEMINI_MODELS if m != model_name]

        # Montagem dos contents com histórico
        contents = []
        if history and isinstance(history, list):
            for h in history[-6:]:
                role = "user" if h.get("role") == "user" else "model"
                txt = h.get("content", "").strip()
                if txt:
                    contents.append({
                        "role": role,
                        "parts": [{"text": txt}]
                    })

        contents.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })

        payload = {
            "contents": contents,
            "systemInstruction": {
                "parts": [{"text": system_prompt or SYSTEM_PROMPT_CONSINCO}]
            },
            "generationConfig": {
                "temperature": temperature,
                "topP": 0.95,
                "maxOutputTokens": 4096
            }
        }

        last_error = None
        for candidate_model in models_to_try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{candidate_model}:generateContent?key={api_key}"
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "ZonaSQL-Consinco/2.0"
                }
            )

            for attempt in range(2):
                try:
                    with urllib.request.urlopen(req, timeout=timeout) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                        candidates = data.get("candidates", [])
                        if not candidates:
                            continue
                        
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts:
                            return parts[0].get("text", "").strip()
                        return ""
                except urllib.error.HTTPError as he:
                    err_body = he.read().decode("utf-8")
                    try:
                        err_json = json.loads(err_body)
                        msg = err_json.get("error", {}).get("message", err_body)
                    except Exception:
                        msg = err_body
                    last_error = RuntimeError(f"Erro na API ({candidate_model}, {he.code}): {msg}")
                    if he.code in (404, 429, 503):
                        break  # Tentar o próximo modelo Flash
                    if attempt == 0:
                        time.sleep(1.0)
                        continue
                except Exception as e:
                    last_error = e
                    if attempt == 0:
                        time.sleep(0.5)
                        continue

        raise RuntimeError(f"Erro de conexão com Gemini Flash: {str(last_error)}")

    # -------------------------------------------------------------
    # Invocação do Ollama Local
    # -------------------------------------------------------------
    def _call_ollama(self, prompt, system_prompt=None, temperature=0.2, timeout=180, max_tokens=2048):
        """Executa a chamada HTTP para /api/generate do Ollama local."""
        url = f"{self.ollama_base_url}/api/generate"
        threads = max(2, (os.cpu_count() or 4) - 2)
        payload = {
            "model": self.current_model,
            "prompt": prompt,
            "system": system_prompt or SYSTEM_PROMPT_CONSINCO,
            "stream": False,
            "keep_alive": "30m",
            "options": {
                "temperature": temperature,
                "top_p": 0.9,
                "num_ctx": 4096,
                "num_predict": max_tokens,
                "num_thread": threads
            }
        }
        
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "ZonaSQL-Mentor/2.0"}
        )
        
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("response", "").strip()

    # -------------------------------------------------------------
    # Invocação do Servidor ISMA
    # -------------------------------------------------------------
    def _call_isma(self, prompt, system_prompt=None, temperature=0.2, timeout=120, model=None, history=None):
        """Executa chamada ao portal ISMA (/portal/chat) com reutilização de sessão e fallback de modelos."""
        if not self.is_isma_configured():
            raise ValueError("Servidor ISMA não configurado. Defina URL, usuário e senha.")

        cfg_url, _, _, _ = self.get_isma_config()
        chosen = (model or self.current_model or DEFAULT_ISMA_MODEL).strip()
        if chosen.startswith("isma:"):
            chosen = chosen.split(":", 1)[1]

        models_to_try = [chosen]
        for fb in DEFAULT_ISMA_FALLBACKS:
            if fb and fb not in models_to_try and fb in self.isma_models:
                models_to_try.append(fb)

        sys_text = system_prompt or SYSTEM_PROMPT_CONSINCO
        history_block = ""
        if history and isinstance(history, list):
            hist_lines = []
            for h in history[-6:]:
                role_lbl = "Usuário" if h.get("role") == "user" else "Mentor IA"
                txt = (h.get("content") or "").strip()
                if txt:
                    hist_lines.append(f"{role_lbl}: {txt}")
            if hist_lines:
                history_block = "\n\n[HISTÓRICO RECENTE]\n" + "\n".join(hist_lines)

        full_content = f"[INSTRUÇÕES DE SISTEMA E REGRAS OBRIGATÓRIAS]\n{sys_text}{history_block}\n\n[TAREFA]\n{prompt}"

        opener, csrf = self._ensure_isma_session(timeout=min(timeout, 20))
        last_error = None

        for candidate in models_to_try:
            payload = {
                "conversation_id": str(uuid.uuid4()),
                "messages": [{"role": "user", "content": full_content}],
                "model_choice": candidate,
                "review": False
            }

            for attempt in range(2):
                req_chat = urllib.request.Request(
                    f"{cfg_url}/portal/chat",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "X-ISMA-CSRF": csrf,
                        "User-Agent": "ZonaSQL-Mentor/3.0"
                    },
                    method="POST"
                )
                try:
                    with opener.open(req_chat, timeout=timeout) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                        answer = (data.get("answer") or "").strip()
                        if data.get("model_used"):
                            self.config["last_isma_model_used"] = data.get("model_used")
                        return answer
                except urllib.error.HTTPError as he:
                    detail = he.read().decode("utf-8", errors="replace")
                    if he.code in (401, 403) and attempt == 0:
                        opener, csrf = self._ensure_isma_session(force_refresh=True, timeout=15)
                        continue
                    last_error = RuntimeError(f"Erro HTTP {he.code} no ISMA ({candidate}): {detail[:200]}")
                    break
                except Exception as e:
                    last_error = e
                    break

        raise RuntimeError(f"Erro de comunicação com ISMA: {last_error}")

    # -------------------------------------------------------------
    # Roteador de Inferência (ISMA vs Gemini vs Ollama)
    # -------------------------------------------------------------
    def _generate(self, prompt, system_prompt=None, temperature=0.2, history=None):
        """Roteia a geração para ISMA, Gemini Flash ou Ollama de acordo com o modelo selecionado."""
        provider = self.get_provider()
        if provider == "isma":
            return self._call_isma(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                history=history
            )
        if provider == "gemini":
            return self._call_gemini(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                history=history
            )
        return self._call_ollama(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature
        )

    def test_gemini_connection(self, api_key=None, model=None):
        """Testa se uma chave da API do Gemini está válida e mede a latência."""
        target_key = api_key or self.get_gemini_key()
        if not target_key:
            return {"success": False, "error": "Nenhuma chave informada para teste."}

        target_model = model or DEFAULT_GEMINI_MODEL
        if target_model not in GEMINI_MODELS:
            target_model = DEFAULT_GEMINI_MODEL

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{target_model}:generateContent?key={target_key}"
        payload = {
            "contents": [{"role": "user", "parts": [{"text": "Responda apenas com a palavra OK."}]}],
            "generationConfig": {"maxOutputTokens": 10, "temperature": 0.0}
        }

        start = time.time()
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                elapsed_ms = round((time.time() - start) * 1000, 1)
                self.config["last_gemini_latency_ms"] = elapsed_ms
                self._save_config()
                return {
                    "success": True,
                    "latency_ms": elapsed_ms,
                    "model": target_model,
                    "message": f"Conexão com {target_model} realizada com sucesso em {elapsed_ms}ms!"
                }
        except urllib.error.HTTPError as he:
            err_body = he.read().decode("utf-8")
            try:
                msg = json.loads(err_body).get("error", {}).get("message", err_body)
            except Exception:
                msg = err_body
            return {"success": False, "error": f"Erro HTTP {he.code}: {msg}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # -------------------------------------------------------------
    # Métodos de Negócio do Mentor Consinco
    # -------------------------------------------------------------
    def _validate_active_provider(self):
        """Valida se o provedor do modelo atual possui credenciais configuradas."""
        provider = self.get_provider()
        if provider == "isma" and not self.is_isma_configured():
            return {
                "success": False,
                "requires_isma_config": True,
                "error": "Servidor ISMA não configurado. Configure URL, usuário e senha do ISMA nas configurações de IA."
            }
        if provider == "gemini" and not self.get_gemini_key():
            return {
                "success": False,
                "requires_key": True,
                "error": "Chave da API Google Gemini não configurada. Por favor, insira sua chave gratuita do Google AI Studio para ativar o Gemini Flash."
            }
        return None

    def chat(self, user_message, current_sql="", history=None):
        """Conversação interativa com o Mentor IA."""
        err = self._validate_active_provider()
        if err:
            return err

        provider = self.get_provider()
        start_time = time.time()

        context_parts = []
        if current_sql and current_sql.strip():
            context_parts.append(f"--- SQL ATUAL NO EDITOR DO USUÁRIO ---\n{current_sql.strip()}\n--------------------------------------")

        if provider == "ollama" and history and isinstance(history, list):
            context_parts.append("--- HISTÓRICO DA CONVERSA RECENTE ---")
            for h in history[-4:]:
                role = "Usuário" if h.get("role") == "user" else "Mentor IA"
                context_parts.append(f"{role}: {h.get('content', '')}")
            context_parts.append("-------------------------------------")

        context_str = "\n\n".join(context_parts)
        full_prompt = f"{context_str}\n\nPergunta do Usuário: {user_message}\n\nResposta do Mentor IA:" if context_str else f"Pergunta do Usuário: {user_message}\n\nResposta do Mentor IA:"

        try:
            response_text = self._generate(
                prompt=full_prompt,
                temperature=0.3,
                history=history if provider in ("gemini", "isma") else None
            )

            # Extrair blocos de SQL sugeridos se houver
            extracted_sql = None
            sql_match = re.search(r"```sql\s*(.*?)\s*```", response_text, flags=re.DOTALL | re.IGNORECASE)
            if sql_match:
                extracted_sql = sql_match.group(1).strip()

            elapsed = round(time.time() - start_time, 2)
            return {
                "success": True,
                "response": response_text,
                "extracted_sql": extracted_sql,
                "model": self.current_model,
                "provider": provider,
                "elapsed_seconds": elapsed
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Erro na inferência do modelo {self.current_model}: {str(e)}"
            }

    def explain_and_fix_error(self, sql, error_msg, binds=None):
        """Diagnostica erros de execução Oracle/Consinco e gera a correção automática."""
        err = self._validate_active_provider()
        if err:
            return err

        provider = self.get_provider()
        start_time = time.time()
        
        prompt = f"""O usuário executou a seguinte consulta SQL no simulador Oracle Consinco:

```sql
{sql}
```

E o banco de dados retornou o seguinte erro:
"{error_msg}"

Parâmetros Bind (se houver): {json.dumps(binds or {})}

Por favor, faça:
1. EXPLICAÇÃO DIDÁTICA: Explique de forma muito clara e concisa em português brasileiro exatamente por que esse erro aconteceu (qual coluna, tabela, JOIN ou sintaxe causou o problema no padrão Consinco/Oracle).
2. O QUE APRENDER: Qual é a boa prática ou regra que evita esse erro no futuro.
3. SQL CORRIGIDO: Forneça a consulta SQL corrigida e completa em um bloco ```sql ... ``` (LEMBRE-SE: NUNCA insira comentários com -- dentro do SQL!)."""

        try:
            response_text = self._generate(prompt, temperature=0.1)
            
            # Extrair o SQL corrigido
            fixed_sql = None
            sql_match = re.search(r"```sql\s*(.*?)\s*```", response_text, flags=re.DOTALL | re.IGNORECASE)
            if sql_match:
                fixed_sql = sql_match.group(1).strip()

            elapsed = round(time.time() - start_time, 2)
            return {
                "success": True,
                "explanation": response_text,
                "fixed_sql": fixed_sql,
                "original_sql": sql,
                "error_analyzed": error_msg,
                "model": self.current_model,
                "provider": provider,
                "elapsed_seconds": elapsed
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Erro ao analisar com IA: {str(e)}"
            }

    def text_to_sql(self, natural_language_request):
        """Transforma um pedido em linguagem natural em SQL Consinco/Oracle com explicação."""
        err = self._validate_active_provider()
        if err:
            return err

        provider = self.get_provider()
        start_time = time.time()
        
        prompt = f"""Converta a seguinte solicitação de negócio em uma consulta SQL Oracle otimizada para o ERP Totvs Consinco:

Solicitação do Usuário: "{natural_language_request}"

Requisitos Obrigatórios:
1. Use as tabelas e colunas oficiais do Consinco (ex: MAP_PRODUTO, MRL_PRODUTOEMPRESA, MAX_EMPRESA, MRL_PONTOEXTRAPRODUTOEMPRESA, FI_TITULO, etc.).
2. NUNCA use comentários de linha (--) no SQL.
3. Palavras-chave SQL em MAIÚSCULAS.
4. Apresente o código completo dentro de ```sql ... ```.
5. Explique resumidamente como a consulta funciona (quais tabelas e filtros foram usados)."""

        try:
            response_text = self._generate(prompt, temperature=0.2)
            
            sql_match = re.search(r"```sql\s*(.*?)\s*```", response_text, flags=re.DOTALL | re.IGNORECASE)
            generated_sql = sql_match.group(1).strip() if sql_match else ""

            elapsed = round(time.time() - start_time, 2)
            return {
                "success": True,
                "generated_sql": generated_sql,
                "explanation": response_text,
                "request": natural_language_request,
                "model": self.current_model,
                "provider": provider,
                "elapsed_seconds": elapsed
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Erro ao gerar SQL com IA: {str(e)}"
            }

    def find_table(self, intent_or_keyword):
        """Localiza a tabela e as colunas certas a partir de uma dúvida de negócio."""
        err = self._validate_active_provider()
        if err:
            return err

        provider = self.get_provider()
        start_time = time.time()
        
        prompt = f"""O usuário quer saber onde encontrar a seguinte informação no banco de dados Totvs Consinco:
"{intent_or_keyword}"

Indique com clareza:
1. Qual(is) tabela(s) armazena(m) esse dado (ex: MAP_PRODUTO, MRL_PRODUTOEMPRESA, FI_TITULO, MRL_PONTOEXTRA, etc.).
2. Quais colunas principais devem ser selecionadas.
3. Como fazer o JOIN com outras tabelas essenciais (como MAX_EMPRESA para lojas ou GE_PESSOA para fornecedores).
4. Um exemplo prático e limpo de consulta SQL dentro de ```sql ... ``` (sem comentários --)."""

        try:
            response_text = self._generate(prompt, temperature=0.2)
            
            sql_match = re.search(r"```sql\s*(.*?)\s*```", response_text, flags=re.DOTALL | re.IGNORECASE)
            sample_sql = sql_match.group(1).strip() if sql_match else ""

            elapsed = round(time.time() - start_time, 2)
            return {
                "success": True,
                "answer": response_text,
                "sample_sql": sample_sql,
                "query": intent_or_keyword,
                "model": self.current_model,
                "provider": provider,
                "elapsed_seconds": elapsed
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Erro ao buscar tabela com IA: {str(e)}"
            }

# Instância global singleton do Mentor
ollama_mentor = UnifiedMentorService()
