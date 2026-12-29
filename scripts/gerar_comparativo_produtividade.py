import json
import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


BASE_DIR = os.path.join("Aplicativos", ".tratamento_dados")
ARQUIVO_ENTRADA = os.path.join(BASE_DIR, "a_usu.txt")
SAIDA_XLSX = os.path.join(BASE_DIR, "comparativo_produtividade_m10_m12.xlsx")
SAIDA_HTML = os.path.join(BASE_DIR, "dashboard_produtividade_m10_m12.html")

ATIVIDADES_MAP = [
    ("QTD_PEDIDOS_INCLUIDOS", "Pedidos Incluídos"),
    ("QTD_ITENS_PEDIDOS", "Itens de Pedidos"),
    ("QTD_ACORDOS_INCLUIDOS", "Acordos Incluídos"),
    ("QTD_ACORDOS_ALTERADOS", "Acordos Alterados"),
    ("QTD_PROD_DISTINTOS_EMP", "Manutenção Prod/Empresa"),
    ("QTD_PROD_PRECO_NORMAL", "Preços Normal Alterados"),
    ("QTD_PROD_PRECO_PROMOC", "Preços Promocional Alterados"),
    ("QTD_PROD_ALT_PRECO", "Total Preços Alterados"),
    ("QTD_PROD_CADASTRADOS", "Produtos Cadastrados"),
    ("QTD_PROD_ALTERADOS", "Produtos Alterados"),
    ("QTD_FAM_CADASTRADAS", "Famílias Cadastradas"),
    ("QTD_PESSOAS_CADASTRADAS", "Pessoas Cadastradas"),
    ("QTD_PESSOAS_ALTERADAS", "Pessoas Alteradas"),
    ("TOTAL_ATIVIDADES_SOMADAS", "Total Atividades Somadas"),
]


def carregar_dados() -> tuple[pd.DataFrame, list[str]]:
    """Lê o arquivo único a_usu.txt com quebra por COMPETENCIA."""
    for enc in ("utf-8-sig", "latin1"):
        try:
            df = pd.read_csv(ARQUIVO_ENTRADA, sep=";", encoding=enc, dtype={"CODUSUARIO": str, "COMPETENCIA": str})
            break
        except UnicodeDecodeError:
            continue

    df["COMPETENCIA"] = df["COMPETENCIA"].astype(str).str.strip()
    df["CODUSUARIO"] = df["CODUSUARIO"].astype(str).str.strip().str.upper()
    df["NOME"] = df["NOME"].fillna("").astype(str).str.strip()
    df["GRUPO_SETOR"] = df["GRUPO_SETOR"].fillna("SEM GRUPO").astype(str).str.strip()

    for col, _ in ATIVIDADES_MAP:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
        else:
            df[col] = 0

    competencias = sorted(df["COMPETENCIA"].unique().tolist())
    return df, competencias


