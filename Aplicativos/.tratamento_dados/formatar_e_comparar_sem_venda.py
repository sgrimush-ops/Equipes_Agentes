import pathlib
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

DATA_DIR = pathlib.Path("Aplicativos/.tratamento_dados")
TXT_PATH = DATA_DIR / "sem_venda.txt"
OLD_XLSX_PATH = DATA_DIR / "sem_venda.xlsx"
OUT_XLSX_PATH = DATA_DIR / "sem_venda_23_11_2026.xlsx"

COLS = [
    "DEPTO", "COMPRADOR", "CODIGO", "DESCRICAO", "LOJA", "ABAST",
    "ESTOQUE", "ULT_VENDA", "DIAS_SEM_VDA", "ULT_ENTRADA", "DIAS_SEM_ENT", "CADASTRO"
]
DATE_COLS = ["ULT_VENDA", "ULT_ENTRADA", "CADASTRO"]
INT_COLS = ["CODIGO", "LOJA", "ESTOQUE", "DIAS_SEM_VDA", "DIAS_SEM_ENT"]

HEADER_FILL = PatternFill("solid", fgColor="1B365D")
HEADER_FONT = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
ZEBRA_FILL = PatternFill("solid", fgColor="F2F5F9")
WHITE_FILL = PatternFill("solid", fgColor="FFFFFF")
BODY_FONT = Font(name="Segoe UI", size=9, bold=False, color="1F2937")
BOLD_FONT = Font(name="Segoe UI", size=9, bold=True, color="1F2937")

STATUS_FILLS = {
    "NOVO": PatternFill("solid", fgColor="FEE2E2"),       # vermelho suave (entrou sem venda)
    "SAIU": PatternFill("solid", fgColor="DCFCE7"),       # verde suave (saiu da lista)
    "PERMANECE": PatternFill("solid", fgColor="FEF3C7"),  # amarelo suave
}

THIN_SIDE = Side(style="thin", color="D1D5DB")
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)


