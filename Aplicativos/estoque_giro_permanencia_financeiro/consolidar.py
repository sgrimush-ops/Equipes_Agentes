import calendar
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


BASE_DIR = Path(__file__).resolve().parent
TXT_DIR = BASE_DIR / "txt_mes"
CSV_SAIDA = BASE_DIR / "consolidado_mensal.csv"
HTML_SAIDA = BASE_DIR / "dashboard_estoque_permanencia.html"

PADRAO_MES_TXT = re.compile(r"^(\d{2})-(\d{4})\.txt$", re.IGNORECASE)

COLUNAS_NUMERICAS = [
    "ESTQ_INICIAL_VLR",
    "ESTQ_FINAL_VLR",
    "ESTQ_MEDIO_VLR",
    "ESTQ_SEM_GIRO_VLR",
    "VLR_COMPRA",
    "VENDA_LIQUIDA",
    "CMV_LIQUIDO",
    "MARGEM_BRUTA_VLR",
    "GIRO_ESTOQUE",
    "MEDIA_PERMANENCIA_DIAS",
    "ESTQ_LOJA_VLR",
    "ESTQ_DEPOSITO_VLR",
    "ESTQ_TROCA_VLR",
    "ESTQ_OUTRO_VLR",
    "ESTQ_ALMOXARIFADO_VLR",
    "ESTQ_COMERCIAL_VLR",
    "ESTQ_TOTAL_VLR",
]


def fmt_brl(valor: float) -> str:
    s = f"{valor:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_num(valor: float, casas: int = 1) -> str:
    s = f"{valor:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def dias_da_competencia(comp: str) -> int:
    ano, mes = map(int, str(comp).split("-"))
    return calendar.monthrange(ano, mes)[1]


def extrair_competencia_nome(nome_arquivo: str) -> str:
    m = PADRAO_MES_TXT.match(nome_arquivo.strip())
    if not m:
        raise ValueError(f"Nome de arquivo fora do padrao MM-AAAA.txt: {nome_arquivo}")
    mes, ano = m.group(1), m.group(2)
    return f"{ano}-{mes}"


def ler_txt(caminho: Path) -> pd.DataFrame:
    for enc in ("utf-8-sig", "latin1"):
        try:
            df = pd.read_csv(caminho, sep=";", decimal=",", encoding=enc)
            df.columns = [c.strip() for c in df.columns]
            return df
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Nao foi possivel decodificar {caminho.name}")


def badge_permanencia(dias: float, cmv: float, estq_final: float) -> str:
    if cmv <= 0 and estq_final <= 0:
        return '<span class="badge badge-neutral">0,0 d</span>'
    if cmv <= 0 and estq_final > 0:
        return '<span class="badge badge-danger">Sem venda</span>'
    if dias <= 30:
        classe = "badge-ok"
    elif dias <= 60:
        classe = "badge-warn"
    else:
        classe = "badge-danger"
    return f'<span class="badge {classe}">{fmt_num(dias, 1)} d</span>'


def listar_arquivos_mensais() -> list[Path]:
    mapa_arquivos: dict[str, Path] = {}
    if TXT_DIR.exists():
        for arq in sorted(TXT_DIR.glob("*.txt")):
            mapa_arquivos[arq.name.lower()] = arq

    for arq in sorted(BASE_DIR.glob("*.txt")):
        if PADRAO_MES_TXT.match(arq.name):
            mapa_arquivos[arq.name.lower()] = arq

    if not mapa_arquivos:
        raise FileNotFoundError(f"Nenhum arquivo .txt encontrado em {TXT_DIR} ou {BASE_DIR}")
    return [mapa_arquivos[k] for k in sorted(mapa_arquivos.keys())]


