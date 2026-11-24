# data.py
import pandas as pd
from datetime import datetime
import os
import sys


def confirmar_query_desatualizado(caminho_arquivo: str) -> bool:
    """Verifica se query.txt é de dias anteriores e pede confirmação para continuar."""
    if not os.path.exists(caminho_arquivo):
        print(f"[ERRO] Arquivo não encontrado: {caminho_arquivo}")
        return False

    data_mod = datetime.fromtimestamp(os.path.getmtime(caminho_arquivo))
    hoje = datetime.now().date()
    if data_mod.date() >= hoje:
        return True

    aviso = (
        f"ATENÇÃO: O arquivo 'query.txt' foi atualizado em "
        f"{data_mod.strftime('%d/%m/%Y às %H:%M:%S')}, "
        f"que é anterior ao dia atual ({hoje.strftime('%d/%m/%Y')})."
    )
    print(f"\n[ALERTA] {aviso}")

    if sys.stdin and sys.stdin.isatty():
        resposta = input("Deseja gerar o script mesmo assim? (S/N): ").strip().upper()
        return resposta in {"S", "SIM"}

    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        continuar = messagebox.askyesno(
            "Arquivo query.txt desatualizado",
            f"{aviso}\n\nDeseja gerar os arquivos mesmo assim?",
            parent=root,
        )
        root.destroy()
        return bool(continuar)
    except Exception:
        return False


# Descobre o diretório real onde o data.py está localizado na máquina
base_dir = os.path.dirname(os.path.abspath(__file__))

# Registra a data atual do computador
data_hoje = datetime.now().strftime('%d_%m_%Y')

# 1. Carregar os arquivos query txt do mesmo diretório
arquivo_origem = os.path.join(base_dir, 'query.txt')
if not confirmar_query_desatualizado(arquivo_origem):
    print("[CANCELADO] Execução cancelada pelo usuário.")
    sys.exit(0)

df_query = pd.read_csv(arquivo_origem, sep=';', encoding='latin1')

# 2. Sanitizar e Salvar o resultado
# REGRA ESTRUTURAL OBRIGATÓRIA: NUNCA alterar as vírgulas (,). O ponto (.) desconfigura planilhas Excel adjacentes que os visualizam, agindo localmente como milhar.
# Força apenas a conversão genérica (object) para string definitiva (evitando falha do Parquet PyArrow em tipos mistos).
for coluna in df_query.select_dtypes(include=['object']).columns:
    df_query[coluna] = df_query[coluna].astype(str)

arquivo_parquet = os.path.join(base_dir, 'query.parquet')
df_query.to_parquet(arquivo_parquet, index=False)

dir_csv = os.path.join(base_dir, 'arquivo_csv')
os.makedirs(dir_csv, exist_ok=True)
nome_arquivo_csv = f'query_{data_hoje}.csv'
arquivo_csv = os.path.join(dir_csv, nome_arquivo_csv)
df_query.to_csv(arquivo_csv, index=False, sep=';', encoding='utf-8-sig')

print(f"Conversão concluída! Arquivos salvos na pasta:")
print(f" -> {arquivo_parquet}")
print(f" -> {arquivo_csv}")

# 3. Teste de Validação e Comparação de Integridade
print("\nIniciando verificação de integridade entre os arquivos...")
df_check_parquet = pd.read_parquet(arquivo_parquet)
df_check_csv = pd.read_csv(arquivo_csv, sep=';', encoding='utf-8-sig')

# Comparando se a quantidade de linhas e colunas batem perfeitamente
linhas_pq, cols_pq = df_check_parquet.shape
linhas_csv, cols_csv = df_check_csv.shape

if (linhas_pq == linhas_csv) and (cols_pq == cols_csv):
    print(f"[OK] SUCESSO: COMPARACAO OK! Ambos os arquivos contêm {linhas_pq} linhas e {cols_pq} colunas intactas.")
else:
    print(f"[ALERTA] Divergência detectada. Parquet ({linhas_pq}x{cols_pq}) vs CSV ({linhas_csv}x{cols_csv}).")
# Executa a preparação do CSV de supply via a action do GAM
import sys
_gam_path = os.path.join(os.path.dirname(base_dir), 'GAM')
if _gam_path not in sys.path:
    sys.path.insert(0, _gam_path)

try:
    from actions.acao_preparar_manual_supply import get_action
    action = get_action()
    # Muda temporariamente o CWD para o diretório do GAM, onde bd_saida/ existe
    _original_cwd = os.getcwd()
    os.chdir(_gam_path)
    action.execute(update_callback=lambda d: print(d.get('log') or d.get('status') or d.get('error', '')))
    os.chdir(_original_cwd)
    print("[OK] Preparacao do supply concluida!")
except Exception as e:
    print(f"⚠️ Aviso: Não foi possível executar a preparação do supply: {e}")



# Executar a sincronização com AppSheet
print("\n[INFO] Iniciando sincronização com AppSheet...")
try:
    import subprocess
    sync_script_path = os.path.join(base_dir, 'sync_query_to_sheets.py')
    subprocess.run([sys.executable, sync_script_path], check=True, cwd=base_dir)
except Exception as e:
    print(f"⚠️ Aviso: Falha ao executar a sincronização com AppSheet: {e}")

# Executar a sincronização com o Servidor Local da Empresa
print("\n[INFO] Iniciando sincronização com o Servidor Local da Empresa...")
try:
    upload_db_path = os.path.join(base_dir, 'upload_direto_banco.py')
    subprocess.run([sys.executable, upload_db_path], check=True, cwd=base_dir)
except Exception as e:
    print(f"⚠️ Aviso: Falha ao sincronizar com o servidor local: {e}")

print("\n[OK] Processo de geração e sincronização concluído com sucesso!")   