def ler_txt(caminho: pathlib.Path) -> pd.DataFrame:
    """Lê o arquivo sem_venda.txt com fallback de encoding e tipagem."""
    for enc in ("utf-8-sig", "latin1"):
        try:
            df = pd.read_csv(caminho, sep=";", encoding=enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError(f"Não foi possível decodificar {caminho}")

    df.columns = [str(c).strip() for c in df.columns]
    df = df[COLS].copy()
    for col in DATE_COLS:
        df[col] = pd.to_datetime(df[col], dayfirst=True, errors="coerce")
    for col in INT_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Float64").round(0).astype("Int64")
    for col in ["DEPTO", "COMPRADOR", "DESCRICAO", "ABAST"]:
        df[col] = df[col].astype(str).str.strip()
    return df


def ler_xlsx_anterior(caminho: pathlib.Path) -> pd.DataFrame:
    """Lê a aba 'Sem Venda' do arquivo anterior mantendo as 12 colunas oficiais."""
    df = pd.read_excel(caminho, sheet_name="Sem Venda", usecols="A:L")
    df.columns = [str(c).strip() for c in df.columns]
    df = df[COLS].copy()
    for col in DATE_COLS:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    for col in INT_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Float64").round(0).astype("Int64")
    for col in ["DEPTO", "COMPRADOR", "DESCRICAO", "ABAST"]:
        df[col] = df[col].astype(str).str.strip()
    return df


def montar_comparativo(df_atual: pd.DataFrame, df_ant: pd.DataFrame) -> pd.DataFrame:
    """Compara atual x anterior pela chave (CODIGO, LOJA)."""
    merged = pd.merge(
        df_atual,
        df_ant,
        on=["CODIGO", "LOJA"],
        how="outer",
        suffixes=("_ATUAL", "_ANT"),
        indicator=True,
    )

    status_map = {"left_only": "NOVO", "right_only": "SAIU", "both": "PERMANECE"}
    merged["STATUS"] = merged["_merge"].map(status_map)

    merged["DEPTO"] = merged["DEPTO_ATUAL"].combine_first(merged["DEPTO_ANT"])
    merged["COMPRADOR"] = merged["COMPRADOR_ATUAL"].combine_first(merged["COMPRADOR_ANT"])
    merged["DESCRICAO"] = merged["DESCRICAO_ATUAL"].combine_first(merged["DESCRICAO_ANT"])
    merged["ABAST"] = merged["ABAST_ATUAL"].combine_first(merged["ABAST_ANT"])

    merged["ESTOQUE_ANT"] = merged["ESTOQUE_ANT"].fillna(0).astype(int)
    merged["ESTOQUE_ATUAL"] = merged["ESTOQUE_ATUAL"].fillna(0).astype(int)
    merged["DIF_ESTOQUE"] = merged["ESTOQUE_ATUAL"] - merged["ESTOQUE_ANT"]

    merged["DIAS_SEM_VDA_ANT"] = merged["DIAS_SEM_VDA_ANT"]
    merged["DIAS_SEM_VDA_ATUAL"] = merged["DIAS_SEM_VDA_ATUAL"]
    merged["DIF_DIAS_SEM_VDA"] = (
        merged["DIAS_SEM_VDA_ATUAL"].fillna(0) - merged["DIAS_SEM_VDA_ANT"].fillna(0)
    ).astype(int)

    cols_comp = [
        "STATUS",
        "DEPTO",
        "COMPRADOR",
        "CODIGO",
        "DESCRICAO",
        "LOJA",
        "ABAST",
        "ESTOQUE_ANT",
        "ESTOQUE_ATUAL",
        "DIF_ESTOQUE",
        "ULT_VENDA_ANT",
        "ULT_VENDA_ATUAL",
        "DIAS_SEM_VDA_ANT",
        "DIAS_SEM_VDA_ATUAL",
        "DIF_DIAS_SEM_VDA",
        "ULT_ENTRADA_ATUAL",
        "DIAS_SEM_ENT_ATUAL",
    ]
    comp = merged[cols_comp].copy()
    ordem_status = {"NOVO": 0, "PERMANECE": 1, "SAIU": 2}
    comp["_ord"] = comp["STATUS"].map(ordem_status)
    comp = comp.sort_values(["_ord", "DEPTO", "COMPRADOR", "DESCRICAO", "LOJA"]).drop(columns=["_ord"])
    return comp


def estilizar_aba(
    ws,
    df: pd.DataFrame,
    date_cols: set,
    int_cols: set,
    center_cols: set,
    status_col: str = None,
    congelar: bool = True,
    filtro: bool = True,
):
    """Escreve DataFrame na aba e aplica estilo corporativo padrao."""
    headers = list(df.columns)
    ws.append(headers)

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(1, col_idx)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = CELL_BORDER
    ws.row_dimensions[1].height = 24

    for row_idx, row in enumerate(df.itertuples(index=False), start=2):
        clean_row = [None if pd.isna(v) else (v.to_pydatetime() if hasattr(v, "to_pydatetime") else v) for v in row]
        ws.append(clean_row)
        base_fill = ZEBRA_FILL if row_idx % 2 == 0 else WHITE_FILL
        status_val = getattr(row, status_col) if status_col else None

        for col_idx, col_name in enumerate(headers, start=1):
            cell = ws.cell(row_idx, col_idx)
            cell.font = BODY_FONT
            cell.border = CELL_BORDER
            if col_name == status_col and status_val in STATUS_FILLS:
                cell.fill = STATUS_FILLS[status_val]
                cell.font = BOLD_FONT
            else:
                cell.fill = base_fill

            if col_name in date_cols:
                cell.number_format = "dd/mm/yyyy"
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif col_name in int_cols:
                cell.number_format = "0" if col_name == "CODIGO" else "#,##0"
                horiz = "center" if col_name in center_cols else "right"
                cell.alignment = Alignment(horizontal=horiz, vertical="center")
            elif col_name in center_cols:
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

    if congelar:
        ws.freeze_panes = "A2"
    if filtro and len(df) > 0:
        last_col = get_column_letter(len(headers))
        ws.auto_filter.ref = f"A1:{last_col}{len(df) + 1}"

    for col_idx, col_name in enumerate(headers, start=1):
        max_len = len(str(col_name))
        for val in df[col_name].dropna().head(500):
            s = val.strftime("%d/%m/%Y") if hasattr(val, "strftime") else str(val)
            if len(s) > max_len:
                max_len = len(s)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 11), 50)


