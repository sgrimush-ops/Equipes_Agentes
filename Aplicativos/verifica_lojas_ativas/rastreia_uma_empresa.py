import glob
import os
import pandas as pd

BASE_DIR = r"c:\Users\usr\Downloads\Equipes_Agentes\Aplicativos"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CD_EMPRESA = "015"


def encontrar_query_parquet():
    """Localiza o arquivo query.parquet mais recente dentro de Aplicativos."""
    arquivos = glob.glob(os.path.join(BASE_DIR, "**", "query.parquet"), recursive=True)
    if not arquivos:
        print("Erro: query.parquet nao encontrado.")
        return None
    mais_recente = max(arquivos, key=os.path.getmtime)
    print(f"Lendo base: {mais_recente}")
    return mais_recente


def to_num(series):
    """Converte serie com possivel virgula decimal para numerico."""
    tratada = (
        series.astype(str)
        .str.replace(",", ".", regex=False)
        .str.replace(" ", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(tratada, errors="coerce").fillna(0)


def buscar_coluna(colunas, termo, excluir=None):
    """Encontra a primeira coluna que contem o termo (case-insensitive)."""
    for col in colunas:
        nome = col.lower()
        if termo in nome and (excluir is None or excluir not in nome):
            return col
    return None


def rodar_rastreio():
    path_parquet = encontrar_query_parquet()
    if not path_parquet:
        return

    df = pd.read_parquet(path_parquet)
    cols = list(df.columns)

    col_prod = buscar_coluna(cols, "produto")
    col_desc = buscar_coluna(cols, "descri")
    col_emp = buscar_coluna(cols, "empresa") or buscar_coluna(cols, "loja")
    col_status = buscar_coluna(cols, "status")
    col_estoque = buscar_coluna(cols, "disponivel")
    col_venda = buscar_coluna(cols, "qtd_vendida")
    col_ped_compra = buscar_coluna(cols, "pedcompra")
    col_ped_transf = buscar_coluna(cols, "pedtransf")
    col_depto = buscar_coluna(cols, "departamento")
    col_comprador = buscar_coluna(cols, "comprador")
    col_forn = buscar_coluna(cols, "fornecedor", excluir="cod_")

    if not col_prod or not col_emp:
        print(f"Colunas obrigatorias nao identificadas! Encontradas: {cols}")
        return

    df_validos = df.dropna(subset=[col_prod, col_emp]).copy()

    if col_status:
        df_ativos = df_validos[
            df_validos[col_status].astype(str).str.strip().str.upper().isin(["A", "ATIVO"])
        ].copy()
    else:
        df_ativos = df_validos.copy()

    df_ativos["_EMP_FMT"] = (
        df_ativos[col_emp]
        .astype(str)
        .str.replace(".0", "", regex=False)
        .str.strip()
        .str.zfill(3)
    )

    if col_estoque:
        df_ativos["_ESTOQUE_NUM"] = to_num(df_ativos[col_estoque])
    if col_venda:
        df_ativos["_VENDA_NUM"] = to_num(df_ativos[col_venda])
    if col_ped_compra:
        df_ativos["_PED_COMPRA_NUM"] = to_num(df_ativos[col_ped_compra])
    if col_ped_transf:
        df_ativos["_PED_TRANSF_NUM"] = to_num(df_ativos[col_ped_transf])

    # Separa empresas de venda (tudo exceto o CD 015) e registros do CD
    df_venda = df_ativos[df_ativos["_EMP_FMT"] != CD_EMPRESA]
    df_cd = df_ativos[df_ativos["_EMP_FMT"] == CD_EMPRESA]

    # Produtos ativos em exatamente 1 empresa de venda
    lojas_por_prod = df_venda.groupby(col_prod)["_EMP_FMT"].unique()
    prods_uma_empresa = lojas_por_prod[lojas_por_prod.apply(len) == 1]

    if prods_uma_empresa.empty:
        print("\nNenhum produto ativo em apenas uma empresa de venda foi encontrado.")
        return

    ids_alvo = set(prods_uma_empresa.index)
    df_alvo_venda = df_venda[df_venda[col_prod].isin(ids_alvo)].copy()
    df_alvo_all = df_ativos[df_ativos[col_prod].isin(ids_alvo)].copy()
    cd_ativos_set = set(df_cd[col_prod].unique())

    # Metadados do produto a partir do registro da empresa de venda ativa
    meta = df_alvo_venda.drop_duplicates(subset=[col_prod]).set_index(col_prod)

    estoque_cd_map = (
        df_cd[df_cd[col_prod].isin(ids_alvo)].groupby(col_prod)["_ESTOQUE_NUM"].sum()
        if col_estoque
        else pd.Series(dtype=float)
    )
    venda_total_map = (
        df_alvo_all.groupby(col_prod)["_VENDA_NUM"].sum()
        if col_venda
        else pd.Series(dtype=float)
    )
    ped_compra_map = (
        df_alvo_all.groupby(col_prod)["_PED_COMPRA_NUM"].sum()
        if col_ped_compra
        else pd.Series(dtype=float)
    )
    ped_transf_map = (
        df_alvo_all.groupby(col_prod)["_PED_TRANSF_NUM"].sum()
        if col_ped_transf
        else pd.Series(dtype=float)
    )

    resultados = []
    for cod_prod, lojas in prods_uma_empresa.items():
        empresa_unica = lojas[0]
        row_meta = meta.loc[cod_prod]
        resultados.append({
            "Codigo_Produto": cod_prod,
            "Descricao": row_meta[col_desc] if col_desc else "",
            "Departamento": row_meta[col_depto] if col_depto else "",
            "Comprador": row_meta[col_comprador] if col_comprador else "",
            "Fornecedor": row_meta[col_forn] if col_forn else "",
            "Empresa_Venda_Ativa": empresa_unica,
            "Ativo_No_CD": "SIM" if cod_prod in cd_ativos_set else "NAO",
            "Estoque_Loja_Ativa": float(row_meta["_ESTOQUE_NUM"]) if col_estoque else 0.0,
            "Estoque_CD": float(estoque_cd_map.get(cod_prod, 0.0)),
            "Venda_Total": float(venda_total_map.get(cod_prod, 0.0)),
            "Pedidos_Fornecedor": float(ped_compra_map.get(cod_prod, 0.0)),
            "Pedidos_CD": float(ped_transf_map.get(cod_prod, 0.0)),
        })

    df_resultado = pd.DataFrame(resultados).sort_values(
        by=["Empresa_Venda_Ativa", "Departamento", "Codigo_Produto"]
    )

    path_saida = os.path.join(SCRIPT_DIR, "resultado_uma_empresa.xlsx")
    df_resultado.to_excel(path_saida, index=False)

    print(f"\n[OK] Rastreio concluido! Encontrados {len(df_resultado)} produtos ativos em apenas 1 empresa de venda.")
    print(f"Arquivo salvo em: {path_saida}\n")
    print("Distribuicao por Empresa de Venda:")
    print(df_resultado["Empresa_Venda_Ativa"].value_counts().sort_index().to_string())


if __name__ == "__main__":
    rodar_rastreio()
