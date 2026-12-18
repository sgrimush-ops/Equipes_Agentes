"""
Motor de banco de dados DuckDB + Parquet para a Zona SQL.
Substitui o SQLite pesado (108+ MB) por arquivos Parquet comprimidos (~12,7 MB)
mantendo compatibilidade total com SQL Oracle, Carga de Pontas e API do servidor.
"""

import os
import re
import threading
from datetime import date, datetime
from decimal import Decimal
import duckdb

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PARQUET_DIR = os.path.join(BASE_DIR, "database", "parquet")
MUTABLE_TABLES = {
    "MRL_PONTOEXTRA",
    "MRL_PONTOEXTRAPRODUTO",
    "MRL_PONTOEXTRAPRODUTOEMPRESA",
}

_ENGINE_LOCK = threading.RLock()
_MASTER_CONN = None


def _json_safe(val):
    if val is None:
        return None
    if isinstance(val, (datetime, date)):
        return val.isoformat()
    if isinstance(val, Decimal):
        return float(val)
    return val


class DictRow:
    """Linha compatível com acesso por índice (row[0]) e por nome (row['COL'])."""

    def __init__(self, columns, values):
        self._values = [_json_safe(v) for v in values]
        self._map = {col.upper(): i for i, col in enumerate(columns)}

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        idx = self._map.get(str(key).upper())
        if idx is None:
            raise KeyError(key)
        return self._values[idx]

    def __len__(self):
        return len(self._values)

    def __iter__(self):
        return iter(self._values)

    def keys(self):
        return list(self._map.keys())


def _register_oracle_macros(conn):
    """Registra funções/macros de compatibilidade Oracle no DuckDB."""
    macros = [
        "CREATE OR REPLACE MACRO NVL(a, b) AS COALESCE(a, b)",
        "CREATE OR REPLACE MACRO NVL2(a, b, c) AS CASE WHEN a IS NOT NULL THEN b ELSE c END",
        "CREATE OR REPLACE MACRO SYSDATE() AS CURRENT_DATE",
        "CREATE OR REPLACE MACRO TO_NUMBER(x) AS TRY_CAST(REPLACE(CAST(x AS VARCHAR), ',', '.') AS DOUBLE)",
        "CREATE OR REPLACE MACRO _PARSE_ORACLE_DT(v) AS COALESCE(TRY_CAST(v AS TIMESTAMP), TRY_STRPTIME(SUBSTR(CAST(v AS VARCHAR), 1, 19), '%Y-%m-%d-%H.%M.%S'), TRY_STRPTIME(SUBSTR(CAST(v AS VARCHAR), 1, 19), '%Y-%m-%d %H:%M:%S'), TRY_STRPTIME(SUBSTR(CAST(v AS VARCHAR), 1, 10), '%d/%m/%Y'), TRY_STRPTIME(SUBSTR(CAST(v AS VARCHAR), 1, 10), '%Y-%m-%d'))",
        "CREATE OR REPLACE MACRO TO_DATE(s, fmt) AS CAST(_PARSE_ORACLE_DT(s) AS DATE)",
        "CREATE OR REPLACE MACRO TO_CHAR(v, fmt) AS CASE "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'DD/MM/YYYY HH24:MI:SS' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%d/%m/%Y %H:%M:%S') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'DD/MM/YYYY' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%d/%m/%Y') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'DD-MM-YYYY' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%d-%m-%Y') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'DD/MM/YY' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%d/%m/%y') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'DD-MM-YY' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%d-%m-%y') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'MM/YYYY' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%m/%Y') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'MM-YYYY' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%m-%Y') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'YYYY-MM-DD' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%Y-%m-%d') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'YYYYMMDD' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%Y%m%d') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'HH24:MI:SS' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%H:%M:%S') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'DD' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%d') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'MM' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%m') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL AND UPPER(TRIM(CAST(fmt AS VARCHAR))) = 'YYYY' THEN STRFTIME(_PARSE_ORACLE_DT(v), '%Y') "
        "WHEN _PARSE_ORACLE_DT(v) IS NOT NULL THEN STRFTIME(_PARSE_ORACLE_DT(v), '%d/%m/%Y') "
        "ELSE CAST(v AS VARCHAR) END",
        "CREATE OR REPLACE MACRO TRUNC(v) AS CAST(_PARSE_ORACLE_DT(v) AS DATE)",
        "CREATE OR REPLACE MACRO REGEXP_LIKE(s, pat) AS REGEXP_MATCHES(COALESCE(CAST(s AS VARCHAR), ''), CAST(pat AS VARCHAR))",
        "CREATE OR REPLACE MACRO REGEXP_SUBSTR(s, pat) AS NULLIF(REGEXP_EXTRACT(COALESCE(CAST(s AS VARCHAR), ''), CAST(pat AS VARCHAR), 0), '')",
        "CREATE OR REPLACE MACRO INITCAP(s) AS CONCAT(UPPER(SUBSTR(CAST(s AS VARCHAR), 1, 1)), LOWER(SUBSTR(CAST(s AS VARCHAR), 2)))",
    ]
    for sql in macros:
        try:
            conn.execute(sql)
        except Exception as e:
            print(f"[DuckDB] Aviso ao registrar macro: {e}")