def escrever_resumo(ws, df_comp: pd.DataFrame, total_ant: int, total_atual: int):
    """Gera aba Resumo com blocos por Status, Departamento e Comprador."""
    est_ant_total = int(df_comp["ESTOQUE_ANT"].sum())
    est_atual_total = int(df_comp["ESTOQUE_ATUAL"].sum())

    res_status = (
        df_comp.groupby("STATUS", as_index=False)
        .agg(
            QTD_ITENS_LOJA=("CODIGO", "count"),
            ESTOQUE_ANT=("ESTOQUE_ANT", "sum"),
            ESTOQUE_ATUAL=("ESTOQUE_ATUAL", "sum"),
            DIF_ESTOQUE=("DIF_ESTOQUE", "sum"),
        )
    )

    res_depto = (
        df_comp.assign(
            ANT=lambda d: (d["STATUS"] != "NOVO").astype(int),
            ATUAL=lambda d: (d["STATUS"] != "SAIU").astype(int),
            NOVOS=lambda d: (d["STATUS"] == "NOVO").astype(int),
            SAIRAM=lambda d: (d["STATUS"] == "SAIU").astype(int),
            PERMANECEM=lambda d: (d["STATUS"] == "PERMANECE").astype(int),
        )
        .groupby("DEPTO", as_index=False)
        .agg(
            QTD_ANT=("ANT", "sum"),
            QTD_ATUAL=("ATUAL", "sum"),
            NOVOS=("NOVOS", "sum"),
            SAIRAM=("SAIRAM", "sum"),
            PERMANECEM=("PERMANECEM", "sum"),
            ESTOQUE_ANT=("ESTOQUE_ANT", "sum"),
            ESTOQUE_ATUAL=("ESTOQUE_ATUAL", "sum"),
            DIF_ESTOQUE=("DIF_ESTOQUE", "sum"),
        )
        .sort_values("QTD_ATUAL", ascending=False)
    )

    res_comp = (
        df_comp.assign(
            ANT=lambda d: (d["STATUS"] != "NOVO").astype(int),
            ATUAL=lambda d: (d["STATUS"] != "SAIU").astype(int),
            NOVOS=lambda d: (d["STATUS"] == "NOVO").astype(int),
            SAIRAM=lambda d: (d["STATUS"] == "SAIU").astype(int),
            PERMANECEM=lambda d: (d["STATUS"] == "PERMANECE").astype(int),
        )
        .groupby("COMPRADOR", as_index=False)
        .agg(
            QTD_ANT=("ANT", "sum"),
            QTD_ATUAL=("ATUAL", "sum"),
            NOVOS=("NOVOS", "sum"),
            SAIRAM=("SAIRAM", "sum"),
            PERMANECEM=("PERMANECEM", "sum"),
            ESTOQUE_ANT=("ESTOQUE_ANT", "sum"),
            ESTOQUE_ATUAL=("ESTOQUE_ATUAL", "sum"),
            DIF_ESTOQUE=("DIF_ESTOQUE", "sum"),
        )
        .sort_values("QTD_ATUAL", ascending=False)
    )

    res_loja = (
        df_comp.assign(
            ANT=lambda d: (d["STATUS"] != "NOVO").astype(int),
            ATUAL=lambda d: (d["STATUS"] != "SAIU").astype(int),
            NOVOS=lambda d: (d["STATUS"] == "NOVO").astype(int),
            SAIRAM=lambda d: (d["STATUS"] == "SAIU").astype(int),
            PERMANECEM=lambda d: (d["STATUS"] == "PERMANECE").astype(int),
        )
        .groupby("LOJA", as_index=False)
        .agg(
            QTD_ANT=("ANT", "sum"),
            QTD_ATUAL=("ATUAL", "sum"),
            NOVOS=("NOVOS", "sum"),
            SAIRAM=("SAIRAM", "sum"),
            PERMANECEM=("PERMANECEM", "sum"),
            ESTOQUE_ANT=("ESTOQUE_ANT", "sum"),
            ESTOQUE_ATUAL=("ESTOQUE_ATUAL", "sum"),
            DIF_ESTOQUE=("DIF_ESTOQUE", "sum"),
        )
    )
    res_loja["DIF_QTD"] = res_loja["QTD_ATUAL"] - res_loja["QTD_ANT"]
    res_loja["TAXA_SAIDA"] = res_loja.apply(
        lambda r: (r["SAIRAM"] / r["QTD_ANT"]) if r["QTD_ANT"] > 0 else 0.0, axis=1
    )

    def classificar_loja(r):
        if r["QTD_ANT"] == 0 and r["QTD_ATUAL"] > 0:
            return "PIORANDO"
        if r["SAIRAM"] == 0 and r["DIF_QTD"] >= 0 and r["DIF_ESTOQUE"] >= 0:
            return "SEM ACAO / PARADA"
        if r["DIF_QTD"] < 0 and r["DIF_ESTOQUE"] < 0:
            return "MELHORANDO"
        if r["DIF_QTD"] < 0 or r["DIF_ESTOQUE"] < 0:
            return "MELHORANDO (PARCIAL)"
        if r["DIF_QTD"] == 0 and r["DIF_ESTOQUE"] == 0:
            return "SEM ACAO / PARADA"
        return "PIORANDO"

    res_loja["DESEMPENHO"] = res_loja.apply(classificar_loja, axis=1)
    ordem_perf = {
        "MELHORANDO": 0,
        "MELHORANDO (PARCIAL)": 1,
        "SEM ACAO / PARADA": 2,
        "PIORANDO": 3,
    }
    res_loja["_ord_perf"] = res_loja["DESEMPENHO"].map(ordem_perf)
    res_loja = res_loja.sort_values(
        ["_ord_perf", "DIF_QTD", "DIF_ESTOQUE", "TAXA_SAIDA"],
        ascending=[True, True, True, False],
    ).drop(columns=["_ord_perf"]).reset_index(drop=True)
    res_loja.insert(0, "RANK", range(1, len(res_loja) + 1))
    res_loja = res_loja[
        [
            "RANK", "LOJA", "QTD_ANT", "QTD_ATUAL", "DIF_QTD",
            "SAIRAM", "NOVOS", "PERMANECEM", "TAXA_SAIDA",
            "ESTOQUE_ANT", "ESTOQUE_ATUAL", "DIF_ESTOQUE", "DESEMPENHO",
        ]
    ]

    perf_fills = {
        "MELHORANDO": PatternFill("solid", fgColor="DCFCE7"),
        "MELHORANDO (PARCIAL)": PatternFill("solid", fgColor="E0F2FE"),
        "SEM ACAO / PARADA": PatternFill("solid", fgColor="FEF3C7"),
        "PIORANDO": PatternFill("solid", fgColor="FEE2E2"),
    }

    def escrever_bloco(titulo: str, df_bloco: pd.DataFrame, start_row: int) -> int:
        ws.cell(start_row, 1, titulo).font = Font(name="Segoe UI", size=11, bold=True, color="1B365D")
        r = start_row + 1
        col_names = list(df_bloco.columns)
        for c_idx, col_name in enumerate(col_names, start=1):
            c = ws.cell(r, c_idx, col_name)
            c.font = HEADER_FONT
            c.fill = HEADER_FILL
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.border = CELL_BORDER
        ws.row_dimensions[r].height = 22
        r += 1
        for i, row in enumerate(df_bloco.itertuples(index=False)):
            fill = ZEBRA_FILL if i % 2 == 1 else WHITE_FILL
            for c_idx, val in enumerate(row, start=1):
                col_name = col_names[c_idx - 1]
                c = ws.cell(r, c_idx, val)
                c.font = BODY_FONT
                c.fill = fill
                c.border = CELL_BORDER
                if col_name == "DESEMPENHO" and val in perf_fills:
                    c.fill = perf_fills[val]
                    c.font = BOLD_FONT
                    c.alignment = Alignment(horizontal="center", vertical="center")
                elif col_name == "TAXA_SAIDA":
                    c.number_format = "0.0%"
                    c.alignment = Alignment(horizontal="right", vertical="center")
                elif col_name in {"RANK", "LOJA"}:
                    c.number_format = "0"
                    c.alignment = Alignment(horizontal="center", vertical="center")
                elif isinstance(val, (int, float)):
                    c.number_format = "#,##0"
                    c.alignment = Alignment(horizontal="right", vertical="center")
                else:
                    c.alignment = Alignment(horizontal="left", vertical="center")
            r += 1
        return r + 1

    ws.cell(1, 1, "RESUMO COMPARATIVO - SEM VENDA (13/11/2026 vs 23/11/2026)").font = Font(
        name="Segoe UI", size=12, bold=True, color="1B365D"
    )
    ws.cell(2, 1, f"Total Anterior (13/11): {total_ant} | Total Atual (23/11): {total_atual} | Variacao Registros: {total_atual - total_ant:+d}").font = BOLD_FONT
    ws.cell(3, 1, f"Estoque Anterior: {est_ant_total:,} | Estoque Atual: {est_atual_total:,} | Variacao Estoque: {est_atual_total - est_ant_total:+,}").font = BOLD_FONT

    next_r = escrever_bloco("1. Por Status", res_status, 5)
    next_r = escrever_bloco("2. Por Departamento", res_depto, next_r)
    next_r = escrever_bloco("3. Por Comprador", res_comp, next_r)
    escrever_bloco("4. Ranking de Desempenho das Lojas (Melhor -> Pior)", res_loja, next_r)

    for col_idx in range(1, 14):
        if col_idx == 1:
            ws.column_dimensions[get_column_letter(col_idx)].width = 24
        elif col_idx == 13:
            ws.column_dimensions[get_column_letter(col_idx)].width = 23
        else:
            ws.column_dimensions[get_column_letter(col_idx)].width = 15

    return res_status, res_depto, res_comp, res_loja


