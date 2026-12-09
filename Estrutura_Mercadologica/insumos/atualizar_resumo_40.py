from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

ARQ_40 = Path(r"c:\Users\usr\Downloads\Equipes_Agentes\Estrutura_Mercadologica\Estrutura Mercadológica.4.0.xlsx")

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

ESCOPO_NEGOCIO = {
    "ALMOXARIFADO": (
        "Itens SEM revenda: consumo interno da loja/escritório, embalagens operacionais "
        "(checkout, açougue, padaria, FLV), EPIs, uniformes, materiais de manutenção, "
        "estruturas de montagem e reforma, equipamentos/imobilizado, TI e retornáveis/vasilhames."
    ),
    "1 - BEBIDAS": (
        "Dividido em 2 grupos simétricos: BEBIDAS NÃO ALCOÓLICAS e BEBIDAS ALCOÓLICAS. "
        "Subcategorias calibradas pelas embalagens e públicos reais de venda (Lata 269/350 ml, "
        "Latão 473 ml, Long Neck 330/355 ml, Litrinho 300 ml, Garrafa 600 ml, Litrão 1 L, "
        "PET 200 ml/600 ml/1,5 L/2 L/3 L, Galão 5 L/20 L). Achocolatados/bebidas lácteas UHT não ficam aqui."
    ),
    "2 - MERCEARIA COMMODITIES": (
        "Alimentos básicos de alto giro, margem competitiva e cesta básica: arroz, feijão, "
        "açúcares, farináceos, óleos, azeites, cafés, erva-mate (500 g / 1 kg), grãos e sal, "
        "estruturados por tipo de grão/produto e gramagem real de compra."
    ),
    "3 - MERCEARIA COMPLEMENTAR": (
        "Alimentos de valor agregado, conveniência e indulgência. Inclui Achocolatados e "
        "Bebidas Lácteas UHT (Matinais). Massas organizadas por Composição (Com Ovos, Sêmola, "
        "Grano Duro, Integral, Sem Glúten, Lasanha, Instantânea) -> Corte -> Gramagem. "
        "Biscoitos, salgadinhos, chocolates e sobremesas quebrados por tipo e gramagem (sem sabores)."
    ),
    "4 - LIMPEZA": (
        "Departamento exclusivo para limpeza doméstica (separado de Perfumaria): lavanderia, "
        "cozinha/louças, limpeza pesada/pisos, controle de pragas/odores, celulose de mesa/cozinha "
        "e utensílios de limpeza, calibrados por formato e volume real (500 ml, 1 L, 2 L, 5 L)."
    ),
    "5 - PERFUMARIA": (
        "Higiene pessoal, saúde e beleza: banho, desodorantes (Roll-on 50 ml, Aerosol 150 ml/250 ml+), "
        "papel higiênico (4, 12, 16-18, 24-40 rolos), cuidados capilares, higiene bucal, feminina, "
        "bebê/fraldas, barba/cutelaria, maquiagem, proteção solar e primeiros socorros."
    ),
    "6 - PET CARE": (
        "Alimentação seca/úmida, petiscos, higiene sanitária (areias 4 kg/18 kg e tapetes) e "
        "acessórios para cães, gatos e outros animais, quebrados por fase/porte e faixa de peso "
        "(sachês, 500 g-1 kg, 3-5 kg, 10,1-15 kg+), sem pulverização por sabores."
    ),
    "7 - ATACADO": (
        "Operação Cash & Carry / Atacarejo e Food Service: fardos, caixas fechadas, sacarias "
        "e galões institucionais voltados a transformadores, comerciantes e compras de grande volume."
    ),
    "8 - PERECÍVEIS": (
        "Açougue, Aves, Peixaria, Fiambreria, Laticínios/OPLS, Congelados/Sorvetes, Padaria "
        "Produção Própria, Padaria Industrializada, Hortifrúti (FLV) e Ovos — diferenciando "
        "venda por peso/balança vs. peso fixo/embalado e faixas reais de consumo."
    ),
    "9 - NÃO ALIMENTOS": (
        "Produtos de revenda com código de barras: bazar/utilidades domésticas, organização, "
        "cama/mesa/banho, vestuário, descartáveis/festas, churrasco/carvão, ferragens/elétrica, "
        "automotivo, papelaria, jardim, lazer/brinquedos, eletroportáteis, tabacaria, sazonal e serviços/vales."
    ),
}


