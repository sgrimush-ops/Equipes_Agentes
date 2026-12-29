import json
import os
import pandas as pd


BASE_DIR = os.path.join("Aplicativos", ".tratamento_dados")
ARQUIVO_ENTRADA = os.path.join(BASE_DIR, "a_cadastro.txt")
SAIDA_HTML = os.path.join(BASE_DIR, "dashboard_cadastro_evolucao.html")

PALETA = [
    "#1f4e78", "#e11d48", "#059669", "#d97706", "#7c3aed",
    "#0284c7", "#db2777", "#16a34a", "#ea580c", "#9333ea",
    "#0d9488", "#dc2626", "#2563eb", "#ca8a04", "#4f46e5",
    "#0891b2", "#be123c", "#15803d", "#c2410c", "#6d28d9",
    "#0f766e", "#b91c1c", "#1d4ed8", "#a16207", "#4338ca",
]

SIMBOLOS_PLOTLY = [
    "circle", "square", "diamond", "triangle-up", "triangle-down",
    "cross", "x", "star", "pentagon", "hexagon",
]
SIMBOLOS_HTML = ["●", "■", "◆", "▲", "▼", "✚", "✖", "★", "⬟", "⬢"]

ATIVIDADES_MAP = [
    ("QTD_PROD_CADASTRADOS", "Produtos Cadastrados", True),
    ("QTD_PROD_ALTERADOS", "Produtos Alterados", True),
    ("QTD_PROD_DISTINTOS_EMP", "Manutenção Prod/Empresa", True),
    ("QTD_FAM_CADASTRADAS", "Famílias Cadastradas", True),
    ("QTD_PESSOAS_CADASTRADAS", "Pessoas Cadastradas", True),
    ("QTD_PESSOAS_ALTERADAS", "Pessoas Alteradas", True),
    ("DIAS_ATIVOS_PROD_EMP", "Dias Ativos Prod/Empresa", False),
]