def carregar_dados() -> pd.DataFrame:
    arquivos = listar_arquivos_mensais()
    frames = []

    for arq in arquivos:
        lido = ler_txt(arq)
        if "COMPETENCIA" not in lido.columns:
            lido["COMPETENCIA"] = extrair_competencia_nome(arq.name)

        if "ESTQ_FINAL_VLR" not in lido.columns and "ESTQ_TOTAL_VLR" in lido.columns:
            lido["ESTQ_INICIAL_VLR"] = lido["ESTQ_TOTAL_VLR"]
            lido["ESTQ_FINAL_VLR"] = lido["ESTQ_TOTAL_VLR"]
            lido["ESTQ_MEDIO_VLR"] = lido["ESTQ_TOTAL_VLR"]
            lido["MEDIA_PERMANENCIA_DIAS"] = lido.get("PERMANENCIA_TOTAL_DIAS", 0.0)

        for col_loc in (
            "ESTQ_LOJA_VLR",
            "ESTQ_DEPOSITO_VLR",
            "ESTQ_TROCA_VLR",
            "ESTQ_OUTRO_VLR",
            "ESTQ_ALMOXARIFADO_VLR",
            "ESTQ_COMERCIAL_VLR",
            "ESTQ_TOTAL_VLR",
        ):
            if col_loc not in lido.columns:
                lido[col_loc] = 0.0

        frames.append(lido)

    df = pd.concat(frames, ignore_index=True)
    df["NROEMPRESA"] = pd.to_numeric(df["NROEMPRESA"], errors="coerce").fillna(0).astype(int)
    df["COMPETENCIA"] = df["COMPETENCIA"].astype(str).str.strip()
    df["DEPARTAMENTO"] = df["DEPARTAMENTO"].astype(str).str.strip()

    for col in COLUNAS_NUMERICAS:
        if col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].astype(str).str.replace(",", ".", regex=False)
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        else:
            df[col] = 0.0

    df["DIAS_CALENDARIO"] = df["COMPETENCIA"].apply(dias_da_competencia)

    mask_dias = (df["CMV_LIQUIDO"] > 100) & (df["ESTQ_MEDIO_VLR"] > 0) & (df["MEDIA_PERMANENCIA_DIAS"] > 0)
    dias_calc = df.loc[mask_dias].copy()
    dias_calc["DIAS_EST"] = (dias_calc["MEDIA_PERMANENCIA_DIAS"] * dias_calc["CMV_LIQUIDO"]) / dias_calc["ESTQ_MEDIO_VLR"]
    mapa_dias = dias_calc.groupby("COMPETENCIA")["DIAS_EST"].median().round().astype(int).to_dict()

    df["DIAS_MES"] = df["COMPETENCIA"].map(mapa_dias).fillna(df["DIAS_CALENDARIO"]).astype(int)
    df["IS_PARCIAL"] = df["DIAS_MES"] < df["DIAS_CALENDARIO"]
    df["COMPETENCIA_LBL"] = np.where(
        df["IS_PARCIAL"],
        df["COMPETENCIA"] + " (" + df["DIAS_MES"].astype(str) + "d)",
        df["COMPETENCIA"],
    )

    df = df.sort_values(["NROEMPRESA", "COMPETENCIA", "DEPARTAMENTO"]).reset_index(drop=True)
    df.to_csv(CSV_SAIDA, sep=";", decimal=",", encoding="utf-8-sig", index=False)
    return df


