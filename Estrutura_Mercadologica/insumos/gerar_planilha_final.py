import re
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

SCRATCH = Path(r"C:\Users\usr\.gemini\antigravity\brain\a4842be6-1955-4d93-b452-3631b4692265\scratch")
ORIG_XLSX = Path(r"c:\Users\usr\Downloads\Equipes_Agentes\Aplicativos\.tratamento_dados\Estrutura Mercadológica.2.0.xlsx")
DEST_XLSX = Path(r"c:\Users\usr\Downloads\Equipes_Agentes\Aplicativos\.tratamento_dados\Estrutura Mercadológica.3.0.xlsx")

ORDEM_DEPTOS = {
    "ALMOXARIFADO": 0,
    "1 - BEBIDAS": 1,
    "2 - MERCEARIA COMMODITIES": 2,
    "3 - MERCEARIA COMPLEMENTAR": 3,
    "4 - LIMPEZA": 4,
    "5 - PERFUMARIA": 5,
    "6 - PET CARE": 6,
    "7 - ATACADO": 7,
    "8 - PERECÍVEIS": 8,
    "9 - NÃO ALIMENTOS": 9,
}

DESCRICAO_DEPTOS = {
    "ALMOXARIFADO": "Itens sem revenda: consumo interno, embalagens de operação, EPIs, uniformes, manutenção, reformas, TI e retornáveis.",
    "1 - BEBIDAS": "Bebidas Não Alcoólicas e Alcoólicas calibradas pelas embalagens reais de 90 dias (Lata 269ml/350ml, Latão 473ml, Long Neck 330/355ml, Garrafa 600ml, Litrão 1L, PET 200ml/600ml/1,5L/2L/3L, Galão 5L/20L).",
    "2 - MERCEARIA COMMODITIES": "Alimentos básicos de alto giro e cesta básica: arroz, feijão, açúcares, farinhas, óleos, azeites, cafés, erva-mate e sal.",
    "3 - MERCEARIA COMPLEMENTAR": "Massas (por composição -> corte -> gramagem), molhos, conservas, temperos, matinais (incluindo achocolatados/bebidas lácteas UHT), biscoitos, salgadinhos, bomboniere, sobremesas e sazonal alimentar.",
    "4 - LIMPEZA": "Produtos químicos de limpeza doméstica, lavanderia, cozinha, pesada, controle de pragas, celulose de mesa e utensílios de limpeza calibrados por volume/embalagem.",
    "5 - PERFUMARIA": "Higiene pessoal, banho, cabelos, bucal, higiene feminina, bebê/fraldas, barba, beleza/maquiagem, proteção solar e primeiros socorros calibrados por embalagem/rolos.",
    "6 - PET CARE": "Alimentação seca/úmida, petiscos, higiene e acessórios para cães, gatos e outros animais calibrados por faixa de peso.",
    "7 - ATACADO": "Operação Cash & Carry / Atacarejo: fardos, caixas fechadas, sacarias e embalagens institucionais.",
    "8 - PERECÍVEIS": "Açougue, aves, peixaria, fiambreria, laticínios/OPLS, congelados/sorvetes, padaria própria/industrial, hortifrúti (FLV) e ovos.",
    "9 - NÃO ALIMENTOS": "Produtos de revenda com código de barras: bazar, casa, cama/mesa/banho, descartáveis, churrasco, ferragens, automotivo, papelaria, jardim, lazer, sazonal e serviços/vales.",
}


def extrair_de_arquivo(arq: Path, filtro_deptos=None):
    rows = []
    txt = arq.read_text(encoding="utf-8").replace("\\n", "\n")
    for raw_line in txt.splitlines():
        line = raw_line.strip()
        if line.startswith('"text": "'):
            line = line[len('"text": "'):]
        line = line.strip('"').strip(",").strip()
        sep = ";" if line.count(";") == 4 else ("|" if line.count("|") == 4 else ";")
        parts = [re.sub(r"\s+", " ", c.strip().strip('"').upper()) for c in line.split(sep)]
        if len(parts) == 5 and all(parts):
            if any(x in parts[0] for x in ["{", "}", "TITLE", "SUMMARY", "HEADING", "DEPARTAMENTO"]):
                continue
            if parts[0] == "8 - PERECIVEIS":
                parts[0] = "8 - PERECÍVEIS"
            elif parts[0] == "9 - NAO ALIMENTOS":
                parts[0] = "9 - NÃO ALIMENTOS"
            if filtro_deptos and parts[0] not in filtro_deptos:
                continue
            rows.append(parts)
    return rows


def copiar_aba(wb_orig, nome_orig, wb_dest, nome_dest):
    ws_src = wb_orig[nome_orig]
    ws_dst = wb_dest.create_sheet(title=nome_dest)
    for r in range(1, ws_src.max_row + 1):
        for c in range(1, ws_src.max_column + 1):
            ws_dst.cell(r, c, ws_src.cell(r, c).value)


