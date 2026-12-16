import json
import re
import unicodedata
from pathlib import Path


STOPWORDS_DESCRICAO = {'DE', 'DA', 'DO', 'DAS', 'DOS', 'E', 'EM', 'NO', 'NA', 'COM', 'PARA'}


def normalizar_texto(texto: str) -> str:
    """Remove acentos, converte para maiúsculas e junta número + unidade (ex: 500 ML -> 500ML)."""
    s = unicodedata.normalize('NFKD', str(texto))
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    s = s.upper().strip()
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'(\d)\s+(ML|L|G|KG)\b', r'\1\2', s)
    return s


def extrair_termos_busca(descricao: str) -> list[str]:
    """Extrai os termos principais da descrição informada para compor termos_todos."""
    texto_norm = normalizar_texto(descricao)
    palavras = [p for p in re.split(r'[\s,;]+', texto_norm) if p]
    termos = [p for p in palavras if p not in STOPWORDS_DESCRICAO]
    return termos if termos else palavras


def parse_lojas(entrada_lojas: str) -> list[str]:
    """Converte entrada como '04,14' em ['4', '14'] ou ['*'] para todas."""
    bruto = entrada_lojas.strip().upper()
    if not bruto or bruto in {'*', 'TODAS', 'TODOS', 'TODA', 'TODO'}:
        return ['*']

    lojas = []
    for parte in re.split(r'[,;\s]+', bruto):
        item = parte.strip()
        if not item:
            continue
        if item.isdigit():
            item = str(int(item))
        if item not in lojas:
            lojas.append(item)

    return lojas if lojas else ['*']


def parse_prefixos(entrada_prefixos: str) -> list[str]:
    """Converte entrada como 'VH, VIN' em ['VH', 'VIN'] sem duplicados."""
    bruto = entrada_prefixos.strip()
    if not bruto:
        return []
    prefixos = []
    for parte in re.split(r'[,;\s]+', bruto):
        item = normalizar_texto(parte)
        if item and item not in prefixos:
            prefixos.append(item)
    return prefixos


def solicitar_dados() -> dict:
    """Solicita no terminal descrição, departamento, prefixos, lojas e dias de segurança fixa."""
    while True:
        descricao_input = input("Qual a descrição da exceção? (ex: agua mineral 500ml): ").strip()
        if descricao_input:
            break
        print("A descrição não pode ficar vazia. Tente novamente.")

    dept_input = input("Departamento específico? (Enter para todos, ex: BEBIDAS): ").strip()
    departamento = normalizar_texto(dept_input) if dept_input else None

    prefixos_input = input("Iniciais/prefixos obrigatórios? (Enter para nenhum, ex: VH): ").strip()
    prefixos = parse_prefixos(prefixos_input)

    if prefixos:
        termos_input = input("Termos extras na descrição? (Enter para usar apenas os prefixos): ").strip()
        termos_todos = extrair_termos_busca(termos_input) if termos_input else []
    else:
        termos_todos = extrair_termos_busca(descricao_input)

    lojas_input = input("Quais lojas estarão na exceção? (ex: 04,14 ou * para todas): ").strip()
    lojas = parse_lojas(lojas_input)

    while True:
        dias_input = input("Quantos dias de segurança fixa? ").strip()
        try:
            dias = int(dias_input)
            if dias >= 1:
                break
            print("Informe um número inteiro maior ou igual a 1.")
        except ValueError:
            print("Valor inválido. Digite apenas um número inteiro (ex: 4).")

    lojas_label = "Todas as lojas" if lojas == ['*'] else f"Loja(s) {', '.join(lojas)}"

    regra = {
        "ativo": True,
        "descricao": f"{lojas_label} - {descricao_input} ({dias} dias fixos)",
        "lojas": lojas,
        "departamento": departamento,
        "prefixos": prefixos,
        "termos_todos": termos_todos,
        "termos_excluir": [],
        "modo": "fixo",
        "dias": dias,
    }
    return regra


def incluir_excecao_no_json(nova_regra: dict, caminho_json: Path) -> list[dict]:
    """Carrega o JSON existente (se houver), adiciona a nova regra e salva."""
    regras = []
    if caminho_json.exists():
        with open(caminho_json, 'r', encoding='utf-8') as f:
            conteudo = json.load(f)
            if isinstance(conteudo, list):
                regras = conteudo

    # Regras de lojas específicas devem ficar antes das regras genéricas ("*")
    if nova_regra.get('lojas') != ['*']:
        indice_generica = next(
            (i for i, r in enumerate(regras) if r.get('lojas') == ['*']),
            len(regras),
        )
        regras.insert(indice_generica, nova_regra)
    else:
        regras.append(nova_regra)
    with open(caminho_json, 'w', encoding='utf-8') as f:
        json.dump(regras, f, ensure_ascii=False, indent=2)
        f.write('\n')

    return regras


def main() -> None:
    caminho_json = Path(__file__).parent / 'excecoes_dias_seguranca.json'
    print("=== Cadastro de Exceção de Dias de Segurança ===")
    nova_regra = solicitar_dados()
    regras = incluir_excecao_no_json(nova_regra, caminho_json)

    print("\nExceção incluída com sucesso!")
    print(f"Arquivo: {caminho_json.name} (total de regras: {len(regras)})")
    print(json.dumps(nova_regra, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