def _load_parquet_into_duckdb(conn):
    """Registra todos os arquivos .parquet como VIEWs (leitura) ou TABLEs (mutáveis)."""
    if not os.path.exists(PARQUET_DIR):
        os.makedirs(PARQUET_DIR, exist_ok=True)

    for fname in sorted(os.listdir(PARQUET_DIR)):
        if not fname.lower().endswith(".parquet"):
            continue
        tbl_name = os.path.splitext(fname)[0].upper()
        fpath = os.path.join(PARQUET_DIR, fname).replace("\\", "/")
        if tbl_name in MUTABLE_TABLES:
            conn.execute(f'CREATE OR REPLACE TABLE "{tbl_name}" AS SELECT * FROM read_parquet(\'{fpath}\')')
        else:
            conn.execute(f'CREATE OR REPLACE VIEW "{tbl_name}" AS SELECT * FROM read_parquet(\'{fpath}\')')


def _get_master_conn():
    global _MASTER_CONN
    with _ENGINE_LOCK:
        if _MASTER_CONN is None:
            conn = duckdb.connect(":memory:")
            _register_oracle_macros(conn)
            _load_parquet_into_duckdb(conn)
            _MASTER_CONN = conn
        return _MASTER_CONN


def reload_table(table_name):
    """Recarrega uma tabela ou view específica após importação de arquivo."""
    tbl = table_name.upper()
    fpath = os.path.join(PARQUET_DIR, f"{tbl}.parquet").replace("\\", "/")
    if not os.path.exists(fpath):
        return
    with _ENGINE_LOCK:
        conn = _get_master_conn()
        if tbl in MUTABLE_TABLES:
            conn.execute(f'CREATE OR REPLACE TABLE "{tbl}" AS SELECT * FROM read_parquet(\'{fpath}\')')
        else:
            conn.execute(f'CREATE OR REPLACE VIEW "{tbl}" AS SELECT * FROM read_parquet(\'{fpath}\')')


def _persist_mutable_table(conn, table_name):
    tbl = table_name.upper()
    if tbl not in MUTABLE_TABLES:
        return
    fpath = os.path.join(PARQUET_DIR, f"{tbl}.parquet").replace("\\", "/")
    conn.execute(f'COPY "{tbl}" TO \'{fpath}\' (FORMAT PARQUET, COMPRESSION ZSTD)')


