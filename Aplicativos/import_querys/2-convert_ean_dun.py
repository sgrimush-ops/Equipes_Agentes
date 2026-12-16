# barras.py
# Converte ean_dun.txt -> ean_dun.parquet
# Padrão: pathlib, sep=';', encoding='utf-8-sig', saneamento de EAN/Código sem decimal
import json
import os
import urllib.error
import urllib.request
import pandas as pd
from pathlib import Path

if __name__ == '__main__':
    os.chdir(Path(__file__).parent.resolve())

base_dir = Path(__file__).parent.resolve()

arquivo_txt    = base_dir / 'ean_dun.txt'
arquivo_parquet = base_dir / 'ean_dun.parquet'

# 1. Verificação de existência
if not arquivo_txt.exists():
    print(f"[ERRO] Arquivo não encontrado: {arquivo_txt}")
    raise SystemExit(1)

print(f"[INFO] Lendo: {arquivo_txt}")

# 2. Ingestão respeitando o padrão Pt-BR (sep=';', encoding='utf-8-sig')
df = pd.read_csv(
    arquivo_txt,
    sep=';',
    encoding='cp1252',
    dtype=str,          # lê tudo como string para evitar imposição de tipo prematura
    low_memory=False
)

print(f"   {len(df)} registros carregados — colunas: {list(df.columns)}")

# 3. Saneamento conforme rules.md §6
#    EAN_DUN e CODIGO_PRODUTO: sem vírgula/decimal, inteiro puro como string limpa
for col in ['EAN_DUN', 'CODIGO_PRODUTO']:
    if col in df.columns:
        # Remove espaços extras, converte para numérico e descarta casas decimais
        df[col] = (
            df[col]
            .str.strip()
            .apply(lambda v: str(int(float(v))) if pd.notna(v) and v != '' else '')
        )

# Demais colunas de texto: strip simples
for col in df.select_dtypes(include=['object', 'str']).columns:
    df[col] = df[col].str.strip()

# Elimina todas as ocorrências de códigos EAN_DUN duplicados (keep=False)
if 'EAN_DUN' in df.columns:
    qtd_antes = len(df)
    eans_dup = df['EAN_DUN'][df['EAN_DUN'].duplicated(keep=False)].nunique()
    df = df.drop_duplicates(subset=['EAN_DUN'], keep=False).copy()
    qtd_removidos = qtd_antes - len(df)
    print(f"[INFO] EAN_DUN duplicados removidos: {eans_dup} códigos ({qtd_removidos} linhas eliminadas). Restantes: {len(df)} registros.")

# Garante tipagem compatível com Parquet (sem object misto)
for col in df.select_dtypes(include=['object']).columns:
    df[col] = df[col].astype('string')

# 4. Exportar para Parquet
df.to_parquet(arquivo_parquet, index=False)
print(f"[SUCESSO] Parquet gerado: {arquivo_parquet}")

# 5. Validação de integridade
df_check = pd.read_parquet(arquivo_parquet)
if df_check.shape == df.shape:
    print(f"[SUCESSO] {df_check.shape[0]} linhas × {df_check.shape[1]} colunas intactas.")
else:
    print(f"[ALERTA] Divergência: origem {df.shape} vs parquet {df_check.shape}")
    raise SystemExit(1)

# 6. Sincronização com o Servidor APP_Bak (192.168.50.211)
URL_UPLOAD_EAN = "http://192.168.50.211:8000/api/admin/upload-ean-dun"
sync_token = os.getenv("APP_SYNC_TOKEN", "").strip()
headers = {"Content-Type": "application/octet-stream"}
if sync_token:
    headers["X-Sync-Token"] = sync_token

tamanho_mb = round(arquivo_parquet.stat().st_size / (1024 * 1024), 2)
print(f"\n[INFO] Enviando ean_dun.parquet ({tamanho_mb} MB) para {URL_UPLOAD_EAN}...")

try:
    req = urllib.request.Request(
        URL_UPLOAD_EAN,
        data=arquivo_parquet.read_bytes(),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        corpo = resp.read().decode("utf-8")
        try:
            res_json = json.loads(corpo)
            msg = res_json.get("message", "Atualizado com sucesso")
        except Exception:
            msg = corpo
        print(f"[SUCESSO] Servidor atualizado: {msg}")
except urllib.error.HTTPError as e:
    detalhe = e.read().decode("utf-8", errors="replace")
    print(f"[AVISO] Falha HTTP ({e.code}) ao enviar para o servidor: {detalhe}")
except urllib.error.URLError as e:
    print(f"[AVISO] Não foi possível conectar ao servidor 192.168.50.211:8000: {e}")
except Exception as e:
    print(f"[AVISO] Falha inesperada ao enviar para o servidor: {e}")