def carregar_dados(arquivo_entrada: str = ARQUIVO_ENTRADA, atividades_map: list = ATIVIDADES_MAP) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Lê o arquivo CSV e retorna DataFrame normalizado, competências ordenadas e usuários."""
    for enc in ("utf-8-sig", "latin1"):
        try:
            df = pd.read_csv(arquivo_entrada, sep=";", encoding=enc, dtype={"CODUSUARIO": str, "COMPETENCIA": str})
            break
        except UnicodeDecodeError:
            continue

    df["COMPETENCIA"] = df["COMPETENCIA"].astype(str).str.strip()
    df["CODUSUARIO"] = df["CODUSUARIO"].astype(str).str.strip().str.upper()
    df["NOME"] = df["NOME"].fillna("").astype(str).str.strip()
    df["GRUPO_SETOR"] = df["GRUPO_SETOR"].fillna("SEM GRUPO").astype(str).str.strip()

    for col, _, _ in atividades_map:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
        else:
            df[col] = 0

    competencias = sorted(df["COMPETENCIA"].unique().tolist())
    totais_usu = df.groupby("CODUSUARIO")["TOTAL_ATIVIDADES_SOMADAS"].sum()
    usuarios = (
        totais_usu[totais_usu >= 200]
        .sort_values(ascending=False)
        .index.tolist()
    )
    df = df[df["CODUSUARIO"].isin(usuarios)].copy()
    return df, competencias, usuarios


def gerar_html(
    df: pd.DataFrame,
    competencias: list[str],
    usuarios: list[str],
    atividades_map: list = ATIVIDADES_MAP,
    saida_html: str = SAIDA_HTML,
    titulo: str = "Evolução Mensal de Atividades — Equipe de Cadastro",
) -> None:
    """Gera dashboard HTML com gráfico de linha e botões seletivos de atividades."""
    meta = (
        df.sort_values("COMPETENCIA")
        .groupby("CODUSUARIO", as_index=False)
        .agg({"NOME": "last", "GRUPO_SETOR": "last"})
    )

    registros = []
    for col_orig, nome_ativ, _ in atividades_map:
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

    df_long = pd.concat(registros, ignore_index=True)
    dados_json = df_long.to_dict(orient="records")

    botoes_usu = "\n".join(
        f'<button type="button" class="btn-usu ativo" data-usu="{u}" onclick="toggleUsu(this)">'
        f'<span class="simb" style="color:{PALETA[i % len(PALETA)]};">{SIMBOLOS_HTML[i % len(SIMBOLOS_HTML)]}</span>{u}</button>'
        for i, u in enumerate(usuarios)
    )
    botoes_ativ = "\n".join(
        f'<button type="button" class="btn-ativ {"ativo" if padrao else ""}" data-ativ="{nome}" onclick="toggleAtiv(this)">{nome}</button>'
        for _, nome, padrao in atividades_map
    )
    ths_comp = "".join(f'<th class="num">{c}</th>' for c in competencias)

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>{titulo} ({competencias[0]} a {competencias[-1]})</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 0; background: #f4f6f9; color: #1e293b; }}
  header {{ background: #1f4e78; color: #fff; padding: 18px 28px; }}
  header h1 {{ margin: 0; font-size: 20px; }}
  header p {{ margin: 4px 0 0; font-size: 13px; opacity: 0.85; }}
  .container {{ max-width: 1320px; margin: 20px auto; padding: 0 20px; }}
  .filtros {{ display: flex; flex-direction: column; gap: 14px; background: #fff; padding: 16px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); margin-bottom: 18px; }}
  .filtro-topo {{ display: flex; gap: 16px; align-items: flex-end; flex-wrap: wrap; }}
  .filtro-item {{ display: flex; flex-direction: column; min-width: 280px; }}
  .filtro-item label {{ font-size: 12px; font-weight: 600; color: #475569; margin-bottom: 6px; text-transform: uppercase; }}
  .filtro-item select {{ padding: 9px 12px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 14px; background: #fff; }}
  .ativ-header {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 8px; }}
  .ativ-header span {{ font-size: 12px; font-weight: 600; color: #475569; text-transform: uppercase; }}
  .btn-acao {{ padding: 4px 10px; font-size: 12px; font-weight: 600; border-radius: 5px; border: 1px solid #cbd5e1; background: #f8fafc; color: #1f4e78; cursor: pointer; }}
  .btn-acao:hover {{ background: #e2e8f0; }}
  .ativ-botoes {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  .btn-ativ {{ padding: 7px 14px; font-size: 13px; font-weight: 600; border-radius: 20px; border: 1px solid #cbd5e1; background: #f1f5f9; color: #475569; cursor: pointer; transition: all 0.15s; }}
  .btn-ativ:hover {{ border-color: #1f4e78; }}
  .btn-ativ.ativo {{ background: #1f4e78; color: #fff; border-color: #1f4e78; }}
  .btn-usu {{ display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; font-size: 12px; font-weight: 600; border-radius: 20px; border: 1px solid #cbd5e1; background: #f1f5f9; color: #475569; cursor: pointer; transition: all 0.15s; }}
  .btn-usu:hover {{ border-color: #1f4e78; }}
  .btn-usu.ativo {{ background: #0f172a; color: #fff; border-color: #0f172a; }}
  .btn-usu .simb {{ font-size: 13px; line-height: 1; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 14px; margin-bottom: 18px; }}
  .kpi {{ background: #fff; padding: 16px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); border-left: 4px solid #1f4e78; }}
  .kpi .lbl {{ font-size: 12px; color: #64748b; text-transform: uppercase; }}
  .kpi .val {{ font-size: 24px; font-weight: 700; margin-top: 6px; color: #0f172a; }}
  .card {{ background: #fff; padding: 18px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); margin-bottom: 18px; overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ background: #1f4e78; color: #fff; text-align: left; padding: 10px; white-space: nowrap; }}
  td {{ padding: 8px 10px; border-bottom: 1px solid #e2e8f0; }}
  tr:nth-child(even) {{ background: #f8fafc; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
</style>
</head>
<body>
<header>
  <h1>{titulo} ({competencias[0]} a {competencias[-1]})</h1>
  <p>Comparativo mês a mês em gráfico de linha com seleção múltipla de atividades</p>
</header>
<div class="container">
  <div class="filtros">
    <div>
      <div class="ativ-header">
        <span>Usuários</span>
        <button type="button" class="btn-acao" onclick="selecionarTodosUsuarios(true)">Marcar Todos</button>
        <button type="button" class="btn-acao" onclick="selecionarTodosUsuarios(false)">Desmarcar Todos</button>
      </div>
      <div class="ativ-botoes" id="usuBotoes">
        {botoes_usu}
      </div>
    </div>
    <div>
      <div class="ativ-header">
        <span>Atividades</span>
        <button type="button" class="btn-acao" onclick="selecionarTodas(true)">Marcar Todos</button>
        <button type="button" class="btn-acao" onclick="selecionarTodas(false)">Desmarcar Todos</button>
      </div>
      <div class="ativ-botoes" id="ativBotoes">
        {botoes_ativ}
      </div>
    </div>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Total do Período</div><div class="val" id="kpiTotal">0</div></div>
    <div class="kpi"><div class="lbl">Média por Mês</div><div class="val" id="kpiMedia">0</div></div>
    <div class="kpi"><div class="lbl">Mês de Pico</div><div class="val" id="kpiPico">-</div></div>
    <div class="kpi"><div class="lbl">Média Mensal / Pessoa</div><div class="val" id="kpiMediaPessoa">0</div></div>
  </div>
  <div class="card"><div id="grafico" style="height:480px;"></div></div>
  <div class="card">
    <table>
      <thead>
        <tr>
          <th>Usuário</th><th>Nome</th><th>Grupo</th>{ths_comp}<th class="num">Total</th>
        </tr>
      </thead>
      <tbody id="tbody"></tbody>
    </table>
  </div>
</div>
<script>
const COMPETENCIAS = {json.dumps(competencias)};
const USUARIOS_ORDEM = {json.dumps(usuarios)};
const DADOS = {json.dumps(dados_json, ensure_ascii=False)};
const PALETA = {json.dumps(PALETA)};
const SIMBOLOS = {json.dumps(SIMBOLOS_PLOTLY)};
const CORES_USUARIOS = {{}};
const SIMBOLOS_USUARIOS = {{}};
USUARIOS_ORDEM.forEach((u, i) => {{
  CORES_USUARIOS[u] = PALETA[i % PALETA.length];
  SIMBOLOS_USUARIOS[u] = SIMBOLOS[i % SIMBOLOS.length];
}});

function fmt(n) {{ return Number(n).toLocaleString('pt-BR'); }}

function toggleUsu(btn) {{
  btn.classList.toggle('ativo');
  atualizar();
}}

function selecionarTodosUsuarios(estado) {{
  document.querySelectorAll('.btn-usu').forEach(btn => {{
    if (estado) btn.classList.add('ativo');
    else btn.classList.remove('ativo');
  }});
  atualizar();
}}

function toggleAtiv(btn) {{
  btn.classList.toggle('ativo');
  atualizar();
}}

function selecionarTodas(estado) {{
  document.querySelectorAll('.btn-ativ').forEach(btn => {{
    if (estado) btn.classList.add('ativo');
    else btn.classList.remove('ativo');
  }});
  atualizar();
}}

function atualizar() {{
  const usus = Array.from(document.querySelectorAll('.btn-usu.ativo')).map(b => b.dataset.usu);
  const ativs = Array.from(document.querySelectorAll('.btn-ativ.ativo')).map(b => b.dataset.ativ);

  const porUsuario = {{}};
  DADOS.forEach(d => {{
    if (!usus.includes(d.CODUSUARIO)) return;
    if (!porUsuario[d.CODUSUARIO]) {{
      porUsuario[d.CODUSUARIO] = {{ CODUSUARIO: d.CODUSUARIO, NOME: d.NOME, GRUPO_SETOR: d.GRUPO_SETOR, Total_Periodo: 0 }};
      COMPETENCIAS.forEach(c => porUsuario[d.CODUSUARIO][c] = 0);
    }}
    if (ativs.includes(d.ATIVIDADE)) {{
      COMPETENCIAS.forEach(c => {{
        const v = d[c] || 0;
        porUsuario[d.CODUSUARIO][c] += v;
        porUsuario[d.CODUSUARIO].Total_Periodo += v;
      }});
    }}
  }});

  const filtrados = Object.values(porUsuario).sort((a, b) => b.Total_Periodo - a.Total_Periodo);

  const somaMensal = COMPETENCIAS.map(c =>
    filtrados.reduce((acc, d) => acc + (d[c] || 0), 0)
  );
  const totalPeriodo = somaMensal.reduce((a, b) => a + b, 0);
  const mediaMes = Math.round(totalPeriodo / COMPETENCIAS.length);
  let maxVal = -1, maxMes = '-';
  somaMensal.forEach((v, i) => {{
    if (v > maxVal) {{ maxVal = v; maxMes = `${{COMPETENCIAS[i]}} (${{fmt(v)}})`; }}
  }});

  const mediaEquipeMes = COMPETENCIAS.map(c => {{
    let somaSel = 0;
    let ativosMes = 0;
    filtrados.forEach(d => {{
      const valUsu = d[c] || 0;
      if (valUsu > 0) {{
        somaSel += valUsu;
        ativosMes += 1;
      }}
    }});
    return ativosMes > 0 ? Math.round(somaSel / ativosMes) : 0;
  }});
  const mesesComDados = mediaEquipeMes.filter(v => v > 0);
  const mediaGeralPessoa = mesesComDados.length > 0
    ? Math.round(mesesComDados.reduce((a, b) => a + b, 0) / mesesComDados.length)
    : 0;

  document.getElementById('kpiTotal').textContent = fmt(totalPeriodo);
  document.getElementById('kpiMedia').textContent = fmt(mediaMes);
  document.getElementById('kpiPico').textContent = maxMes;
  document.getElementById('kpiMediaPessoa').textContent = fmt(mediaGeralPessoa);

  const subtitulo = ativs.length === 0
    ? 'Nenhuma atividade selecionada'
    : (ativs.length === document.querySelectorAll('.btn-ativ').length ? 'Todas as Atividades' : ativs.join(' + '));

  const umSoUsuario = usus.length === 1;
  const tituloUsu = usus.length === 0
    ? 'Nenhum Usuário Selecionado'
    : (usus.length === USUARIOS_ORDEM.length ? 'Comparativo por Usuário' : usus.join(', '));

  const traces = filtrados.map((d) => {{
    const y = COMPETENCIAS.map(c => d[c] || 0);
    return {{
      name: d.CODUSUARIO,
      x: COMPETENCIAS,
      y,
      type: 'scatter',
      mode: umSoUsuario ? 'lines+markers+text' : 'lines+markers',
      text: umSoUsuario ? y.map(v => fmt(v)) : undefined,
      textposition: 'top center',
      line: {{ width: 3, color: CORES_USUARIOS[d.CODUSUARIO] || '#1f4e78' }},
      marker: {{ size: 9, symbol: SIMBOLOS_USUARIOS[d.CODUSUARIO] || 'circle', color: CORES_USUARIOS[d.CODUSUARIO] || '#1f4e78' }}
    }};
  }});

  traces.push({{
    name: 'MÉDIA EQUIPE',
    x: COMPETENCIAS,
    y: mediaEquipeMes,
    type: 'scatter',
    mode: 'lines+markers',
    line: {{ width: 3, color: '#334155', dash: 'dash' }},
    marker: {{ size: 7, symbol: 'diamond', color: '#334155' }}
  }});

  Plotly.newPlot('grafico', traces, {{
    title: `${{subtitulo}} — ${{tituloUsu}}`,
    xaxis: {{
      title: 'Competência (Mês)',
      type: 'category',
      categoryorder: 'array',
      categoryarray: COMPETENCIAS
    }},
    yaxis: {{ title: 'Quantidade', rangemode: 'tozero' }},
    hovermode: 'x unified',
    legend: {{ orientation: 'h', y: -0.2 }},
    margin: {{ t: 50, l: 60, r: 30, b: 90 }}
  }}, {{ responsive: true }});

  document.getElementById('tbody').innerHTML = filtrados.map(d => `
    <tr>
      <td><b>${{d.CODUSUARIO}}</b></td>
      <td>${{d.NOME}}</td>
      <td>${{d.GRUPO_SETOR}}</td>
      ${{COMPETENCIAS.map(c => `<td class="num">${{fmt(d[c] || 0)}}</td>`).join('')}}
      <td class="num"><b>${{fmt(d.Total_Periodo)}}</b></td>
    </tr>
  `).join('');
}}

atualizar();
</script>
</body>
</html>"""

    with open(saida_html, "w", encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    df, competencias, usuarios = carregar_dados()
    gerar_html(df, competencias, usuarios)
    print(f"OK_HTML: {SAIDA_HTML}")


if __name__ == "__main__":
    main()