def _translate_sqlite_isms(sql):
    """Adapta pequenas particularidades de sintaxe SQLite usadas internamente pelo servidor."""
    # INSERT OR IGNORE INTO MRL_PONTOEXTRAPRODUTO (SEQPONTOEXTRA, SEQPRODUTO, STATUS) VALUES (...)
    m = re.match(
        r"^\s*INSERT\s+OR\s+IGNORE\s+INTO\s+([A-Za-z0-9_]+)\s*\(([^)]+)\)\s*VALUES\s*\((.+)\)\s*;?\s*$",
        sql,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if m:
        tbl = m.group(1).upper()
        cols = [c.strip() for c in m.group(2).split(",")]
        vals_raw = m.group(3).strip()
        if tbl == "MRL_PONTOEXTRAPRODUTO" and len(cols) >= 2:
            return (
                f'INSERT INTO "{tbl}" ({m.group(2)}) '
                f"SELECT {vals_raw} WHERE NOT EXISTS ("
                f'SELECT 1 FROM "{tbl}" WHERE SEQPONTOEXTRA = ? AND SEQPRODUTO = ?)'
            ), True
        if tbl == "MRL_PONTOEXTRAPRODUTOEMPRESA" and len(cols) >= 3:
            return (
                f'INSERT INTO "{tbl}" ({m.group(2)}) '
                f"SELECT {vals_raw} WHERE NOT EXISTS ("
                f'SELECT 1 FROM "{tbl}" WHERE SEQPONTOEXTRA = ? AND SEQPRODUTO = ? AND NROEMPRESA = ?)'
            ), True
    return sql, False


class DuckDBCompatCursor:
    def __init__(self, conn_wrapper):
        self._wrapper = conn_wrapper
        self._cursor = conn_wrapper._conn.cursor()
        self.description = None
        self.rowcount = -1
        self._columns = []

    def execute(self, sql, params=None):
        with _ENGINE_LOCK:
            adapted_sql, is_insert_ignore = _translate_sqlite_isms(sql)
            exec_params = params

            if is_insert_ignore and params is not None:
                p_list = list(params)
                if "MRL_PONTOEXTRAPRODUTOEMPRESA" in adapted_sql.upper():
                    exec_params = p_list + p_list[:3]
                else:
                    exec_params = p_list + p_list[:2]

            if exec_params is not None:
                self._cursor.execute(adapted_sql, exec_params)
            else:
                self._cursor.execute(adapted_sql)

            self.description = self._cursor.description
            self._columns = [d[0] for d in self.description] if self.description else []

            # Detectar DML para rowcount e persistência
            m_dml = re.match(r"^\s*(INSERT|UPDATE|DELETE)\b", adapted_sql, flags=re.IGNORECASE)
            if m_dml:
                # DuckDB retorna contagem de linhas afetadas no fetchone() para DML
                try:
                    cnt_row = self._cursor.fetchone()
                    self.rowcount = int(cnt_row[0]) if cnt_row and cnt_row[0] is not None else 0
                except Exception:
                    self.rowcount = 0
                self.description = None
                self._columns = []

                for tbl in MUTABLE_TABLES:
                    if re.search(rf"\b{tbl}\b", adapted_sql, flags=re.IGNORECASE):
                        self._wrapper._dirty_tables.add(tbl)
            else:
                self.rowcount = -1

            return self

    def fetchone(self):
        row = self._cursor.fetchone()
        if row is None:
            return None
        return DictRow(self._columns, row)

    def fetchall(self):
        rows = self._cursor.fetchall()
        return [DictRow(self._columns, r) for r in rows]

    def fetchmany(self, size=500):
        rows = self._cursor.fetchmany(size)
        return [DictRow(self._columns, r) for r in rows]


class DuckDBCompatConnection:
    def __init__(self):
        self._conn = _get_master_conn()
        self._dirty_tables = set()

    def cursor(self):
        return DuckDBCompatCursor(self)

    def execute(self, sql, params=None):
        cur = self.cursor()
        cur.execute(sql, params)
        return cur

    def commit(self):
        with _ENGINE_LOCK:
            for tbl in list(self._dirty_tables):
                _persist_mutable_table(self._conn, tbl)
            self._dirty_tables.clear()

    def rollback(self):
        with _ENGINE_LOCK:
            for tbl in list(self._dirty_tables):
                reload_table(tbl)
            self._dirty_tables.clear()

    def close(self):
        # Conexão compartilhada em memória permanece aberta
        pass


def get_db_connection():
    return DuckDBCompatConnection()


def list_tables(include_colunas=False):
    with _ENGINE_LOCK:
        conn = _get_master_conn()
        rows = conn.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' ORDER BY table_name"
        ).fetchall()
        names = [r[0] for r in rows]
        if not include_colunas:
            names = [n for n in names if n.upper() != "COLUNAS"]
        return names


def get_table_info(tbl_name):
    with _ENGINE_LOCK:
        conn = _get_master_conn()
        rows = conn.execute(f'DESCRIBE "{tbl_name}"').fetchall()
        cols = []
        for idx, r in enumerate(rows):
            cols.append({
                "cid": idx,
                "name": r[0],
                "type": r[1],
                "notnull": False,
                "pk": False,
            })
        return cols