def main():
    df_atual = ler_txt(TXT_PATH)
    df_ant = ler_xlsx_anterior(OLD_XLSX_PATH)
    df_comp = montar_comparativo(df_atual, df_ant)

    wb = openpyxl.Workbook()
    ws_atual = wb.active
    ws_atual.title = "Sem Venda"
    estilizar_aba(
        ws_atual,
        df_atual,
        date_cols={"ULT_VENDA", "ULT_ENTRADA", "CADASTRO"},
        int_cols={"CODIGO", "LOJA", "ESTOQUE", "DIAS_SEM_VDA", "DIAS_SEM_ENT"},
        center_cols={"CODIGO", "LOJA", "ABAST", "ULT_VENDA", "DIAS_SEM_VDA", "ULT_ENTRADA", "DIAS_SEM_ENT", "CADASTRO"},
    )

    ws_comp = wb.create_sheet("Comparativo")
    estilizar_aba(
        ws_comp,
        df_comp,
        date_cols={"ULT_VENDA_ANT", "ULT_VENDA_ATUAL", "ULT_ENTRADA_ATUAL"},
        int_cols={
            "CODIGO", "LOJA", "ESTOQUE_ANT", "ESTOQUE_ATUAL", "DIF_ESTOQUE",
            "DIAS_SEM_VDA_ANT", "DIAS_SEM_VDA_ATUAL", "DIF_DIAS_SEM_VDA", "DIAS_SEM_ENT_ATUAL"
        },
        center_cols={
            "STATUS", "CODIGO", "LOJA", "ABAST", "ULT_VENDA_ANT", "ULT_VENDA_ATUAL",
            "DIAS_SEM_VDA_ANT", "DIAS_SEM_VDA_ATUAL", "DIF_DIAS_SEM_VDA", "ULT_ENTRADA_ATUAL", "DIAS_SEM_ENT_ATUAL"
        },
        status_col="STATUS",
    )

    ws_resumo = wb.create_sheet("Resumo")
    res_status, res_depto, res_comp, res_loja = escrever_resumo(ws_resumo, df_comp, len(df_ant), len(df_atual))

    wb.save(OUT_XLSX_PATH)

    print(f"Arquivo salvo: {OUT_XLSX_PATH}")
    print(f"Total anterior (13/11): {len(df_ant)}")
    print(f"Total atual (23/11): {len(df_atual)}")
    print(f"Estoque anterior: {int(df_ant['ESTOQUE'].sum())} | Estoque atual: {int(df_atual['ESTOQUE'].sum())}")
    print("\n--- Por Status ---")
    print(res_status.to_string(index=False))
    print("\n--- Por Departamento ---")
    print(res_depto.to_string(index=False))
    print("\n--- Por Comprador ---")
    print(res_comp.to_string(index=False))
    print("\n--- Ranking Lojas ---")
    print(res_loja.to_string(index=False))


if __name__ == "__main__":
    main()