def main():
    wb = openpyxl.load_workbook(ARQ_40)
    ws_arvore = wb["Árvore Mercadológica"]

    stats = {}
    for r in range(2, ws_arvore.max_row + 1):
        d = ws_arvore.cell(r, 1).value
        g = ws_arvore.cell(r, 2).value
        sg = ws_arvore.cell(r, 3).value
        c = ws_arvore.cell(r, 4).value
        if not d:
            continue
        d_str = str(d).strip()
        s = stats.setdefault(d_str, {"g": set(), "sg": set(), "c": set(), "n": 0})
        s["g"].add(g)
        s["sg"].add((g, sg))
        s["c"].add((g, sg, c))
        s["n"] += 1

    # Recriar aba Resumo Gerencial preservando posição 0
    if "Resumo Gerencial" in wb.sheetnames:
        idx_res = wb.sheetnames.index("Resumo Gerencial")
        wb.remove(wb["Resumo Gerencial"])
        ws_res = wb.create_sheet(title="Resumo Gerencial", index=idx_res)
    else:
        ws_res = wb.create_sheet(title="Resumo Gerencial", index=0)

    navy_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    sub_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    zebra_fill = PatternFill(start_color="F7F9FC", end_color="F7F9FC", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin", color="D0D7DE"),
        right=Side(style="thin", color="D0D7DE"),
        top=Side(style="thin", color="D0D7DE"),
        bottom=Side(style="thin", color="D0D7DE"),
    )

    # Título executivo
    ws_res.merge_cells("A1:F1")
    t_cell = ws_res.cell(1, 1, "ESTRUTURA MERCADOLÓGICA 4.0 — RESUMO EXECUTIVO E ESCOPO DE NEGÓCIO")
    t_cell.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    t_cell.fill = navy_fill
    t_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_res.row_dimensions[1].height = 30

    ws_res.merge_cells("A2:F2")
    s_cell = ws_res.cell(
        2, 1,
        "Hierarquia de 5 níveis (Departamento > Grupo > Subgrupo > Categoria > Subcategoria) | "
        "Padrão ABRAS / Nielsen CDT / GS1 calibrado pelo histórico real de 90 dias (abase.parquet)"
    )
    s_cell.font = Font(name="Calibri", size=10, italic=True, color="1F4E78")
    s_cell.fill = sub_fill
    s_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_res.row_dimensions[2].height = 22

    headers = [
        "DEPARTAMENTO (NÍVEL 1)",
        "GRUPOS",
        "SUBGRUPOS",
        "CATEGORIAS",
        "SUBCATEGORIAS (LINHAS)",
        "DEFINIÇÃO DE ESCOPO DE NEGÓCIO E CRITÉRIOS DE BI (V4.0)",
    ]
    for col_idx, h in enumerate(headers, 1):
        c = ws_res.cell(4, col_idx, h)
        c.fill = navy_fill
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        c.alignment = Alignment(horizontal="center" if col_idx in (2, 3, 4, 5) else "left", vertical="center", wrap_text=True)
        c.border = thin_border
    ws_res.row_dimensions[4].height = 26

    deptos = sorted(stats.keys(), key=lambda x: ORDEM_DEPTOS.get(x, 99))
    row_curr = 5
    for idx, d in enumerate(deptos):
        s = stats[d]
        vals = [d, len(s["g"]), len(s["sg"]), len(s["c"]), s["n"], ESCOPO_NEGOCIO.get(d, "")]
        for col_idx, v in enumerate(vals, 1):
            c = ws_res.cell(row_curr, col_idx, v)
            c.font = Font(name="Calibri", size=10, bold=(col_idx == 1))
            c.border = thin_border
            c.alignment = Alignment(
                horizontal="center" if col_idx in (2, 3, 4, 5) else "left",
                vertical="center",
                wrap_text=True,
            )
            if idx % 2 == 1:
                c.fill = zebra_fill
        ws_res.row_dimensions[row_curr].height = 42
        row_curr += 1

    # Linha Total Geral
    ws_res.cell(row_curr, 1, "TOTAL GERAL").font = Font(name="Calibri", size=10, bold=True, color="1F4E78")
    ws_res.cell(row_curr, 1).fill = sub_fill
    ws_res.cell(row_curr, 1).border = thin_border
    ws_res.cell(row_curr, 1).alignment = Alignment(horizontal="left", vertical="center")

    for col_idx, col_let in [(2, "B"), (3, "C"), (4, "D"), (5, "E")]:
        c = ws_res.cell(row_curr, col_idx, f"=SUM({col_let}5:{col_let}{row_curr-1})")
        c.font = Font(name="Calibri", size=10, bold=True, color="1F4E78")
        c.fill = sub_fill
        c.border = thin_border
        c.alignment = Alignment(horizontal="center", vertical="center")

    c_tot_desc = ws_res.cell(row_curr, 6, "10 Departamentos cobrindo 100% da operação (Revenda + Atacado + Almoxarifado)")
    c_tot_desc.font = Font(name="Calibri", size=10, bold=True, color="1F4E78")
    c_tot_desc.fill = sub_fill
    c_tot_desc.border = thin_border
    c_tot_desc.alignment = Alignment(horizontal="left", vertical="center")
    ws_res.row_dimensions[row_curr].height = 24

    # Bloco de Governança e Premissas
    row_gov = row_curr + 2
    ws_res.merge_cells(f"A{row_gov}:F{row_gov}")
    g_title = ws_res.cell(row_gov, 1, "PREMISSAS DE GOVERNANÇA E USO EM BI / ERP (VERSÃO 4.0)")
    g_title.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    g_title.fill = navy_fill
    g_title.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_res.row_dimensions[row_gov].height = 24

    regras = [
        ("1. Hierarquia Estrita (5 Níveis)", "Todo SKU cadastrado deve possuir obrigatoriamente Departamento, Grupo, Subgrupo, Categoria e Subcategoria preenchidos, sem níveis vazios."),
        ("2. Proibição de Genéricos", "Evitar categorias/subcategorias genéricas ('Diversos', 'Outros') que distorcem análises de margem, ruptura e giro."),
        ("3. Foco em Decisão de BI (Sem Sabores)", "Subcategorias refletem atributos gerenciais (embalagem, volume, gramagem, composição ou formato de venda), nunca sabores ou fragrâncias isoladas."),
        ("4. Separação Revenda vs. Consumo", "Todo item de consumo interno, EPI, embalagem operacional, manutenção e reforma pertence exclusivamente ao departamento ALMOXARIFADO."),
        ("5. Calibragem por Dados Reais", "Volumes e gramagens (ex: Cervejas 269/350/473 ml, Long Neck 330/355 ml, Litrão 1 L; Refrigerantes 200/350/600 ml, 2 L, 3 L) validados com vendas de 90 dias."),
    ]
    for idx, (regra, desc) in enumerate(regras):
        r_idx = row_gov + 1 + idx
        c1 = ws_res.cell(r_idx, 1, regra)
        c1.font = Font(name="Calibri", size=10, bold=True)
        c1.border = thin_border
        c1.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        ws_res.merge_cells(f"B{r_idx}:F{r_idx}")
        c2 = ws_res.cell(r_idx, 2, desc)
        c2.font = Font(name="Calibri", size=10)
        for cc in range(2, 7):
            ws_res.cell(r_idx, cc).border = thin_border
        c2.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws_res.row_dimensions[r_idx].height = 24

    widths = [30, 11, 13, 13, 24, 96]
    for col_idx, w in enumerate(widths, 1):
        ws_res.column_dimensions[get_column_letter(col_idx)].width = w

    ws_res.views.sheetView[0].showGridLines = True
    wb.save(ARQ_40)
    print(f"Resumo Gerencial atualizado com sucesso em: {ARQ_40}")


if __name__ == "__main__":
    main()