def main():
    coletadas = []
    coletadas.extend(extrair_de_arquivo(SCRATCH / "rev_bebidas.csv"))
    # Chopes reais do query.parquet dentro de CERVEJAS
    coletadas.extend([
        ["1 - BEBIDAS", "BEBIDAS ALCOÓLICAS", "CERVEJAS", "CHOPE CLARO E ESCURO", "LATA 473 ML"],
        ["1 - BEBIDAS", "BEBIDAS ALCOÓLICAS", "CERVEJAS", "CHOPE CLARO E ESCURO", "PET 1 L / 1,5 L"],
        ["1 - BEBIDAS", "BEBIDAS ALCOÓLICAS", "CERVEJAS", "CHOPE CLARO E ESCURO", "BARRIL 5 L"],
    ])
    coletadas.extend(extrair_de_arquivo(SCRATCH / "v2_bloco_a.csv", filtro_deptos={"2 - MERCEARIA COMMODITIES"}))
    coletadas.extend(extrair_de_arquivo(SCRATCH / "rev_mercearia_complementar.csv"))
    coletadas.extend(extrair_de_arquivo(SCRATCH / "rev_limpeza_perfumaria.csv"))
    coletadas.extend(extrair_de_arquivo(SCRATCH / "rev_pet_pereciveis.csv"))
    coletadas.extend(extrair_de_arquivo(SCRATCH / "v2_bloco_c.csv", filtro_deptos={"ALMOXARIFADO", "7 - ATACADO", "9 - NÃO ALIMENTOS"}))
    coletadas.extend(extrair_de_arquivo(SCRATCH / "v2_comp_nao_alimentos.csv"))

    vistos = set()
    rows = []
    for r in coletadas:
        k = tuple(r)
        if k not in vistos:
            vistos.add(k)
            rows.append(r)

    rows.sort(key=lambda r: (ORDEM_DEPTOS.get(r[0], 99), r[1], r[2], r[3], r[4]))
    print(f"Total de linhas consolidadas e unicas: {len(rows)}")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Árvore Mercadológica"

    headers = ["DEPARTAMENTO", "GRUPO", "SUBGRUPO", "CATEGORIA", "SUBCATEGORIA"]
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    body_font = Font(name="Calibri", size=10)
    thin_border = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )

    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(1, col_idx, h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="left", vertical="center")
        cell.border = thin_border
    ws.row_dimensions[1].height = 24

    zebra_fill = PatternFill(start_color="F7F9FC", end_color="F7F9FC", fill_type="solid")
    for r_idx, row_vals in enumerate(rows, 2):
        for c_idx, val in enumerate(row_vals, 1):
            cell = ws.cell(r_idx, c_idx, val)
            cell.font = body_font
            cell.border = thin_border
            if r_idx % 2 == 0:
                cell.fill = zebra_fill

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:E{len(rows) + 1}"

    for c_idx in range(1, 6):
        max_len = max(len(str(ws.cell(r, c_idx).value or "")) for r in range(1, len(rows) + 2))
        ws.column_dimensions[get_column_letter(c_idx)].width = min(max_len + 4, 52)

    # Aba Resumo Gerencial
    ws_res = wb.create_sheet(title="Resumo Gerencial")
    res_headers = ["DEPARTAMENTO", "GRUPOS", "SUBGRUPOS", "CATEGORIAS", "SUBCATEGORIAS (LINHAS)", "ESCOPO / REGRA DE NEGÓCIO"]
    for col_idx, h in enumerate(res_headers, 1):
        cell = ws_res.cell(1, col_idx, h)
        cell.fill = header_fill
        cell.font = header_font
        cell.border = thin_border
    ws_res.row_dimensions[1].height = 24

    stats = {}
    for d, g, sg, c, sc in rows:
        s = stats.setdefault(d, {"g": set(), "sg": set(), "c": set(), "n": 0})
        s["g"].add(g)
        s["sg"].add((g, sg))
        s["c"].add((g, sg, c))
        s["n"] += 1

    deptos_ordenados = sorted(stats.keys(), key=lambda x: ORDEM_DEPTOS.get(x, 99))
    for idx, d in enumerate(deptos_ordenados, 2):
        s = stats[d]
        vals = [d, len(s["g"]), len(s["sg"]), len(s["c"]), s["n"], DESCRICAO_DEPTOS.get(d, "")]
        for c_idx, v in enumerate(vals, 1):
            cell = ws_res.cell(idx, c_idx, v)
            cell.font = Font(name="Calibri", size=10, bold=(c_idx == 1))
            cell.border = thin_border
            if c_idx in (2, 3, 4, 5):
                cell.alignment = Alignment(horizontal="center")

    tot_row = len(deptos_ordenados) + 2
    ws_res.cell(tot_row, 1, "TOTAL GERAL").font = Font(name="Calibri", size=10, bold=True)
    for c_idx, col_let in [(2, "B"), (3, "C"), (4, "D"), (5, "E")]:
        cell = ws_res.cell(tot_row, c_idx, f"=SUM({col_let}2:{col_let}{tot_row-1})")
        cell.font = Font(name="Calibri", size=10, bold=True)
        cell.alignment = Alignment(horizontal="center")
        cell.border = thin_border
    ws_res.cell(tot_row, 1).border = thin_border
    ws_res.cell(tot_row, 6).border = thin_border

    widths_res = [30, 12, 14, 14, 24, 95]
    for c_idx, w in enumerate(widths_res, 1):
        ws_res.column_dimensions[get_column_letter(c_idx)].width = w

    if ORIG_XLSX.exists():
        wb_orig = openpyxl.load_workbook(ORIG_XLSX, data_only=True)
        for sname in wb_orig.sheetnames:
            copiar_aba(wb_orig, sname, wb, f"Ref_{sname}")

    wb.save(DEST_XLSX)
    print(f"Planilha salva com sucesso em: {DEST_XLSX}")
    for d in deptos_ordenados:
        s = stats[d]
        print(f"  {d}: {len(s['g'])} grupos | {len(s['sg'])} subgrupos | {len(s['c'])} categorias | {s['n']} subcategorias")


if __name__ == "__main__":
    main()
