import os
from gerar_dashboard_cadastro import carregar_dados, gerar_html


BASE_DIR = os.path.join("Aplicativos", ".tratamento_dados")
ARQUIVO_ENTRADA = os.path.join(BASE_DIR, "a_produtivo.txt")
SAIDA_HTML = os.path.join(BASE_DIR, "dashboard_comercial_evolucao.html")

ATIVIDADES_COMERCIAL = [
    ("QTD_PEDIDOS_INCLUIDOS", "Pedidos Incluídos", True),
    ("QTD_ACORDOS_INCLUIDOS", "Acordos Incluídos", True),
    ("QTD_ACORDOS_ALTERADOS", "Acordos Alterados", True),
    ("QTD_PROD_PRECO_NORMAL", "Preços Normal", True),
    ("QTD_PROD_PRECO_PROMOC", "Preços Promocional", True),
    ("QTD_PROD_DISTINTOS_EMP", "Manutenção Prod/Empresa", True),
    ("QTD_PROD_ALTERADOS", "Produtos Alterados", False),
    ("QTD_ITENS_PEDIDOS", "Itens de Pedidos", False),
    ("DIAS_ATIVOS_PEDIDOS", "Dias Ativos Pedidos", False),
    ("DIAS_ATIVOS_PRECO", "Dias Ativos Preço", False),
]


def main() -> None:
    df, competencias, usuarios = carregar_dados(ARQUIVO_ENTRADA, ATIVIDADES_COMERCIAL)
    gerar_html(
        df,
        competencias,
        usuarios,
        atividades_map=ATIVIDADES_COMERCIAL,
        saida_html=SAIDA_HTML,
        titulo="Evolução Mensal de Atividades — Equipe Comercial",
    )
    print(f"OK_HTML: {SAIDA_HTML}")
    print(f"COMPETENCIAS: {competencias}")
    print(f"USUARIOS ({len(usuarios)}): {usuarios}")


if __name__ == "__main__":
    main()