def estilizar_planilha(ws, num_cols: int, num_rows: int, freeze: str = "B2") -> None:
    """Aplica estilo corporativo padrão (cabeçalho azul, zebra, bordas e larguras)."""
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    zebra_fill = PatternFill(start_color="F4F7FA", end_color="F4F7FA", fill_type="solid")
    thin_side = Side(border_style="thin", color="D9D9D9")
    border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    for col_idx in range(1, num_cols + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border

    ws.row_dimensions[1].height = 26

    for row_idx in range(2, num_rows + 1):
        for col_idx in range(1, num_cols + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.border = border
            if row_idx % 2 == 1:
                cell.fill = zebra_fill

    for col_idx in range(1, num_cols + 1):
        col_letter = get_column_letter(col_idx)
        max_len = 0
        for row_idx in range(1, min(num_rows + 1, 200)):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None and not str(val).startswith("="):
                max_len = max(max_len, len(str(val)))
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 42)

    ws.freeze_panes = freeze


def montar_comparativo_geral(wb: Workbook, df: pd.DataFrame, competencias: list[str]) -> None:
    """Cria a aba Comparativo_Geral dinâmica para todas as competências do arquivo."""
    ws = wb.active
    ws.title = "Comparativo_Geral"

    meta = (
        df.sort_values("COMPETENCIA")
        .groupby("CODUSUARIO", as_index=False)
        .agg({"NOME": "last", "GRUPO_SETOR": "last"})
    )
    piv = df.pivot_table(
        index="CODUSUARIO",
        columns="COMPETENCIA",
        values="TOTAL_ATIVIDADES_SOMADAS",
        aggfunc="sum",
        fill_value=0,
    ).reset_index()

    for c in competencias:
        if c not in piv.columns:
            piv[c] = 0

    resumo = meta.merge(piv[["CODUSUARIO"] + competencias], on="CODUSUARIO", how="left")
    resumo["TOTAL_SORT"] = resumo[competencias].sum(axis=1)
    resumo = resumo.sort_values("TOTAL_SORT", ascending=False).drop(columns=["TOTAL_SORT"])

    headers = ["CODUSUARIO", "NOME", "GRUPO_SETOR"] + competencias + [
        "Total_Periodo",
        "Media_Mensal",
        "Var_Ult_vs_Prim",
    ]
    ws.append(headers)

    first_col_idx = 4
    last_comp_idx = 3 + len(competencias)
    first_comp_letter = get_column_letter(first_col_idx)
    last_comp_letter = get_column_letter(last_comp_idx)
    total_col_idx = last_comp_idx + 1
    media_col_idx = last_comp_idx + 2
    var_col_idx = last_comp_idx + 3

    for idx, (_, row) in enumerate(resumo.iterrows(), start=2):
        vals = [row["CODUSUARIO"], row["NOME"], row["GRUPO_SETOR"]]
        vals += [int(row[c]) for c in competencias]
        vals += [
            f"=SUM({first_comp_letter}{idx}:{last_comp_letter}{idx})",
            f"=AVERAGE({first_comp_letter}{idx}:{last_comp_letter}{idx})",
            f"=IF({first_comp_letter}{idx}>0,({last_comp_letter}{idx}-{first_comp_letter}{idx})/{first_comp_letter}{idx},0)",
        ]
        ws.append(vals)
        for col_i in range(first_col_idx, total_col_idx + 1):
            ws.cell(row=idx, column=col_i).number_format = "#,##0"
        ws.cell(row=idx, column=media_col_idx).number_format = "#,##0.0"
        ws.cell(row=idx, column=var_col_idx).number_format = "0.0%"

    total_rows = len(resumo) + 1
    estilizar_planilha(ws, len(headers), total_rows)
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{total_rows}"

    top_n = min(15, len(resumo)) + 1
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = f"Comparativo de Produtividade (Top 15 Usuários — {competencias[0]} a {competencias[-1]})"
    chart.y_axis.title = "Atividades"
    chart.x_axis.title = "Usuário"
    data = Reference(ws, min_col=first_col_idx, min_row=1, max_col=last_comp_idx, max_row=top_n)
    cats = Reference(ws, min_col=1, min_row=2, max_row=top_n)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.width = 24
    chart.height = 13
    chart_anchor = f"{get_column_letter(len(headers) + 2)}2"
    ws.add_chart(chart, chart_anchor)


def montar_por_atividade(wb: Workbook, df: pd.DataFrame, competencias: list[str]) -> pd.DataFrame:
    """Cria a aba Por_Atividade_Usuario filtrável por usuário e atividade com gráfico."""
    ws = wb.create_sheet("Por_Atividade_Usuario")

    meta = (
        df.sort_values("COMPETENCIA")
        .groupby("CODUSUARIO", as_index=False)
        .agg({"NOME": "last", "GRUPO_SETOR": "last"})
    )

    registros = []
    for col_orig, nome_ativ in ATIVIDADES_MAP:
        piv = df.pivot_table(
            index="CODUSUARIO",
            columns="COMPETENCIA",
            values=col_orig,
            aggfunc="sum",
            fill_value=0,
        ).reset_index()
        for c in competencias:
            if c not in piv.columns:
                piv[c] = 0
        merged = meta.merge(piv[["CODUSUARIO"] + competencias], on="CODUSUARIO", how="left")
        merged["ATIVIDADE"] = nome_ativ
        for c in competencias:
            merged[c] = merged[c].astype(int)
        merged["Total_Periodo"] = merged[competencias].sum(axis=1)
        registros.append(merged[["CODUSUARIO", "NOME", "GRUPO_SETOR", "ATIVIDADE"] + competencias + ["Total_Periodo"]])

    df_ativ = pd.concat(registros, ignore_index=True)
    df_ativ = df_ativ.sort_values(["CODUSUARIO", "Total_Periodo"], ascending=[True, False])

    headers = ["CODUSUARIO", "NOME", "GRUPO_SETOR", "ATIVIDADE"] + competencias + ["Total_Periodo"]
    ws.append(headers)

    first_comp_idx = 5
    last_comp_idx = 4 + len(competencias)
    first_comp_letter = get_column_letter(first_comp_idx)
    last_comp_letter = get_column_letter(last_comp_idx)
    total_col_idx = last_comp_idx + 1

    for idx, (_, row) in enumerate(df_ativ.iterrows(), start=2):
        vals = [row["CODUSUARIO"], row["NOME"], row["GRUPO_SETOR"], row["ATIVIDADE"]]
        vals += [int(row[c]) for c in competencias]
        vals += [f"=SUM({first_comp_letter}{idx}:{last_comp_letter}{idx})"]
        ws.append(vals)
        for col_i in range(first_comp_idx, total_col_idx + 1):
            ws.cell(row=idx, column=col_i).number_format = "#,##0"

    total_rows = len(df_ativ) + 1
    estilizar_planilha(ws, len(headers), total_rows)
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{total_rows}"

    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "Produtividade por Usuário e Atividade (Use os filtros em A1:D1)"
    chart.y_axis.title = "Quantidade"
    chart.x_axis.title = "Usuário / Atividade"
    data = Reference(ws, min_col=first_comp_idx, min_row=1, max_col=last_comp_idx, max_row=min(30, total_rows))
    cats = Reference(ws, min_col=1, min_row=2, max_row=min(30, total_rows))
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.width = 24
    chart.height = 13
    ws.add_chart(chart, f"{get_column_letter(len(headers) + 2)}2")

    return df_ativ


def montar_base_completa(wb: Workbook, df: pd.DataFrame) -> None:
    """Cria a aba Base_Mensal_Completa formatada como Tabela do Excel."""
    ws = wb.create_sheet("Base_Mensal_Completa")
    cols = list(df.columns)
    ws.append(cols)
    for row in df.itertuples(index=False):
        ws.append(list(row))

    total_rows = len(df) + 1
    total_cols = len(cols)
    estilizar_planilha(ws, total_cols, total_rows)
    ref = f"A1:{get_column_letter(total_cols)}{total_rows}"
    tab = Table(displayName="TabelaBaseProdutividade", ref=ref)
    tab.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(tab)


def gerar_dashboard_html(df_ativ: pd.DataFrame, competencias: list[str]) -> None:
    """Gera dashboard HTML estático com filtros interativos de Usuário e Atividade."""
    usuarios = sorted(df_ativ["CODUSUARIO"].unique().tolist())
    atividades = [nome for _, nome in ATIVIDADES_MAP]
    dados_json = df_ativ.to_dict(orient="records")

    opcoes_usu = '<option value="TODOS">TODOS OS USUÁRIOS</option>\n' + "\n".join(
        f'<option value="{u}">{u}</option>' for u in usuarios
    )
    opcoes_ativ = "\n".join(
        f'<option value="{a}" {"selected" if a == "Total Atividades Somadas" else ""}>{a}</option>'
        for a in atividades
    )

    kpis_comp_html = "\n".join(
        f'<div class="kpi"><div class="lbl">{c}</div><div class="val" id="kpi_{c}">0</div></div>'
        for c in competencias
    )
    ths_comp_html = "".join(f'<th class="num">{c}</th>' for c in competencias)

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Produtividade Usuários Consinco — {competencias[0]} a {competencias[-1]}</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 0; background: #f4f6f9; color: #1e293b; }}
  header {{ background: #1f4e78; color: #fff; padding: 18px 28px; }}
  header h1 {{ margin: 0; font-size: 20px; }}
  header p {{ margin: 4px 0 0; font-size: 13px; opacity: 0.85; }}
  .container {{ max-width: 1280px; margin: 20px auto; padding: 0 20px; }}
  .filtros {{ display: flex; gap: 16px; flex-wrap: wrap; background: #fff; padding: 16px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); margin-bottom: 18px; }}
  .filtro-item {{ display: flex; flex-direction: column; min-width: 260px; flex: 1; }}
  .filtro-item label {{ font-size: 12px; font-weight: 600; color: #475569; margin-bottom: 6px; text-transform: uppercase; }}
  .filtro-item select {{ padding: 9px 12px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 14px; background: #fff; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 14px; margin-bottom: 18px; }}
  .kpi {{ background: #fff; padding: 16px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); border-left: 4px solid #1f4e78; }}
  .kpi .lbl {{ font-size: 12px; color: #64748b; text-transform: uppercase; }}
  .kpi .val {{ font-size: 24px; font-weight: 700; margin-top: 6px; color: #0f172a; }}
  .card {{ background: #fff; padding: 18px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); margin-bottom: 18px; overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ background: #1f4e78; color: #fff; text-align: left; padding: 10px; }}
  td {{ padding: 8px 10px; border-bottom: 1px solid #e2e8f0; }}
  tr:nth-child(even) {{ background: #f8fafc; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
</style>
</head>
<body>
<header>
  <h1>Comparativo de Produtividade por Usuário — {competencias[0]} a {competencias[-1]}</h1>
  <p>Filtre por Usuário e Atividade para analisar a evolução mensal</p>
</header>
<div class="container">
  <div class="filtros">
    <div class="filtro-item">
      <label for="selUsuario">Usuário</label>
      <select id="selUsuario" onchange="atualizar()">{opcoes_usu}</select>
    </div>
    <div class="filtro-item">
      <label for="selAtividade">Atividade</label>
      <select id="selAtividade" onchange="atualizar()">{opcoes_ativ}</select>
    </div>
  </div>
  <div class="kpis">
    {kpis_comp_html}
    <div class="kpi"><div class="lbl">Total Período</div><div class="val" id="kpiTotal">0</div></div>
    <div class="kpi"><div class="lbl">Variação ({competencias[-1]} vs {competencias[0]})</div><div class="val" id="kpiVar">0%</div></div>
  </div>
  <div class="card"><div id="grafico" style="height:460px;"></div></div>
  <div class="card">
    <table>
      <thead>
        <tr>
          <th>Usuário</th><th>Nome</th><th>Grupo / Setor</th><th>Atividade</th>
          {ths_comp_html}<th class="num">Total</th>
        </tr>
      </thead>
      <tbody id="tbody"></tbody>
    </table>
  </div>
</div>
<script>
const COMPETENCIAS = {json.dumps(competencias)};
const DADOS = {json.dumps(dados_json, ensure_ascii=False)};
const CORES = ['#94a3b8', '#64748b', '#3b82f6', '#1f4e78', '#0f172a'];

function fmt(n) {{ return Number(n).toLocaleString('pt-BR'); }}

function atualizar() {{
  const usu = document.getElementById('selUsuario').value;
  const ativ = document.getElementById('selAtividade').value;

  const filtrados = DADOS.filter(d =>
    d.ATIVIDADE === ativ && (usu === 'TODOS' || d.CODUSUARIO === usu)
  ).sort((a, b) => b.Total_Periodo - a.Total_Periodo);

  const totaisComp = {{}};
  let totalGeral = 0;
  COMPETENCIAS.forEach(c => {{
    const s = filtrados.reduce((acc, d) => acc + (d[c] || 0), 0);
    totaisComp[c] = s;
    totalGeral += s;
    document.getElementById('kpi_' + c).textContent = fmt(s);
  }});

  const prim = totaisComp[COMPETENCIAS[0]] || 0;
  const ult = totaisComp[COMPETENCIAS[COMPETENCIAS.length - 1]] || 0;
  const varPct = prim > 0 ? (((ult - prim) / prim) * 100).toFixed(1) + '%' : '0.0%';
  document.getElementById('kpiTotal').textContent = fmt(totalGeral);
  document.getElementById('kpiVar').textContent = varPct;

  let traces = [];
  if (usu === 'TODOS') {{
    const top = filtrados.slice(0, 20);
    const x = top.map(d => d.CODUSUARIO);
    traces = COMPETENCIAS.map((c, idx) => ({{
      name: c,
      x,
      y: top.map(d => d[c] || 0),
      type: 'bar',
      marker: {{ color: CORES[idx % CORES.length] }}
    }}));
  }} else {{
    const r = filtrados[0] || {{}};
    const y = COMPETENCIAS.map(c => r[c] || 0);
    traces = [{{
      name: usu,
      x: COMPETENCIAS,
      y,
      type: 'bar',
      text: y.map(v => fmt(v)),
      textposition: 'auto',
      marker: {{ color: COMPETENCIAS.map((_, i) => CORES[i % CORES.length]) }}
    }}];
  }}

  Plotly.newPlot('grafico', traces, {{
    title: `${{ativ}} — ${{usu === 'TODOS' ? 'Top 20 Usuários' : usu}}`,
    barmode: 'group',
    margin: {{ t: 50, l: 60, r: 20, b: 80 }}
  }}, {{ responsive: true }});

  document.getElementById('tbody').innerHTML = filtrados.map(d => `
    <tr>
      <td><b>${{d.CODUSUARIO}}</b></td>
      <td>${{d.NOME}}</td>
      <td>${{d.GRUPO_SETOR}}</td>
      <td>${{d.ATIVIDADE}}</td>
      ${{COMPETENCIAS.map(c => `<td class="num">${{fmt(d[c] || 0)}}</td>`).join('')}}
      <td class="num"><b>${{fmt(d.Total_Periodo)}}</b></td>
    </tr>
  `).join('');
}}

atualizar();
</script>
</body>
</html>"""

    with open(SAIDA_HTML, "w", encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    df, competencias = carregar_dados()
    wb = Workbook()
    montar_comparativo_geral(wb, df, competencias)
    df_ativ = montar_por_atividade(wb, df, competencias)
    montar_base_completa(wb, df)
    wb.save(SAIDA_XLSX)
    gerar_dashboard_html(df_ativ, competencias)
    print(f"OK_XLSX: {SAIDA_XLSX}")
    print(f"OK_HTML: {SAIDA_HTML}")
    print(f"COMPETENCIAS: {competencias} | USUARIOS_DISTINTOS: {df['CODUSUARIO'].nunique()} | LINHAS_TOTAIS: {len(df)}")


if __name__ == "__main__":
    main()
