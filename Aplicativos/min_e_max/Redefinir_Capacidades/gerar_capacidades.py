import os
import sys
from pathlib import Path
import pandas as pd

def encontrar_query_parquet(base_dir: Path) -> Path:
    candidatos = [
        base_dir / "import_querys" / "query.parquet",
        base_dir.parent / "import_querys" / "query.parquet",
        base_dir / "query.parquet",
    ]
    for c in candidatos:
        if c.exists():
            return c
    encontrados = list(base_dir.parent.glob("**/query.parquet"))
    if encontrados:
        return max(encontrados, key=os.path.getmtime)
    raise FileNotFoundError("Arquivo query.parquet não encontrado.")

def gerar_tabela_capacidade():
    dir_atual = Path(__file__).parent.resolve()
    saida_excel = dir_atual / "capacidade.xlsx"
    
    # 1. Localizar fontes de dados
    pasta_aplicativos = dir_atual.parents[1]
    query_path = encontrar_query_parquet(pasta_aplicativos)
    info_path = dir_atual / "info.xlsx"
    cap_minmax_path = dir_atual.parent / "capacidade.xlsx"
    if not cap_minmax_path.exists():
        cap_minmax_path = pasta_aplicativos / "min_e_max" / "capacidade.xlsx"
    
    print(f"Lendo base de dados Parquet: {query_path}")
    df_query = pd.read_parquet(query_path)
    
    # 2. Construir mapa consolidado de capacidades de gôndola por (CODIGO_PRODUTO, EMPRESA)
    cap_map = {}
    
    # Carregar do min_e_max/capacidade.xlsx se existir
    if cap_minmax_path.exists():
        try:
            df_mm = pd.read_excel(cap_minmax_path)
            for _, r in df_mm.iterrows():
                try:
                    p = int(float(str(r.get('CODIGO_PRODUTO', -1))))
                    e = int(float(str(r.get('EMPRESA', r.get('CODIGO_EMPRESA', -1)))))
                    c = float(str(r.get('CAPACIDADE_GONDOLA', 0)))
                    if p > 0 and e > 0 and c > 0:
                        cap_map[(p, e)] = int(c) if c.is_integer() else c
                except:
                    pass
        except Exception as e:
            print(f"Aviso ao ler {cap_minmax_path.name}: {e}")
            
    # Carregar de info.xlsx (base atualizada e prioritária)
    if info_path.exists():
        try:
            df_inf = pd.read_excel(info_path)
            for _, r in df_inf.iterrows():
                try:
                    p = int(float(str(r.get('CODIGO_PRODUTO', -1))))
                    e = int(float(str(r.get('EMPRESA', r.get('CODIGO_EMPRESA', -1)))))
                    c = float(str(r.get('CAPACIDADE_GONDOLA', 0)))
                    if p > 0 and e > 0 and c > 0:
                        cap_map[(p, e)] = int(c) if c.is_integer() else c
                except:
                    pass
        except Exception as e:
            print(f"Aviso ao ler info.xlsx: {e}")
            
    print(f"Total de regras de capacidade mapeadas: {len(cap_map)}")
    
    # 3. Montar DataFrame final com todos os itens do query.parquet
    df_result = df_query.copy()

    # Normalizar códigos para inteiros
    df_result['CODIGO_PRODUTO_INT'] = pd.to_numeric(df_result['CODIGO_PRODUTO'], errors='coerce').fillna(-1).astype(int)
    df_result['CODIGO_EMPRESA_INT'] = pd.to_numeric(df_result['CODIGO_EMPRESA'], errors='coerce').fillna(-1).astype(int)

    # 3.1 Manter apenas as 14 lojas de venda (excluir CDs 15, 16, etc.) e mapear porte P, M, G
    porte_por_loja = {
        # P (agrupando PP=1 + P=4,5,7)
        1: 'P', 4: 'P', 5: 'P', 7: 'P',
        # M
        8: 'M', 13: 'M', 14: 'M',
        # G (agrupando G=2,6,11,12,17,18 + GG=3)
        2: 'G', 3: 'G', 6: 'G', 11: 'G', 12: 'G', 17: 'G', 18: 'G',
    }
    df_result = df_result[df_result['CODIGO_EMPRESA_INT'].isin(porte_por_loja.keys())].copy()
    df_result['PORTE_LOJA'] = df_result['CODIGO_EMPRESA_INT'].map(porte_por_loja)

    # 3.2 Eliminar produtos que não estão em mais de 3 lojas de venda
    lojas_por_produto = df_result.groupby('CODIGO_PRODUTO_INT')['CODIGO_EMPRESA_INT'].transform('nunique')
    removidos_poucas_lojas = df_result.loc[lojas_por_produto <= 3, 'CODIGO_PRODUTO_INT'].nunique()
    df_result = df_result[lojas_por_produto > 3].copy()

    # 3.3 Preencher capacidade de gôndola original
    df_result['CAPACIDADE_GONDOLA'] = [
        cap_map.get((p, e), None)
        for p, e in zip(df_result['CODIGO_PRODUTO_INT'], df_result['CODIGO_EMPRESA_INT'])
    ]
    df_result['CAPACIDADE_GONDOLA'] = pd.to_numeric(df_result['CAPACIDADE_GONDOLA'], errors='coerce')
    preenchidos_orig = int(df_result['CAPACIDADE_GONDOLA'].notna().sum())

    # 3.4 Preencher lojas vazias com a média do mesmo porte (P, M, G) por produto
    # Loja 1 (PP) recebe redução de 20% sobre a média P; Loja 3 (GG) recebe acréscimo de 10% sobre a média G
    fator_por_loja = {1: 0.80, 3: 1.10}
    medias_porte = df_result.groupby(['CODIGO_PRODUTO_INT', 'PORTE_LOJA'])['CAPACIDADE_GONDOLA'].transform('mean')
    fatores = df_result['CODIGO_EMPRESA_INT'].map(fator_por_loja).fillna(1.0)
    medias_ajustadas = (medias_porte * fatores).round(0)

    mask_vazio = df_result['CAPACIDADE_GONDOLA'].isna() & medias_ajustadas.notna()
    preenchidos_media = int(mask_vazio.sum())
    preenchidos_pp = int((mask_vazio & (df_result['CODIGO_EMPRESA_INT'] == 1)).sum())
    preenchidos_gg = int((mask_vazio & (df_result['CODIGO_EMPRESA_INT'] == 3)).sum())
    df_result.loc[mask_vazio, 'CAPACIDADE_GONDOLA'] = medias_ajustadas[mask_vazio]
    df_result['CAPACIDADE_GONDOLA'] = df_result['CAPACIDADE_GONDOLA'].round(0).astype('Int64')

    # Remover colunas auxiliares temporárias e renomear CODIGO_EMPRESA -> EMPRESA (padrão min_e_max)
    df_result = df_result.drop(columns=['CODIGO_PRODUTO_INT', 'CODIGO_EMPRESA_INT', 'PORTE_LOJA'])
    if 'CODIGO_EMPRESA' in df_result.columns and 'EMPRESA' not in df_result.columns:
        df_result = df_result.rename(columns={'CODIGO_EMPRESA': 'EMPRESA'})
    
    # Ordenar por código do produto e código da empresa
    col_prod = 'CODIGO_PRODUTO'
    col_emp = 'EMPRESA' if 'EMPRESA' in df_result.columns else 'CODIGO_EMPRESA'
    if col_prod in df_result.columns and col_emp in df_result.columns:
        df_result = df_result.sort_values(by=[col_prod, col_emp]).reset_index(drop=True)
        
    print(f"Gravando planilha de capacidade: {saida_excel}...")
    df_result.to_excel(saida_excel, index=False)
    
    total = len(df_result)
    preenchidos = int(df_result['CAPACIDADE_GONDOLA'].notna().sum())
    vazios = int(df_result['CAPACIDADE_GONDOLA'].isna().sum())
    
    print("\n[OK] Planilha capacidade.xlsx gerada com sucesso!")
    print(f"Arquivo: {saida_excel}")
    print(f"Produtos eliminados (<= 3 lojas): {removidos_poucas_lojas}")
    print(f"Total de registros finais (apenas lojas de venda, > 3 lojas): {total}")
    print(f"Itens com Capacidade original: {preenchidos_orig} ({preenchidos_orig/total*100:.1f}%)")
    print(f"Itens preenchidos via media do porte (P/M/G): {preenchidos_media} ({preenchidos_media/total*100:.1f}%) [PP -20%: {preenchidos_pp} | GG +10%: {preenchidos_gg}]")
    print(f"Total com Capacidade de Gondola: {preenchidos} ({preenchidos/total*100:.1f}%)")
    print(f"Itens sem Capacidade de Gondola: {vazios} ({vazios/total*100:.1f}%)")
    print(f"Total de colunas: {len(df_result.columns)}")
    print(f"Ultima coluna: {df_result.columns[-1]}")

if __name__ == "__main__":
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except Exception:
            pass
    gerar_tabela_capacidade()