def compilar_visao(view_id: str, nome_visao: str, curr_df: pd.DataFrame) -> str:
    cols_soma = [
        "ESTQ_INICIAL_VLR",
        "ESTQ_FINAL_VLR",
        "ESTQ_SEM_GIRO_VLR",
        "VLR_COMPRA",
        "VENDA_LIQUIDA",
        "CMV_LIQUIDO",
        "MARGEM_BRUTA_VLR",
        "ESTQ_LOJA_VLR",
        "ESTQ_DEPOSITO_VLR",
        "ESTQ_TROCA_VLR",
        "ESTQ_OUTRO_VLR",
        "ESTQ_ALMOXARIFADO_VLR",
        "ESTQ_COMERCIAL_VLR",
        "ESTQ_TOTAL_VLR",
    ]
    mensal = (
        curr_df.groupby(["COMPETENCIA", "COMPETENCIA_LBL", "DIAS_MES"], as_index=False)[cols_soma]
        .sum()
        .sort_values("COMPETENCIA")
    )
    mensal["ESTQ_MEDIO_VLR"] = (mensal["ESTQ_INICIAL_VLR"] + mensal["ESTQ_FINAL_VLR"]) / 2.0
    mensal["PERMANENCIA_DIAS"] = np.where(
        mensal["CMV_LIQUIDO"] > 0,
        (mensal["ESTQ_MEDIO_VLR"] / mensal["CMV_LIQUIDO"]) * mensal["DIAS_MES"],
        0.0,
    )
    mensal["GIRO_MENSAL"] = np.where(
        mensal["ESTQ_MEDIO_VLR"] > 0,
        mensal["CMV_LIQUIDO"] / mensal["ESTQ_MEDIO_VLR"],
        0.0,
    )

    ult = mensal.iloc[-1]
    ult_comp = str(ult["COMPETENCIA"])
    ult_lbl = str(ult["COMPETENCIA_LBL"])
    pri_comp = str(mensal["COMPETENCIA"].iloc[0])

    estq_final_ult = float(ult["ESTQ_FINAL_VLR"])
    estq_final_pri = float(mensal["ESTQ_FINAL_VLR"].iloc[0])
    estq_sem_giro_ult = float(ult["ESTQ_SEM_GIRO_VLR"])
    pct_sem_giro = (estq_sem_giro_ult / estq_final_ult * 100.0) if estq_final_ult > 0 else 0.0
    var_estq_pct = ((estq_final_ult - estq_final_pri) / estq_final_pri * 100.0) if estq_final_pri > 0 else 0.0

    estq_medio_periodo = float(mensal["ESTQ_MEDIO_VLR"].mean())
    cmv_total = float(mensal["CMV_LIQUIDO"].sum())
    venda_total = float(mensal["VENDA_LIQUIDA"].sum())
    margem_total = float(mensal["MARGEM_BRUTA_VLR"].sum())
    margem_pct = (margem_total / venda_total * 100.0) if venda_total > 0 else 0.0
    dias_total = int(mensal["DIAS_MES"].sum())
    pmr_periodo = (estq_medio_periodo / cmv_total * dias_total) if cmv_total > 0 else 0.0
    giro_medio_mensal = (float(mensal["CMV_LIQUIDO"].mean()) / estq_medio_periodo) if estq_medio_periodo > 0 else 0.0

    # Grafico 1: Evolucao Mensal (Calculo oficial MRL_CUSTODIA)
    fig_evol = make_subplots(specs=[[{"secondary_y": True}]])
    fig_evol.add_trace(
        go.Bar(
            x=mensal["COMPETENCIA_LBL"],
            y=mensal["ESTQ_FINAL_VLR"],
            name="Estoque Final (R$)",
            marker_color="#2563eb",
            hovertemplate="Comp: %{x}<br>Estoque Final: R$ %{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig_evol.add_trace(
        go.Bar(
            x=mensal["COMPETENCIA_LBL"],
            y=mensal["ESTQ_SEM_GIRO_VLR"],
            name="Sem Giro no Mês (R$)",
            marker_color="#f59e0b",
            hovertemplate="Comp: %{x}<br>Sem Giro: R$ %{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig_evol.add_trace(
        go.Bar(
            x=mensal["COMPETENCIA_LBL"],
            y=mensal["CMV_LIQUIDO"],
            name="CMV Líquido (R$)",
            marker_color="#10b981",
            hovertemplate="Comp: %{x}<br>CMV Líquido: R$ %{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig_evol.add_trace(
        go.Scatter(
            x=mensal["COMPETENCIA_LBL"],
            y=mensal["PERMANENCIA_DIAS"],
            name="Permanência (Dias)",
            mode="lines+markers+text",
            text=[fmt_num(v, 1) + "d" for v in mensal["PERMANENCIA_DIAS"]],
            textposition="top center",
            line=dict(color="#ef4444", width=3),
            marker=dict(size=8),
            hovertemplate="Comp: %{x}<br>Permanência: %{y:.1f} dias<extra></extra>",
        ),
        secondary_y=True,
    )
    fig_evol.update_layout(
        title=f"Evolução Mensal: Estoque, CMV e Permanência — {nome_visao}",
        barmode="group",
        template="plotly_white",
        height=400,
        margin=dict(l=50, r=50, t=55, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig_evol.update_xaxes(type="category")
    fig_evol.update_yaxes(title_text="Valores (R$)", secondary_y=False)
    fig_evol.update_yaxes(title_text="Permanência (Dias)", secondary_y=True, showgrid=False)
    html_evol = fig_evol.to_html(full_html=False, include_plotlyjs=False)

    # Grafico 2: Mapa de Calor de Permanencia (Dias) por Departamento x Competencia
    dep_mensal = (
        curr_df.groupby(["DEPARTAMENTO", "COMPETENCIA", "COMPETENCIA_LBL", "DIAS_MES"], as_index=False)[
            ["ESTQ_INICIAL_VLR", "ESTQ_FINAL_VLR", "CMV_LIQUIDO"]
        ]
        .sum()
    )
    dep_mensal["ESTQ_MEDIO_DEP"] = (dep_mensal["ESTQ_INICIAL_VLR"] + dep_mensal["ESTQ_FINAL_VLR"]) / 2.0
    dep_mensal["PERM_HEAT"] = np.where(
        dep_mensal["CMV_LIQUIDO"] > 0,
        (dep_mensal["ESTQ_MEDIO_DEP"] / dep_mensal["CMV_LIQUIDO"]) * dep_mensal["DIAS_MES"],
        0.0,
    )
    ordem_comps = (
        dep_mensal[["COMPETENCIA", "COMPETENCIA_LBL"]]
        .drop_duplicates()
        .sort_values("COMPETENCIA")["COMPETENCIA_LBL"]
        .tolist()
    )
    ordem_deps = (
        dep_mensal[dep_mensal["COMPETENCIA"] == ult_comp]
        .groupby("DEPARTAMENTO")["ESTQ_FINAL_VLR"]
        .sum()
        .sort_values(ascending=False)
        .index.tolist()
    )
    piv_heat = (
        dep_mensal.pivot_table(
            index="DEPARTAMENTO",
            columns="COMPETENCIA_LBL",
            values="PERM_HEAT",
            aggfunc="sum",
            fill_value=0.0,
        )
        .reindex(index=ordem_deps, columns=ordem_comps, fill_value=0.0)
    )
    piv_heat = piv_heat[(piv_heat.sum(axis=1) > 0)]
    z_vals = piv_heat.values
    text_vals = [
        [f"{int(round(v)):,}d".replace(",", ".") if v > 0 else "-" for v in row]
        for row in z_vals
    ]
    fig_heat = go.Figure(
        data=go.Heatmap(
            z=z_vals,
            x=piv_heat.columns.tolist(),
            y=piv_heat.index.tolist(),
            text=text_vals,
            texttemplate="%{text}",
            colorscale="RdYlGn_r",
            zmin=0,
            zmax=150,
            colorbar=dict(title="Dias (teto 150d)"),
            hovertemplate="Dept: %{y}<br>Comp: %{x}<br>Permanência: %{z:.1f} dias<extra></extra>",
        )
    )
    fig_heat.update_layout(
        title=f"Mapa de Calor: Média de Permanência (Dias) por Departamento — {nome_visao}",
        template="plotly_white",
        height=max(320, len(piv_heat) * 34 + 100),
        margin=dict(l=170, r=50, t=55, b=40),
        yaxis=dict(autorange="reversed"),
        xaxis=dict(type="category"),
    )
    html_heat = fig_heat.to_html(full_html=False, include_plotlyjs=False)

    # Painel Informativo Separado: Estoque Hoje por Local (MRL_PRODUTOEMPRESA)
    df_ult_dep = (
        curr_df[curr_df["COMPETENCIA"] == ult_comp]
        .groupby("DEPARTAMENTO", as_index=False)[cols_soma]
        .sum()
    )
    tem_locais_hoje = float(df_ult_dep["ESTQ_TOTAL_VLR"].sum()) > 0
    bloco_locais_html = ""
    if tem_locais_hoje:
        df_loc_plot = df_ult_dep[df_ult_dep["ESTQ_TOTAL_VLR"] > 0].sort_values("ESTQ_TOTAL_VLR", ascending=False)
        fig_loc = go.Figure()
        locais_cfg = [
            ("ESTQ_LOJA_VLR", "Loja", "#2563eb"),
            ("ESTQ_DEPOSITO_VLR", "Depósito", "#0ea5e9"),
            ("ESTQ_TROCA_VLR", "Troca", "#a855f7"),
            ("ESTQ_OUTRO_VLR", "Outros", "#f59e0b"),
            ("ESTQ_ALMOXARIFADO_VLR", "Almoxarifado", "#64748b"),
        ]
        for col_loc, nome_loc, cor_loc in locais_cfg:
            fig_loc.add_trace(
                go.Bar(
                    x=df_loc_plot["DEPARTAMENTO"],
                    y=df_loc_plot[col_loc],
                    name=nome_loc,
                    marker_color=cor_loc,
                    hovertemplate=f"%{{x}} | {nome_loc}: R$ %{{y:,.2f}}<extra></extra>",
                )
            )
        estq_hoje_tot = float(df_ult_dep["ESTQ_TOTAL_VLR"].sum())
        estq_hoje_com = float(df_ult_dep["ESTQ_COMERCIAL_VLR"].sum())
        estq_hoje_troca = float(df_ult_dep["ESTQ_TROCA_VLR"].sum())
        pct_troca = (estq_hoje_troca / estq_hoje_tot * 100.0) if estq_hoje_tot > 0 else 0.0
        fig_loc.update_layout(
            title=(
                f"Posição Atual por Local (Informativo Hoje, sem interferir na série) — {nome_visao} "
                f"| Comercial: {fmt_brl(estq_hoje_com)} | Troca: {fmt_brl(estq_hoje_troca)} ({fmt_num(pct_troca, 2)}%)"
            ),
            barmode="stack",
            template="plotly_white",
            height=360,
            margin=dict(l=50, r=30, t=55, b=80),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        fig_loc.update_xaxes(type="category", tickangle=-25)
        bloco_locais_html = f'<div class="card">{fig_loc.to_html(full_html=False, include_plotlyjs=False)}</div>'

    # Tabela detalhada do historico mensal (calculo oficial)
    df_tbl = (
        curr_df.groupby(["COMPETENCIA", "COMPETENCIA_LBL", "DIAS_MES", "DEPARTAMENTO"], as_index=False)[cols_soma]
        .sum()
        .sort_values(["COMPETENCIA", "ESTQ_FINAL_VLR"], ascending=[False, False])
    )
    df_tbl["ESTQ_MEDIO_VLR"] = (df_tbl["ESTQ_INICIAL_VLR"] + df_tbl["ESTQ_FINAL_VLR"]) / 2.0
    df_tbl["GIRO_ESTOQUE"] = np.where(
        df_tbl["ESTQ_MEDIO_VLR"] > 0,
        df_tbl["CMV_LIQUIDO"] / df_tbl["ESTQ_MEDIO_VLR"],
        0.0,
    )
    df_tbl["MEDIA_PERMANENCIA_DIAS"] = np.where(
        df_tbl["CMV_LIQUIDO"] > 0,
        (df_tbl["ESTQ_MEDIO_VLR"] / df_tbl["CMV_LIQUIDO"]) * df_tbl["DIAS_MES"],
        0.0,
    )

    linhas_tbl = []
    for _, r in df_tbl.iterrows():
        ei = float(r["ESTQ_INICIAL_VLR"])
        ef = float(r["ESTQ_FINAL_VLR"])
        em = float(r["ESTQ_MEDIO_VLR"])
        sg = float(r["ESTQ_SEM_GIRO_VLR"])
        co = float(r["VLR_COMPRA"])
        vd = float(r["VENDA_LIQUIDA"])
        cmv = float(r["CMV_LIQUIDO"])
        mg = float(r["MARGEM_BRUTA_VLR"])
        giro = float(r["GIRO_ESTOQUE"])
        pmr = float(r["MEDIA_PERMANENCIA_DIAS"])
        dias = int(r["DIAS_MES"])
        comp = str(r["COMPETENCIA"])

        linhas_tbl.append(
            f'<tr data-ei="{ei:.2f}" data-ef="{ef:.2f}" data-em="{em:.2f}" '
            f'data-sg="{sg:.2f}" data-co="{co:.2f}" data-vd="{vd:.2f}" '
            f'data-cmv="{cmv:.2f}" data-mg="{mg:.2f}" data-comp="{comp}" data-dias="{dias}">'
            f'<td>{r["COMPETENCIA_LBL"]}</td>'
            f'<td style="font-weight:600">{r["DEPARTAMENTO"]}</td>'
            f'<td class="num">{fmt_brl(ei)}</td>'
            f'<td class="num" style="font-weight:600">{fmt_brl(ef)}</td>'
            f'<td class="num">{fmt_brl(em)}</td>'
            f'<td class="num">{fmt_brl(sg)}</td>'
            f'<td class="num">{fmt_brl(co)}</td>'
            f'<td class="num">{fmt_brl(vd)}</td>'
            f'<td class="num">{fmt_brl(cmv)}</td>'
            f'<td class="num">{fmt_brl(mg)}</td>'
            f'<td class="num">{fmt_num(giro, 2)}x</td>'
            f'<td class="num">{badge_permanencia(pmr, cmv, ef)}</td>'
            f"</tr>"
        )

    display_inicial = "block" if view_id == "global_all" else "none"
    return f"""
    <div id="view_{view_id}" class="sub-view" style="display:{display_inicial};">
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Estoque Final ({ult_lbl})</div>
                <div class="kpi-value">{fmt_brl(estq_final_ult)}</div>
                <div class="kpi-sub">Var. vs {pri_comp}: {var_estq_pct:+.1f}%</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Sem Giro ({ult_lbl})</div>
                <div class="kpi-value" style="color:#d97706">{fmt_brl(estq_sem_giro_ult)}</div>
                <div class="kpi-sub">{fmt_num(pct_sem_giro, 1)}% do estoque final</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Estoque Médio ({pri_comp}..{ult_comp})</div>
                <div class="kpi-value">{fmt_brl(estq_medio_periodo)}</div>
                <div class="kpi-sub">Giro Médio Mensal: {fmt_num(giro_medio_mensal, 2)}x</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">CMV Líquido ({pri_comp}..{ult_comp})</div>
                <div class="kpi-value">{fmt_brl(cmv_total)}</div>
                <div class="kpi-sub">Margem Bruta: {fmt_num(margem_pct, 1)}%</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Permanência ({pri_comp}..{ult_comp})</div>
                <div class="kpi-value" style="color:#dc2626">{fmt_num(pmr_periodo, 1)} dias</div>
                <div class="kpi-sub">Base: Estoque Médio / CMV</div>
            </div>
        </div>

        <div class="card">{html_evol}</div>
        <div class="card">{html_heat}</div>
        {bloco_locais_html}

        <div class="card">
            <div class="table-header">
                <h3>Histórico por Competência e Departamento — {nome_visao}</h3>
                <input type="text" class="search-box" placeholder="Filtrar mês ou departamento..." oninput="filtrarTabela('{view_id}', this.value)">
            </div>
            <div class="table-wrap">
                <table id="tbl_{view_id}">
                    <thead>
                        <tr>
                            <th>Competência</th>
                            <th>Departamento</th>
                            <th class="num">Estq. Inicial</th>
                            <th class="num">Estq. Final</th>
                            <th class="num">Estq. Médio</th>
                            <th class="num">Sem Giro</th>
                            <th class="num">Compra</th>
                            <th class="num">Venda Líquida</th>
                            <th class="num">CMV Líquido</th>
                            <th class="num">Margem Bruta</th>
                            <th class="num">Giro</th>
                            <th class="num">Permanência</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(linhas_tbl)}
                    </tbody>
                    <tfoot id="tfoot_{view_id}">
                        <tr class="tfoot-row">
                            <td colspan="2">TOTAL</td>
                            <td class="num"></td>
                            <td class="num"></td>
                            <td class="num"></td>
                            <td class="num"></td>
                            <td class="num"></td>
                            <td class="num"></td>
                            <td class="num"></td>
                            <td class="num"></td>
                            <td class="num"></td>
                            <td class="num"></td>
                        </tr>
                    </tfoot>
                </table>
            </div>
        </div>
    </div>
    """


def gerar_dashboard(df: pd.DataFrame) -> None:
    opcoes_select = ['<option value="global">Todas as Lojas (Rede)</option>']
    depts_ocultos = {"INATIVAR"}
    df_clean = df[~df["DEPARTAMENTO"].str.strip().str.upper().isin(depts_ocultos)].copy()

    visoes_html = [
        compilar_visao("global_all", "Todas as Lojas (Rede)", df),
        compilar_visao("global_clean", "Todas as Lojas (Rede) — Sem Inativar", df_clean),
    ]

    for emp in sorted(df["NROEMPRESA"].unique()):
        df_emp = df[df["NROEMPRESA"] == emp]
        df_emp_clean = df_clean[df_clean["NROEMPRESA"] == emp]
        vid = f"loja_{emp}"
        nome = f"Loja {emp}"
        opcoes_select.append(f'<option value="{vid}">{nome}</option>')
        visoes_html.append(compilar_visao(f"{vid}_all", nome, df_emp))
        visoes_html.append(compilar_visao(f"{vid}_clean", f"{nome} — Sem Inativar", df_emp_clean))

    html_final = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Estoque Financeiro, CMV & Permanência por Departamento</title>
    <script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
    <style>
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #f1f5f9;
            color: #0f172a;
        }}
        .topbar {{
            position: sticky;
            top: 0;
            z-index: 50;
            background: #0f172a;
            color: #f8fafc;
            padding: 14px 24px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            box-shadow: 0 2px 8px rgba(0,0,0,0.18);
        }}
        .topbar h1 {{
            margin: 0;
            font-size: 18px;
            font-weight: 600;
        }}
        .topbar-controls {{
            display: flex;
            align-items: center;
            gap: 12px;
            flex-wrap: wrap;
        }}
        .toggle-btn {{
            padding: 8px 14px;
            border-radius: 8px;
            border: 1px solid #475569;
            background: #1e293b;
            color: #e2e8f0;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.15s ease;
        }}
        .toggle-btn:hover {{
            background: #334155;
        }}
        .toggle-btn.active {{
            background: #2563eb;
            border-color: #3b82f6;
            color: #ffffff;
        }}
        #FiltroMestre {{
            padding: 8px 12px;
            border-radius: 8px;
            border: 1px solid #334155;
            background: #1e293b;
            color: #f8fafc;
            font-size: 14px;
            font-weight: 500;
            cursor: pointer;
        }}
        .container {{
            max-width: 1480px;
            margin: 20px auto;
            padding: 0 18px 40px;
        }}
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
            gap: 14px;
            margin-bottom: 18px;
        }}
        .kpi-card {{
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 14px 16px;
            box-shadow: 0 1px 3px rgba(15,23,42,0.04);
        }}
        .kpi-label {{
            font-size: 12px;
            color: #64748b;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.3px;
        }}
        .kpi-value {{
            font-size: 20px;
            font-weight: 700;
            margin: 6px 0 4px;
            color: #0f172a;
        }}
        .kpi-sub {{
            font-size: 12px;
            color: #64748b;
        }}
        .card {{
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 18px;
            box-shadow: 0 1px 3px rgba(15,23,42,0.04);
        }}
        .table-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
            gap: 12px;
            flex-wrap: wrap;
        }}
        .table-header h3 {{
            margin: 0;
            font-size: 16px;
        }}
        .search-box {{
            padding: 7px 12px;
            border: 1px solid #cbd5e1;
            border-radius: 8px;
            font-size: 13px;
            width: 240px;
        }}
        .table-wrap {{
            overflow-x: auto;
            max-height: 540px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 12.5px;
        }}
        th, td {{
            padding: 9px 10px;
            border-bottom: 1px solid #e2e8f0;
            white-space: nowrap;
        }}
        th {{
            background: #f8fafc;
            color: #334155;
            font-weight: 600;
            text-align: left;
            position: sticky;
            top: 0;
            z-index: 2;
        }}
        th.num, td.num {{ text-align: right; }}
        tbody tr:hover {{ background: #f8fafc; }}
        .tfoot-row td {{
            background: #f1f5f9;
            font-weight: 700;
            border-top: 2px solid #cbd5e1;
            position: sticky;
            bottom: 0;
            z-index: 2;
        }}
        .badge {{
            display: inline-block;
            padding: 3px 8px;
            border-radius: 999px;
            font-size: 11.5px;
            font-weight: 600;
        }}
        .badge-ok {{ background: #dcfce7; color: #166534; }}
        .badge-warn {{ background: #fef9c3; color: #854d0e; }}
        .badge-danger {{ background: #fee2e2; color: #991b1b; }}
        .badge-neutral {{ background: #f1f5f9; color: #475569; }}
    </style>
</head>
<body>
    <div class="topbar">
        <h1>Estoque Financeiro, CMV & Permanência por Departamento</h1>
        <div class="topbar-controls">
            <button id="BtnFiltroDepts" type="button" class="toggle-btn" onclick="alternarFiltroDepts()">
                Ocultar Inativar
            </button>
            <div>
                <label for="FiltroMestre" style="font-size:13px;color:#cbd5e1;margin-right:8px;">Visão:</label>
                <select id="FiltroMestre" onchange="trocarVisao()">
                    {''.join(opcoes_select)}
                </select>
            </div>
        </div>
    </div>

    <div class="container">
        {''.join(visoes_html)}
    </div>

    <script>
        var ocultarInativos = false;

        function alternarFiltroDepts() {{
            ocultarInativos = !ocultarInativos;
            var btn = document.getElementById("BtnFiltroDepts");
            if (ocultarInativos) {{
                btn.classList.add("active");
                btn.textContent = "Sem Inativar (Ativo)";
            }} else {{
                btn.classList.remove("active");
                btn.textContent = "Ocultar Inativar";
            }}
            trocarVisao();
        }}

        function trocarVisao() {{
            var selecionado = document.getElementById("FiltroMestre").value;
            var sufixo = ocultarInativos ? "_clean" : "_all";
            var alvo = "view_" + selecionado + sufixo;
            var abas = document.getElementsByClassName("sub-view");
            for (var i = 0; i < abas.length; i++) {{
                abas[i].style.display = (abas[i].id === alvo) ? "block" : "none";
            }}
            window.dispatchEvent(new Event('resize'));
        }}

        function fmtBRL(v) {{
            return v.toLocaleString('pt-BR', {{ style: 'currency', currency: 'BRL' }});
        }}

        function fmtNum(v, casas) {{
            return v.toLocaleString('pt-BR', {{ minimumFractionDigits: casas, maximumFractionDigits: casas }});
        }}

        function atualizarTotalizador(viewId) {{
            var tabela = document.getElementById("tbl_" + viewId);
            var tfoot = document.getElementById("tfoot_" + viewId);
            if (!tabela || !tfoot) return;

            var linhas = tabela.getElementsByTagName("tbody")[0].getElementsByTagName("tr");
            var visiveis = 0;
            var ei = 0, ef = 0, em = 0, sg = 0, co = 0, vd = 0, cmv = 0, mg = 0;
            var compsDias = new Map();

            for (var i = 0; i < linhas.length; i++) {{
                if (linhas[i].style.display === "none") continue;
                visiveis++;
                var ds = linhas[i].dataset;
                ei += parseFloat(ds.ei || 0);
                ef += parseFloat(ds.ef || 0);
                em += parseFloat(ds.em || 0);
                sg += parseFloat(ds.sg || 0);
                co += parseFloat(ds.co || 0);
                vd += parseFloat(ds.vd || 0);
                cmv += parseFloat(ds.cmv || 0);
                mg += parseFloat(ds.mg || 0);
                if (ds.comp && !compsDias.has(ds.comp)) {{
                    compsDias.set(ds.comp, parseInt(ds.dias || 30, 10));
                }}
            }}

            var nComps = compsDias.size || 1;
            var somaDias = 0;
            compsDias.forEach(function(d) {{ somaDias += d; }});
            var estqMedioPeriodo = em / nComps;
            var giro = estqMedioPeriodo > 0 ? (cmv / estqMedioPeriodo) : 0;
            var pmr = (cmv > 0 && estqMedioPeriodo > 0) ? ((estqMedioPeriodo / cmv) * somaDias) : 0;

            var badgeCls = pmr <= 0 ? "badge-neutral" : (pmr <= 30 ? "badge-ok" : (pmr <= 60 ? "badge-warn" : "badge-danger"));
            var pmrTxt = (cmv <= 0 && ef > 0) ? "Sem venda" : (fmtNum(pmr, 1) + " d");

            var cells = tfoot.getElementsByTagName("tr")[0].getElementsByTagName("td");
            cells[0].textContent = "TOTAL (" + visiveis + (visiveis === 1 ? " linha)" : " linhas)");
            cells[1].textContent = fmtBRL(ei);
            cells[2].textContent = fmtBRL(ef);
            cells[3].textContent = fmtBRL(em);
            cells[4].textContent = fmtBRL(sg);
            cells[5].textContent = fmtBRL(co);
            cells[6].textContent = fmtBRL(vd);
            cells[7].textContent = fmtBRL(cmv);
            cells[8].textContent = fmtBRL(mg);
            cells[9].textContent = fmtNum(giro, 2) + "x";
            cells[10].innerHTML = '<span class="badge ' + badgeCls + '">' + pmrTxt + '</span>';
        }}

        function filtrarTabela(viewId, termo) {{
            var filtro = termo.toUpperCase().trim();
            var tabela = document.getElementById("tbl_" + viewId);
            if (!tabela) return;
            var linhas = tabela.getElementsByTagName("tbody")[0].getElementsByTagName("tr");
            for (var i = 0; i < linhas.length; i++) {{
                var texto = linhas[i].textContent || linhas[i].innerText;
                linhas[i].style.display = texto.toUpperCase().indexOf(filtro) > -1 ? "" : "none";
            }}
            atualizarTotalizador(viewId);
        }}

        document.addEventListener("DOMContentLoaded", function() {{
            var tabelas = document.querySelectorAll("table[id^='tbl_']");
            for (var i = 0; i < tabelas.length; i++) {{
                atualizarTotalizador(tabelas[i].id.replace("tbl_", ""));
            }}
        }});
    </script>
</body>
</html>
"""
    HTML_SAIDA.write_text(html_final, encoding="utf-8")


def main() -> None:
    df = carregar_dados()
    gerar_dashboard(df)
    print(f"Consolidado CSV salvo em: {CSV_SAIDA}")
    print(f"Dashboard HTML salvo em: {HTML_SAIDA}")
    print(
        f"Linhas processadas: {len(df)} | Lojas: {sorted(df['NROEMPRESA'].unique().tolist())} | "
        f"Meses: {sorted(df['COMPETENCIA'].unique().tolist())}"
    )


if __name__ == "__main__":
    main()
