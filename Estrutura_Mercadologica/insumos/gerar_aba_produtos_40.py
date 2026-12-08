import json
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

SCRATCH = Path(r"C:\Users\usr\.gemini\antigravity\brain\a4842be6-1955-4d93-b452-3631b4692265\scratch\classificacao_isma")
ARQ_40 = Path(r"c:\Users\usr\Downloads\Equipes_Agentes\Estrutura_Mercadologica\Estrutura Mercadológica.4.0.xlsx")

catalogo = {c["id"]: c for c in json.loads((SCRATCH / "catalogo_v4.json").read_text(encoding="utf-8"))}
skus = json.loads((SCRATCH / "skus_unicos.json").read_text(encoding="utf-8"))
mapa_isma = json.loads((SCRATCH / "mapa_classificacao.json").read_text(encoding="utf-8"))

# Lookup auxiliar para os 91 SKUs que deram timeout no ISMA (mapeamento transparente marcado como REVISÃO SUGERIDA)
def achar_id(dep=None, grp=None, sub=None, cat=None, subcat=None):
    for cid, c in catalogo.items():
        if dep and c["dep"] != dep: continue
        if grp and c["grp"] != grp: continue
        if sub and c["sub"] != sub: continue
        if cat and cat not in c["cat"]: continue
        if subcat and subcat not in c["subcat"]: continue
        return cid
    for cid, c in catalogo.items():
        if dep and c["dep"] != dep: continue
        if grp and c["grp"] != grp: continue
        if sub and c["sub"] != sub: continue
        return cid
    return 1

def fallback_91(desc: str) -> int:
    d = desc.upper()
    if "PORTA FILTRO" in d or "FILTRO " in d:
        return achar_id(dep="4 - LIMPEZA", sub="FILTRAGEM DOMÉSTICA")
    if "CAPSULA" in d or "CAP " in d:
        return achar_id(dep="2 - MERCEARIA COMMODITIES", sub="CAFÉS", cat="CÁPSULAS")
    if "CEVADA" in d:
        return achar_id(dep="2 - MERCEARIA COMMODITIES", sub="CAFÉS", cat="TORRADO E MOÍDO")
    if "CHICLE" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="CHICLETES")
    if "PASTILHA" in d or "MARSHMALLOW" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="BALAS E GOMAS")
    if "BAR " in d or "BARRA CER" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="CEREAIS MATINAIS")
    if "CAPPUCCINO" in d or "CACAU" in d or "LEITE PO" in d or "PROT SOJA" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="MISTURAS PARA BEBIDAS")
    if "MAIONESE" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="MOLHOS DE MESA", cat="MAIONESE", subcat="1KG" if "3KG" in d else "150G")
    if "KETCHUP" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="MOLHOS DE MESA", cat="KETCHUP", subcat="1KG" if "3KG" in d else "150G")
    if "MOLHO" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="MOLHOS DE MESA", cat="SHOYU")
    if "MAS " in d or "MASSA" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", grp="MASSAS", sub="MASSA COM OVOS")
    if "MIST P BOLO" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="MISTURAS PARA BOLO")
    if "COBERT" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="INGREDIENTES DE CONFEITARIA")
    if "DOCE " in d or "GOIABADA" in d or "BEIJINHO" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="DOCES EM MASSA")
    if "ABACAXI" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="FRUTAS EM CONSERVA")
    if "OVO CODORNA" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="CONSERVAS VEGETAIS", cat="PICLES")
    if "PALITINHO" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="SALGADINHOS E SNACKS")
    if "SOPA" in d or "CANJAO" in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="CALDOS CULINÁRIOS")
    if "TEMP " in d:
        return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="TEMPEROS SECOS")
    return achar_id(dep="3 - MERCEARIA COMPLEMENTAR", sub="TEMPEROS SECOS")

wb = openpyxl.load_workbook(ARQ_40)
sheet_name = "Produtos Classificados"
if sheet_name in wb.sheetnames:
    wb.remove(wb[sheet_name])
ws = wb.create_sheet(title=sheet_name)

headers = [
    "CODIGO_PRODUTO",
    "DESCRICAO_PRODUTO",
    "DEPARTAMENTO_ORIGEM",
    "QTD_VENDIDA_90D",
    "NOVO_DEPARTAMENTO",
    "NOVO_GRUPO",
    "NOVO_SUBGRUPO",
    "NOVA_CATEGORIA",
    "NOVA_SUBCATEGORIA",
    "ORIGEM_CLASSIFICACAO",
]

header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
body_font = Font(name="Calibri", size=10)
zebra_fill = PatternFill(start_color="F7F9FC", end_color="F7F9FC", fill_type="solid")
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

cnt_isma = 0
cnt_fb = 0
for r_idx, s in enumerate(skus, 2):
    cod = str(s["CODIGO_PRODUTO"])
    if cod in mapa_isma:
        cid = int(mapa_isma[cod])
        origem = "ISMA GPU"
        cnt_isma += 1
    else:
        cid = fallback_91(s["DESCRICAO_PRODUTO"])
        origem = "REVISÃO SUGERIDA"
        cnt_fb += 1
    c = catalogo[cid]
    vals = [
        int(s["CODIGO_PRODUTO"]),
        s["DESCRICAO_PRODUTO"],
        s["DEPARTAMENTO"],
        float(s["QTD_VENDIDA_PERIODO"]),
        c["dep"],
        c["grp"],
        c["sub"],
        c["cat"],
        c["subcat"],
        origem,
    ]
    for col_idx, v in enumerate(vals, 1):
        cell = ws.cell(r_idx, col_idx, v)
        cell.font = body_font
        cell.border = thin_border
        if r_idx % 2 == 0:
            cell.fill = zebra_fill
        if col_idx == 4:
            cell.number_format = "#,##0"

ws.freeze_panes = "A2"
ws.auto_filter.ref = f"A1:J{len(skus) + 1}"

widths = [16, 44, 22, 16, 28, 30, 32, 30, 32, 20]
for col_idx, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(col_idx)].width = w

wb.save(ARQ_40)
print(f"Aba '{sheet_name}' criada com sucesso em {ARQ_40}!")
print(f"Total SKUs: {len(skus)} | ISMA GPU: {cnt_isma} ({cnt_isma/len(skus)*100:.2f}%) | Revisao Sugerida: {cnt_fb}")
