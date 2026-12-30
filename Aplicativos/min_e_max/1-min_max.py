import os
import re
import math
import json
import unicodedata
from pathlib import Path
from datetime import datetime
import pandas as pd

# Função para converter arquivo intermediário para Excel
def converter_para_csv(arquivo_parquet=None):
    """
    Lê o arquivo abase.parquet e exporta ajustepp.xlsx, sem recalcular mínimos/máximos.
    """
    if arquivo_parquet is None:
        p1 = Path(__file__).parent.parent / 'import_querys' / 'abase.parquet'
        p2 = Path(__file__).parent.parent / 'abase.parquet'
        arquivo_parquet = p1 if p1.exists() else p2
    else:
        arquivo_parquet = Path(arquivo_parquet)
    if not arquivo_parquet.exists():
        print(f"ERRO: O arquivo '{arquivo_parquet}' não foi encontrado.")
        return
    print(f"Lendo dados de '{arquivo_parquet.name}'...")
    try:
        df = pd.read_parquet(arquivo_parquet)
    except Exception as e:
        print(f"Erro ao ler Parquet: {e}")
        return
    
    # Renomear CODIGO_EMPRESA para EMPRESA se existir
    if 'CODIGO_EMPRESA' in df.columns:
        df = df.rename(columns={'CODIGO_EMPRESA': 'EMPRESA'})

    # Saneamento de embalagens
    if 'EMBL_TRANSFERENCIA' in df.columns:
        df['EMBL_TRANSFERENCIA'] = df['EMBL_TRANSFERENCIA'].astype(str).str.extract(r'(\d+)')[0].fillna(1).astype(int)

    # Filtro de compradores (Exclui LAURINDO e SANDRO exceto Leite UHT)
    if 'COMPRADOR' in df.columns and 'DESCRICAO_PRODUTO' in df.columns:
        df['COMPRADOR'] = df['COMPRADOR'].apply(
            lambda c: str(c).strip().split()[0].upper() if pd.notna(c) and str(c).strip() and str(c).strip().upper() not in ['NAN', 'NONE'] else 'SEM GESTOR'
        )
        is_laurindo = df['COMPRADOR'] == 'LAURINDO'
        is_sandro = df['COMPRADOR'] == 'SANDRO'
        is_leite_uht = df['DESCRICAO_PRODUTO'].astype(str).str.strip().str.upper().str.startswith('LEITE UHT')
        df = df[~(is_laurindo | (is_sandro & ~is_leite_uht))].copy()

    # Ordena se possível
    if 'CODIGO_PRODUTO' in df.columns and 'EMPRESA' in df.columns:
        df = df.sort_values(by=['CODIGO_PRODUTO', 'EMPRESA'], ascending=[True, True])

    if 'RANK' in df.columns:
        rank_series_orig = df['RANK'].astype(str).str.strip().str.upper()
        df['RANK'] = rank_series_orig.where(rank_series_orig.isin(['A+', 'A-', 'B+', 'B-', 'C+', 'C-', 'A', 'B', 'C']), 'C-')
    elif 'CODIGO_PRODUTO' in df.columns:
        df['RANK'] = 'C-'
    
    arquivo_saida = Path('ajustepp.xlsx')
    try:
        df.to_excel(
            arquivo_saida,
            index=False,
        )
        print(f"Exportação concluída: {arquivo_saida.name}")

    except Exception as e:
        print(f"Erro ao exportar CSV: {e}")

# --- TRAVA DE CONTEXTO ---
if __name__ == '__main__':
    try:
        os.chdir(Path(__file__).parent.resolve())
    except NameError:
        pass

def _normalizar_texto_busca(texto):
    """Normaliza descrição de produto para busca de exceções (sem acentos, maiúscula, unidades coladas)."""
    if texto is None:
        return ''
    s = unicodedata.normalize('NFKD', str(texto))
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    s = s.upper().strip()
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'(\d)\s+(ML|L|G|KG)\b', r'\1\2', s)
    return s


def _aplicar_excecao_dias_seguranca(
    dias_seguranca_atual,
    codigo_empresa,
    dept,
    descricao_produto,
    min_dias_seg_floor,
    excecoes_lookup=None,
):
    """Aplica a primeira exceção ativa compatível de excecoes_dias_seguranca.json."""
    if not excecoes_lookup:
        return dias_seguranca_atual

    emp_str = str(codigo_empresa)
    dept_norm = _normalizar_texto_busca(dept)
    desc_norm = _normalizar_texto_busca(descricao_produto)

    for regra in excecoes_lookup:
        if not regra.get('ativo', True):
            continue

        lojas = regra.get('lojas')
        if lojas:
            lojas_norm = [str(l).strip() for l in lojas]
            if '*' not in lojas_norm and emp_str not in lojas_norm:
                continue

        dept_regra = regra.get('departamento')
        if dept_regra:
            if _normalizar_texto_busca(dept_regra) != dept_norm:
                continue

        prefixos = regra.get('prefixos') or []
        if prefixos and not any(desc_norm.startswith(_normalizar_texto_busca(p)) for p in prefixos):
            continue

        termos_todos = regra.get('termos_todos') or []
        if not all(_normalizar_texto_busca(t) in desc_norm for t in termos_todos):
            continue

        termos_excluir = regra.get('termos_excluir') or []
        if any(_normalizar_texto_busca(t) in desc_norm for t in termos_excluir):
            continue

        modo = str(regra.get('modo', 'fixo')).strip().lower()
        dias_valor = int(regra.get('dias', dias_seguranca_atual))
        if modo == 'reducao':
            return max(min_dias_seg_floor, dias_seguranca_atual - dias_valor)
        return max(min_dias_seg_floor, dias_valor)

    return dias_seguranca_atual


def calcular_min_max(row, dias_relatorio, capacidade_lookup, dias_seguranca_lookup, lojas_especiais_lookup=None, excecoes_dias_lookup=None, exposicao_ranking_lookup=None):
    """
    Função dedicada a calcular as novas propriedades de Estoque Mínimo e Máximo,
    respeitando regras padrão globais e regras individuais customizadas por loja (ex: Loja 14).
    """
    try:
        embalagem = int(row['EMBL_TRANSFERENCIA_NUM'])
    except:
        embalagem = 1
    if embalagem <= 0:
        embalagem = 1
        
    try:
        venda_periodo = float(row['QTD_VENDIDA_NUM'])
    except:
        venda_periodo = 0.0

    try:
        codigo_produto = int(float(str(row['CODIGO_PRODUTO']).strip()))
    except:
        codigo_produto = -1

    try:
        codigo_empresa = int(float(str(row['CODIGO_EMPRESA']).strip()))
    except:
        codigo_empresa = -1

    venda_media = venda_periodo / dias_relatorio

    # Identificar classificação ABC do produto (Regra 18: A+, A-, B+, B-, C+, C-)
    rank_val = row.get('RANK', None)
    rank_produto = (
        str(rank_val).strip().upper()
        if pd.notna(rank_val) and str(rank_val).strip().upper() in ('A+', 'A-', 'B+', 'B-', 'C+', 'C-', 'A', 'B', 'C')
        else 'C-'
    )
    is_rank_c = rank_produto.startswith('C')

    # Parâmetros especiais por loja (se configurado no JSON de lojas especiais)
    regras_loja = {}
    if lojas_especiais_lookup:
        regras_loja = lojas_especiais_lookup.get(str(codigo_empresa), {})

    min_piso_unitario = float(regras_loja.get('min_piso_unitario', 5.0))
    max_piso_unitario = int(regras_loja.get('max_piso_unitario', 10 if min_piso_unitario >= 5 else int(min_piso_unitario * 2)))
    reducao_dias_seg = int(regras_loja.get('reducao_dias_seguranca', 0))
    min_dias_seg_floor = int(regras_loja.get('min_dias_seguranca_floor', 1))
    pct_diferenca = float(regras_loja.get('pct_diferenca_alvo', 0.35))
    fator_diff = pct_diferenca / max(0.01, (1.0 - pct_diferenca))

    # 1. Obter estoque mínimo de segurança com base nas vendas (Regra 7 / Regra 18)
    dept = str(row.get('DEPARTAMENTO', '')).strip().upper()
    dias_seguranca_padrao = 5
    if dias_seguranca_lookup:
        dias_seguranca_padrao = dias_seguranca_lookup.get(dept, 5)

    if is_rank_c:
        # Regra 18: Produtos Ranking C têm dias de segurança fixados em 2 dias (sobrepondo as outras regras)
        dias_seguranca = 2
    else:
        # Aplica redução de dias para lojas em tratamento especial (ex: lojas 4 e 14 em reforma)
        dias_seguranca = max(min_dias_seg_floor, dias_seguranca_padrao - reducao_dias_seg)
        dias_seguranca = _aplicar_excecao_dias_seguranca(
            dias_seguranca,
            codigo_empresa,
            dept,
            row.get('DESCRICAO_PRODUTO', ''),
            min_dias_seg_floor,
            excecoes_dias_lookup,
        )
    minimo_dias = dias_seguranca * venda_media

    # 2. Definir o piso mínimo do produto (Regras 4, 10, 14 e Regra 18 para Ranking C)
    if is_rank_c:
        # Regra 18: Produtos Ranking C têm piso de 3 unidades apenas para itens unitários (emb == 1)
        # e respeitam o mínimo de 40% da embalagem quando a embalagem de transferência for > 1
        min_piso_unitario = 3.0
        max_piso_unitario = 6
        if embalagem == 1:
            min_floor = 3.0
            regra_minimo = 'RANK_C_PISO_3_UNITARIO'
        else:
            min_floor = 0.40 * embalagem
            regra_minimo = 'RANK_C_PISO_40_EMBALAGEM'
    elif embalagem == 1:
        min_floor = min_piso_unitario
        regra_minimo = f'UNITARIO_PISO_{int(min_piso_unitario)}'
    else:
        min_floor = 0.60 * embalagem
        regra_minimo = 'PISO_60_EMBALAGEM'

    # Mínimo obrigatório antes do ajuste de paridade
    min_floor_or_sales = max(minimo_dias, min_floor)

    # 3. Obter capacidade de gôndola
    usa_semelhanca = False
    capacity = capacidade_lookup.get((codigo_produto, codigo_empresa), None)
    if capacity is None or capacity <= 0:
        # Tentar obter por semelhança de lojas
        STORE_TO_GROUP = {
            1: 'PP',
            4: 'P', 5: 'P', 7: 'P',
            8: 'M', 13: 'M', 14: 'M',
            2: 'G', 6: 'G', 11: 'G', 12: 'G', 17: 'G', 18: 'G',
            3: 'GG'
        }
        GROUP_STORES = {
            'PP': [1],
            'P': [4, 5, 7],
            'M': [8, 13, 14],
            'G': [2, 6, 11, 12, 17, 18],
            'GG': [3]
        }
        group = STORE_TO_GROUP.get(codigo_empresa, None)
        if group in ['P', 'M', 'G']:
            caps = [capacidade_lookup.get((codigo_produto, s)) for s in GROUP_STORES[group] if capacidade_lookup.get((codigo_produto, s), 0) > 0]
            if caps:
                capacity = int(round(sum(caps) / len(caps)))
                usa_semelhanca = True
        elif group == 'GG':
            caps = [capacidade_lookup.get((codigo_produto, s)) for s in GROUP_STORES['G'] if capacidade_lookup.get((codigo_produto, s), 0) > 0]
            if caps:
                capacity = int(round((sum(caps) / len(caps)) * 1.25))
                usa_semelhanca = True

    # Regra 18 / Exposição por Ranking (exposicao_ranking.json): reduz capacidade de gôndola conforme o Ranking ABC
    if capacity is not None and capacity > 0:
        default_fator = 0.80 if is_rank_c else 1.0
        if exposicao_ranking_lookup:
            fator_exposicao = float(exposicao_ranking_lookup.get(rank_produto, default_fator))
        else:
            fator_exposicao = default_fator
        if 0 < fator_exposicao < 1.0:
            capacity = max(1, int(math.ceil(capacity * fator_exposicao)))

    pe_min = int(row.get('MINIMO_PONTO_EXTRA', 0))
    pe_max = int(row.get('MAXIMO_PONTO_EXTRA', 0))

    if pe_max > 0 or pe_min > 0:
        ideal_min = math.ceil(min_floor_or_sales)
        if embalagem == 1:
            piso_max_pe = max_piso_unitario
            ideal_max = max(piso_max_pe, ideal_min + math.ceil(fator_diff * ideal_min))
        else:
            ideal_max = ideal_min + max(1, math.ceil((fator_diff * ideal_min) / embalagem)) * embalagem
            
        cap_val = capacity if (capacity is not None and capacity > 0) else 0
        total_capacity = cap_val + pe_max
        
        if ideal_max > total_capacity:
            max_novo = ideal_max - pe_max
            # O padrão (gôndola) absorve o restante da venda
            if embalagem == 1:
                K_target = int(round(pct_diferenca * max_novo))
                min_novo = max_novo - max(1, K_target)
                if min_novo < min_floor:
                    min_novo = math.ceil(min_floor)
                    piso_max_pe = max_piso_unitario
                    max_novo = max(piso_max_pe, min_novo + math.ceil(fator_diff * min_novo))
            else:
                K_target = int(round((pct_diferenca * max_novo) / embalagem))
                min_novo = max_novo - max(1, K_target) * embalagem
                if min_novo < min_floor:
                    min_novo = math.ceil(min_floor)
                    target_diff = fator_diff * min_novo
                    K = max(1, math.ceil(target_diff / embalagem))
                    max_novo = min_novo + K * embalagem
            regra_maximo = 'PE_ABSORVIDO_VENDA_ALTA'
        else:
            if cap_val > 0:
                if embalagem == 1:
                    K_target = int(round(pct_diferenca * cap_val))
                    K_max = int(math.floor(cap_val - min_floor))
                    if K_max >= 1:
                        min_novo = cap_val - max(1, min(K_max, K_target))
                        max_novo = cap_val
                    else:
                        min_novo = math.ceil(min_floor)
                        max_novo = min_novo + 1
                else:
                    K_target = int(round((pct_diferenca * cap_val) / embalagem))
                    K_max = int(math.floor((cap_val - min_floor) / embalagem))
                    if K_max >= 1:
                        min_novo = cap_val - max(1, min(K_max, K_target)) * embalagem
                        max_novo = cap_val
                    else:
                        min_novo = math.ceil(min_floor)
                        max_novo = min_novo + embalagem
                regra_maximo = 'PE_ESTETICA_GONDOLA'
            else:
                min_novo = math.ceil(min_floor)
                if embalagem == 1:
                    piso_max_pe = max_piso_unitario
                    max_novo = max(piso_max_pe, min_novo + 1)
                else:
                    max_novo = min_novo + embalagem
                regra_maximo = 'PE_ESTETICA_PISO'
    else:
        # Regra 8, 9 & 10: Máximo (Lógica Padrão sem Ponto Extra)
        usar_capacidade = False
        if capacity is not None and capacity > 0:
            if venda_media <= capacity and min_floor_or_sales < capacity:
                usar_capacidade = True

        if usar_capacidade:
            if embalagem == 1:
                K_max = int(math.floor(capacity - min_floor_or_sales))
                K_target = int(round(pct_diferenca * capacity))
                if K_max >= 1:
                    K = max(1, min(K_max, K_target))
                    min_novo = capacity - K
                    max_novo = capacity
                    regra_maximo = 'CAPACIDADE_DIRETA_SEMELHANCA' if usa_semelhanca else 'CAPACIDADE_DIRETA'
                else:
                    min_novo = math.ceil(min_floor_or_sales)
                    max_novo = min_novo + 1
                    regra_maximo = 'CAPACIDADE_ESTOURADA_MIN_ALTO_SEMELHANCA' if usa_semelhanca else 'CAPACIDADE_ESTOURADA_MIN_ALTO'
            else:
                K_max = int(math.floor((capacity - min_floor_or_sales) / embalagem))
                K_target = int(round((pct_diferenca * capacity) / embalagem))
                if K_max >= 1:
                    K = max(1, min(K_max, K_target))
                    min_novo = capacity - K * embalagem
                    max_novo = capacity
                    regra_maximo = 'CAPACIDADE_DIRETA_SEMELHANCA' if usa_semelhanca else 'CAPACIDADE_DIRETA'
                else:
                    min_novo = math.ceil(min_floor_or_sales)
                    max_novo = min_novo + embalagem
                    regra_maximo = 'CAPACIDADE_ESTOURADA_MIN_ALTO_SEMELHANCA' if usa_semelhanca else 'CAPACIDADE_ESTOURADA_MIN_ALTO'
        else:
            if capacity is not None and capacity > 0:
                if venda_media > capacity:
                    regra_maximo = 'CAP_IGNORADA_VENDA_ALTA_SEMELHANCA' if usa_semelhanca else 'CAP_IGNORADA_VENDA_ALTA'
                else:
                    regra_maximo = 'CAP_IGNORADA_MINIMO_ALTO_SEMELHANCA' if usa_semelhanca else 'CAP_IGNORADA_MINIMO_ALTO'
            else:
                regra_maximo = 'SEM_CAPACIDADE'

            min_novo = math.ceil(min_floor_or_sales)
            if embalagem == 1:
                target_diff = math.ceil(fator_diff * min_novo)
                piso_max_calc = max_piso_unitario
                max_novo = max(piso_max_calc, min_novo + max(1, target_diff))
            else:
                target_diff = fator_diff * min_novo
                K = max(1, math.ceil(target_diff / embalagem))
                max_novo = min_novo + K * embalagem
            regra_maximo += '_ESTOQUE_SEGURANCA'

    # 4. Regras de paridade da embalagem:
    # - Embalagem par -> mínimo obrigatoriamente par (se for ímpar, soma 1)
    # - Embalagem ímpar -> mínimo obrigatoriamente ímpar (se for par, soma 1)
    if embalagem % 2 == 0:
        if min_novo % 2 != 0:
            min_novo += 1
            regra_minimo += '_PAR'
    else:
        if min_novo % 2 == 0:
            min_novo += 1
            regra_minimo += '_IMPAR'

    # Se o mínimo subiu por conta de paridade ou arredondamento, garantir que o máximo é atualizado
    # para que a diferença continue respeitando a embalagem de transferência
    if embalagem == 1:
        if max_novo < min_novo + 1:
            max_novo = min_novo + 1
    else:
        diff = max_novo - min_novo
        if diff < embalagem:
            max_novo = min_novo + embalagem
        else:
            K = math.ceil(diff / embalagem)
            max_novo = min_novo + K * embalagem

    if min_novo > min_floor and venda_media > 0:
        regra_minimo += f'_VENDA_{dias_seguranca}_DIAS'

    cap_out = int(capacity) if (capacity is not None and capacity > 0 and not usa_semelhanca) else None

    return pd.Series([
        round(venda_media, 2),
        int(min_novo),
        int(max_novo),
        regra_minimo,
        regra_maximo,
        cap_out,
    ])


def _resolver_coluna(df, candidatos, nome_logico):
    for coluna in candidatos:
        if coluna in df.columns:
            return coluna
    raise KeyError(
        f"Nao encontrei a coluna de {nome_logico}. "
        f"Candidatas testadas: {candidatos}"
    )


def _resolver_coluna_opcional(df, candidatos):
    for coluna in candidatos:
        if coluna in df.columns:
            return coluna
    return None


def _to_numeric(series):
    return pd.to_numeric(
        series.astype(str).str.replace(',', '.', regex=False),
        errors='coerce',
    )


def obter_itens_diferenca_embalagem(df, dias_relatorio=90):
    """
    Identifica na base original os itens onde a diferença entre máximo e mínimo
    não é múltipla da embalagem de transferência e calcula o MAXIMO_CORRETO.
    Retorna o DataFrame formatado para ser anexado diretamente à planilha unificada.
    """
    try:
        col_produto = _resolver_coluna(
            df,
            ['CODIGO_PRODUTO', 'SEQPRODUTO'],
            'codigo do produto',
        )
        col_descricao = _resolver_coluna(
            df,
            ['DESCRICAO_PRODUTO', 'DESCCOMPLETA'],
            'descricao do produto',
        )
        col_emb = _resolver_coluna(
            df,
            ['EMBL_TRANSFERENCIA', 'EMBALAGEM_TRANSFERENCIA', 'EMBALAGEM'],
            'embalagem de transferencia',
        )
        col_empresa = _resolver_coluna(
            df,
            ['CODIGO_EMPRESA', 'NROEMPRESA'],
            'empresa',
        )
        col_min = _resolver_coluna(
            df,
            [
                'QUANTIDADE_ESTOQUE_MINIMO',
                'ESTOQUE_MINIMO',
                'MINIMO',
                'NOVO_MINIMO',
            ],
            'minimo',
        )
        col_max = _resolver_coluna(
            df,
            [
                'QUANTIDADE_ESTOQUE_MAXIMO',
                'ESTOQUE_MAXIMO',
                'MAXIMO',
                'NOVO_MAXIMO',
            ],
            'maximo',
        )
        col_status_compra = _resolver_coluna_opcional(
            df,
            ['ATIVO_COMPRA', 'STATUS_COMPRA', 'STATUSCOMPRA'],
        )
        col_min_pe = _resolver_coluna_opcional(df, ['MINIMO_PONTO_EXTRA'])
        col_max_pe = _resolver_coluna_opcional(df, ['MAXIMO_PONTO_EXTRA'])
        col_disp = _resolver_coluna_opcional(df, ['QUANTIDADE_DISPONIVEL', 'ESTOQUE_ATUAL'])
        col_forma_abast = _resolver_coluna_opcional(df, ['FORMA_ABASTECIMENTO', 'FORMAABASTECIMENTO', 'FORMA_DE_ABASTECIMENTO', 'TIPO_ABASTECIMENTO'])
        col_comprador = _resolver_coluna_opcional(df, ['COMPRADOR', 'APELIDO', 'APELIDO_COMPRADOR', 'NOME_COMPRADOR'])
    except KeyError as e:
        print(f"[AVISO] Falha ao resolver colunas para divergência de embalagem: {e}")
        return pd.DataFrame()

    renames = {
        col_produto: 'CODIGO_PRODUTO',
        col_descricao: 'DESCRICAO_PRODUTO',
        col_emb: 'EMBL_TRANSFERENCIA',
        col_empresa: 'EMPRESA',
        col_min: 'MINIMO',
        col_max: 'MAXIMO',
    }
    if col_min_pe: renames[col_min_pe] = 'MINIMO_PONTO_EXTRA'
    if col_max_pe: renames[col_max_pe] = 'MAXIMO_PONTO_EXTRA'
    if col_disp: renames[col_disp] = 'QUANTIDADE_DISPONIVEL'
    if col_forma_abast: renames[col_forma_abast] = 'FORMA_ABASTECIMENTO'
    if col_comprador: renames[col_comprador] = 'COMPRADOR'

    work = df[list(renames.keys())].copy()
    work = work.rename(columns=renames)

    if col_status_compra and col_status_compra in df.columns:
        work['Status'] = df[col_status_compra].astype(str).str.strip().str.upper()
    else:
        work['Status'] = 'A'

    work['CODIGO_PRODUTO'] = pd.to_numeric(work['CODIGO_PRODUTO'], errors='coerce').fillna(-1).astype(int)
    work['EMPRESA'] = pd.to_numeric(work['EMPRESA'], errors='coerce').fillna(-1).astype(int)
    work['EMBL_TRANSFERENCIA'] = _to_numeric(
        work['EMBL_TRANSFERENCIA']
        .astype(str)
        .str.extract(r'(\d+[\.,]?\d*)')[0]
    ).fillna(1).astype(int)
    work['MINIMO'] = _to_numeric(work['MINIMO']).fillna(0).astype(int)
    work['MAXIMO'] = _to_numeric(work['MAXIMO']).fillna(0).astype(int)

    # Filtra apenas lojas válidas (exceto CDs 15 e 16) e produtos válidos
    work = work[(work['CODIGO_PRODUTO'] > 0) & (work['EMPRESA'] > 0) & (~work['EMPRESA'].isin([15, 16]))].copy()

    # Filtro de compradores (Exclui LAURINDO e SANDRO exceto Leite UHT)
    if 'COMPRADOR' in work.columns and 'DESCRICAO_PRODUTO' in work.columns:
        work_comp = work['COMPRADOR'].apply(
            lambda c: str(c).strip().split()[0].upper() if pd.notna(c) and str(c).strip() and str(c).strip().upper() not in ['NAN', 'NONE'] else 'SEM GESTOR'
        )
        is_laurindo_div = work_comp == 'LAURINDO'
        is_sandro_div = work_comp == 'SANDRO'
        is_leite_uht_div = work['DESCRICAO_PRODUTO'].astype(str).str.strip().str.upper().str.startswith('LEITE UHT')
        work = work[~(is_laurindo_div | (is_sandro_div & ~is_leite_uht_div))].copy()

    work['DIFERENCA_MIN_MAX'] = work['MAXIMO'] - work['MINIMO']

    # Identifica itens onde a diferença (MAX - MIN) não é múltipla da embalagem
    # ou a paridade do mínimo não condiz com a paridade da embalagem
    emb_par_check = (work['EMBL_TRANSFERENCIA'] % 2 == 0)
    min_impar_check = (work['MINIMO'] % 2 != 0)
    paridade_incorreta = (work['MINIMO'] > 0) & ((emb_par_check & min_impar_check) | ((~emb_par_check) & (~min_impar_check)))

    nao_multiplo = (
        (
            (work['EMBL_TRANSFERENCIA'] > 1)
            & (work['DIFERENCA_MIN_MAX'] > 0)
            & (work['DIFERENCA_MIN_MAX'] % work['EMBL_TRANSFERENCIA'] != 0)
        )
        | paridade_incorreta
    )

    resultado = work[nao_multiplo].copy()
    if resultado.empty:
        return pd.DataFrame()

    # Calcula o mínimo e o máximo corrigidos (respeitando paridade da embalagem e próximo múltiplo válido da embalagem acima do mínimo)
    emb_par = (resultado['EMBL_TRANSFERENCIA'] % 2 == 0)
    min_impar = (resultado['MINIMO'] % 2 != 0)
    precisa_ajuste_paridade = (emb_par & min_impar) | ((~emb_par) & (~min_impar))
    resultado['MINIMO_CORRETO'] = (resultado['MINIMO'] + precisa_ajuste_paridade.astype(int)).astype(int)
    resultado['DIFERENCA_CORRIGIDA'] = (resultado['MAXIMO'] - resultado['MINIMO_CORRETO']).clip(lower=1)

    resultado['MAXIMO_CORRETO'] = (
        resultado['MINIMO_CORRETO']
        + (
            resultado['DIFERENCA_CORRIGIDA']
            / resultado['EMBL_TRANSFERENCIA'].replace(0, 1)
        ).apply(math.ceil)
        * resultado['EMBL_TRANSFERENCIA']
    ).astype(int)

    # Quantidade disponível
    qtd_disp_series = _to_numeric(resultado['QUANTIDADE_DISPONIVEL']).fillna(0).astype(int) if 'QUANTIDADE_DISPONIVEL' in resultado.columns else 0

    # Constrói o DataFrame alinhado com as colunas finais de df_export
    df_div = pd.DataFrame({
        'CODIGO_PRODUTO': resultado['CODIGO_PRODUTO'].astype(int),
        'DESCRICAO_PRODUTO': resultado['DESCRICAO_PRODUTO'],
        'COMPRADOR': resultado['COMPRADOR'].apply(lambda c: str(c).strip().split()[0].upper() if pd.notna(c) and str(c).strip() and str(c).strip().upper() not in ['NAN', 'NONE'] else 'SEM GESTOR') if 'COMPRADOR' in resultado.columns else 'SEM GESTOR',
        'EMBL_TRANSFERENCIA': resultado['EMBL_TRANSFERENCIA'].astype(int),
        'EMPRESA': resultado['EMPRESA'].astype(int),
        'QUANTIDADE_DISPONIVEL': qtd_disp_series,
        'VENDA_MEDIA': 0.0,
        'DIAS_ESTOQUE': 0.0,
        'MINIMO': resultado['MINIMO_CORRETO'].astype(int),
        'MAXIMO': resultado['MAXIMO_CORRETO'].astype(int),
        'DIAS_RELATORIO_VENDA': dias_relatorio,
        'QUANTIDADE_ESTOQUE_MINIMO': resultado['MINIMO'].astype(int),
        'QUANTIDADE_ESTOQUE_MAXIMO': resultado['MAXIMO'].astype(int),
        'MINIMO_PONTO_EXTRA': _to_numeric(resultado['MINIMO_PONTO_EXTRA']).fillna(0).astype(int) if 'MINIMO_PONTO_EXTRA' in resultado.columns else 0,
        'MAXIMO_PONTO_EXTRA': _to_numeric(resultado['MAXIMO_PONTO_EXTRA']).fillna(0).astype(int) if 'MAXIMO_PONTO_EXTRA' in resultado.columns else 0,
        'REGRA_MINIMO': 'AJUSTE_DIFERENCA_EMBALAGEM',
        'REGRA_MAXIMO': 'AJUSTE_DIFERENCA_EMBALAGEM',
        'Status': resultado['Status'],
        'capacidade_gondola': None,
        'FORMA_ABASTECIMENTO': resultado['FORMA_ABASTECIMENTO'] if 'FORMA_ABASTECIMENTO' in resultado.columns else None
    })

    return df_div


def processar_calculos():
    # Caminho corporativo centralizado
    arquivo_query = Path(__file__).parent.parent / 'import_querys' / 'abase.parquet'
    
    if not arquivo_query.exists():
        print(f"Erro fatal: Não foi encontrado o arquivo fonte de dados no caminho corporativo: {arquivo_query}")
        return
        
    print(f"Carregando base volumosa corporativa '{arquivo_query.name}'...")
    df = pd.read_parquet(arquivo_query)
    df.columns = df.columns.astype(str).str.strip()

    # Determinar automaticamente os dias de pesquisa a partir da coluna no Parquet
    if 'DIAS_PESQUISA' in df.columns and not df.empty:
        try:
            dias_relatorio = int(df['DIAS_PESQUISA'].dropna().iloc[0])
            if dias_relatorio <= 0:
                dias_relatorio = 90
            print(f"Detectada coluna 'DIAS_PESQUISA' no Parquet. Utilizando automaticamente: {dias_relatorio} dias.")
        except Exception:
            dias_relatorio = 90
            print(f"Aviso: Falha ao ler 'DIAS_PESQUISA'. Utilizando padrão de {dias_relatorio} dias.")
    else:
        dias_relatorio = 90
        print(f"Aviso: Coluna 'DIAS_PESQUISA' não encontrada no Parquet. Utilizando padrão de {dias_relatorio} dias.")

    # --- ETAPA INICIAL: ESCOPO DE PROCESSAMENTO (TODAS AS LOJAS OU LOJA ESPECÍFICA) ---
    print("\n" + "="*50)
    print("      DEFINIÇÃO DO ESCOPO DE PROCESSAMENTO")
    print("="*50)
    print("[1] - Todas as Lojas (Geral - exceto CDs)")
    print("[2] - Loja(s) Específica(s) (Processamento Exclusivo)")
    print("="*50)

    while True:
        opcao_escopo = input("-> Digite a opção escolhida (1 ou 2): ").strip()
        if opcao_escopo in ['1', '2']:
            break
        print("x Opção inválida. Digite 1 para Todas as Lojas ou 2 para Loja(s) Específica(s).")

    lojas_selecionadas = []
    if opcao_escopo == '2':
        while True:
            loja_input = input("-> Digite o número da(s) Loja(s) a ser(em) processada(s) (ex: 01, 02, 03 ou 14, 18): ").strip()
            # Extrai todos os números digitados (aceita '01, 02, 03', '1 2 3', '14; 18', etc.)
            lojas_encontradas = [int(num) for num in re.findall(r'\d+', loja_input) if int(num) > 0]
            # Remove duplicados preservando a ordem
            lojas_selecionadas = list(dict.fromkeys(lojas_encontradas))
            if lojas_selecionadas:
                break
            print("x Nenhuma loja válida identificada. Digite números inteiros maiores que 0 (ex: 01, 02, 03 ou 14, 18).")

        lojas_formatadas = [f"{l:02d}" if l < 10 else str(l) for l in lojas_selecionadas]
        lojas_str = ", ".join(lojas_formatadas)
        print(f"\n=> Filtrando o banco de dados exclusivamente para a(s) Loja(s): {lojas_str} ({len(lojas_selecionadas)} loja(s) selecionada(s))...")
        df['CODIGO_EMPRESA_INT'] = pd.to_numeric(df['CODIGO_EMPRESA'], errors='coerce').fillna(-1).astype(int)
        df = df[df['CODIGO_EMPRESA_INT'].isin(lojas_selecionadas)].copy()
        df = df.drop(columns=['CODIGO_EMPRESA_INT'])
        print(f"=> Total de registros carregados para a(s) Loja(s) {lojas_str}: {len(df)} linhas.")
        if df.empty:
            print(f"[ERRO] Não foram encontrados registros para a(s) Loja(s) {lojas_str} no arquivo abase.parquet.")
            return
    else:
        print("\n=> Processando todas as lojas da rede (exceto CDs)...")
        # Remove CDs (empresas 15 e 16) do cálculo e exportação
        if 'CODIGO_EMPRESA' in df.columns:
            antes = len(df)
            df['CODIGO_EMPRESA_TEMP'] = pd.to_numeric(df['CODIGO_EMPRESA'], errors='coerce').fillna(-1).astype(int)
            df = df[~df['CODIGO_EMPRESA_TEMP'].isin([15, 16])].copy()
            df = df.drop(columns=['CODIGO_EMPRESA_TEMP'])
            depois = len(df)
            print(f"Removidos {antes - depois} registros de CDs (empresas 15 e 16) do cálculo e exportação.")

    # Filtro de Ativos (Garante que só produtos em linha na loja recebam sugestão)
    if 'ATIVO_COMPRA' in df.columns:
        print("Filtrando apenas produtos ATIVOS para as lojas...")
        df = df[df['ATIVO_COMPRA'] == 'A'].copy()
    else:
        print("[AVISO] Coluna 'ATIVO_COMPRA' não encontrada. Todos os itens serão considerados ativos!")
    
    # Saneamento da coluna COMPRADOR (extrai o primeiro nome / apelido)
    if 'COMPRADOR' in df.columns:
        df['COMPRADOR'] = df['COMPRADOR'].apply(
            lambda c: str(c).strip().split()[0].upper() if pd.notna(c) and str(c).strip() and str(c).strip().upper() not in ['NAN', 'NONE'] else 'SEM GESTOR'
        )
    else:
        df['COMPRADOR'] = 'SEM GESTOR'

    # Filtro de compradores: Excluir totalmente LAURINDO e excluir SANDRO (exceto Leite UHT)
    print("Aplicando filtro de compradores: expurgando LAURINDO e produtos não-UHT do SANDRO...")
    antes_comp = len(df)
    is_laurindo = df['COMPRADOR'] == 'LAURINDO'
    is_sandro = df['COMPRADOR'] == 'SANDRO'
    is_leite_uht = df['DESCRICAO_PRODUTO'].astype(str).str.strip().str.upper().str.startswith('LEITE UHT')
    df = df[~(is_laurindo | (is_sandro & ~is_leite_uht))].copy()
    depois_comp = len(df)
    print(f"Filtro de compradores aplicado: {antes_comp - depois_comp} registros expurgados (Laurindo e Sandro não-UHT). Restantes: {depois_comp} registros.")

    # Aplicando Regra Global nº 6 (Saneamento de Inteiros)
    print("Saneando extração de embalagens e ajustando preenchimentos...")
    df['EMBL_TRANSFERENCIA_NUM'] = df['EMBL_TRANSFERENCIA'].astype(str).str.extract(r'(\d+)')[0].fillna(1).astype(int)

    colunas_venda_possiveis = [
        'QTD_VENDIDA_PERIODO',
        'QTD_VENDIDA',
    ]
    coluna_venda = next((c for c in colunas_venda_possiveis if c in df.columns), None)

    if not coluna_venda:
        print(
            'Erro: coluna de venda nao encontrada. '
            'Esperado uma entre: QTD_VENDIDA_PERIODO, QTD_VENDIDA.'
        )
        return

    if pd.api.types.is_numeric_dtype(df[coluna_venda]):
        df['QTD_VENDIDA_NUM'] = pd.to_numeric(
            df[coluna_venda],
            errors='coerce',
        ).fillna(0.0)
    else:
        venda_txt = (
            df[coluna_venda]
            .astype(str)
            .str.strip()
            .str.replace(',', '.', regex=False)
        )
        df['QTD_VENDIDA_NUM'] = pd.to_numeric(
            venda_txt,
            errors='coerce',
        ).fillna(0.0)

    print(
        f"Venda media sera calculada as {coluna_venda} / {dias_relatorio} dias."
    )
    df['DIAS_RELATORIO_VENDA'] = dias_relatorio

    # Salva uma cópia da base antes de somar os pontos extras para avaliar a divergência de embalagem real
    df_original = df.copy()

    # Utilizar ponto extra (campanha) originado nativamente da extração do banco (abase.parquet)
    df['QUANTIDADE_ESTOQUE_MINIMO'] = _to_numeric(df['QUANTIDADE_ESTOQUE_MINIMO']).fillna(0).astype(int)
    df['QUANTIDADE_ESTOQUE_MAXIMO'] = _to_numeric(df['QUANTIDADE_ESTOQUE_MAXIMO']).fillna(0).astype(int)
    
    if 'MINIMO_PONTO_EXTRA' in df.columns and 'MAXIMO_PONTO_EXTRA' in df.columns:
        df['MINIMO_PONTO_EXTRA'] = _to_numeric(df['MINIMO_PONTO_EXTRA']).fillna(0).astype(int)
        df['MAXIMO_PONTO_EXTRA'] = _to_numeric(df['MAXIMO_PONTO_EXTRA']).fillna(0).astype(int)
        
        linhas_com_ponto_extra = int(((df['MINIMO_PONTO_EXTRA'] > 0) | (df['MAXIMO_PONTO_EXTRA'] > 0)).sum())
        print(
            'Campanhas de ponto extra identificadas na base: '
            f'{linhas_com_ponto_extra} linhas possuem ponto extra ativo.'
        )
    else:
        df['MINIMO_PONTO_EXTRA'] = 0
        df['MAXIMO_PONTO_EXTRA'] = 0
        print("[AVISO] Colunas MINIMO_PONTO_EXTRA ou MAXIMO_PONTO_EXTRA não encontradas no Parquet. Nenhuma campanha extra adicionada.")

    col_disp = _resolver_coluna_opcional(df, ['QUANTIDADE_DISPONIVEL', 'ESTOQUE_ATUAL'])
    if col_disp:
        df['QUANTIDADE_DISPONIVEL'] = _to_numeric(df[col_disp]).fillna(0).astype(int)
    else:
        df['QUANTIDADE_DISPONIVEL'] = 0

    # Carregar capacidade.xlsx para construir o lookup de gôndola
    capacidade_path = Path(__file__).parent / 'capacidade.xlsx'
    capacidade_lookup = {}
    if capacidade_path.exists():
        print(f"Carregando capacidade de gôndola de '{capacidade_path.name}'...")
        try:
            df_cap = pd.read_excel(capacidade_path)
            df_cap.columns = df_cap.columns.astype(str).str.strip()
            df_cap['CODIGO_PRODUTO_INT'] = pd.to_numeric(df_cap['CODIGO_PRODUTO'], errors='coerce').fillna(-1).astype(int)
            df_cap['EMPRESA_INT'] = pd.to_numeric(df_cap['EMPRESA'], errors='coerce').fillna(-1).astype(int)
            df_cap['CAPACIDADE_GONDOLA_VAL'] = pd.to_numeric(df_cap['CAPACIDADE_GONDOLA'], errors='coerce').fillna(0).astype(int)
            
            for idx, row_cap in df_cap.iterrows():
                p_code = row_cap['CODIGO_PRODUTO_INT']
                e_code = row_cap['EMPRESA_INT']
                cap_val = row_cap['CAPACIDADE_GONDOLA_VAL']
                if p_code != -1 and e_code != -1:
                    capacidade_lookup[(p_code, e_code)] = cap_val
            print(f"Sucesso: {len(capacidade_lookup)} registros de capacidade mapeados.")
        except Exception as e:
            print(f"Erro ao carregar capacidade.xlsx: {e}")
    else:
        print(f"[AVISO] Arquivo '{capacidade_path.name}' não encontrado no diretório local. A regra de capacidade será ignorada.")
    
    # Carregar dias_seguranca.json para construir o lookup de segurança por departamento
    dias_seguranca_path = Path(__file__).parent / 'dias_seguranca.json'
    dias_seguranca_lookup = {}
    if dias_seguranca_path.exists():
        print(f"Carregando dias de segurança por departamento de '{dias_seguranca_path.name}'...")
        try:
            with open(dias_seguranca_path, 'r', encoding='utf-8') as f:
                dias_seguranca_lookup = json.load(f)
            # Normalizar chaves para maiúsculas
            dias_seguranca_lookup = {k.strip().upper(): v for k, v in dias_seguranca_lookup.items()}
            print(f"Sucesso: {len(dias_seguranca_lookup)} departamentos mapeados.")
        except Exception as e:
            print(f"Erro ao carregar dias_seguranca.json: {e}")
    else:
        print(f"[AVISO] Arquivo '{dias_seguranca_path.name}' não encontrado. O padrão de 5 dias será adotado.")

    # Carregar lojas_especiais.json para lookup de regras customizadas por loja (ex: Lojas 4 e 14)
    lojas_especiais_path = Path(__file__).parent / 'lojas_especiais.json'
    lojas_especiais_lookup = {}
    if lojas_especiais_path.exists():
        try:
            with open(lojas_especiais_path, 'r', encoding='utf-8') as f:
                lojas_especiais_lookup = json.load(f)
            print(f"Sucesso: {len(lojas_especiais_lookup)} lojas com regras especiais mapeadas de '{lojas_especiais_path.name}'.")
            for l_id, r_info in lojas_especiais_lookup.items():
                print(f"  -> Loja {l_id}: {r_info.get('descricao', 'Regra customizada')} (Piso unitário: {r_info.get('min_piso_unitario', 5)} un, Máx piso: {r_info.get('max_piso_unitario', 10)} un, Redução seg: -{r_info.get('reducao_dias_seguranca', 0)} dias, Alvo: {r_info.get('pct_diferenca_alvo', 0.35)*100:.0f}%)")
        except Exception as e:
            print(f"Erro ao carregar lojas_especiais.json: {e}")

    # Carregar excecoes_dias_seguranca.json para exceções específicas por produto/loja
    excecoes_dias_path = Path(__file__).parent / 'excecoes_dias_seguranca.json'
    excecoes_dias_lookup = []
    if excecoes_dias_path.exists():
        try:
            with open(excecoes_dias_path, 'r', encoding='utf-8') as f:
                excecoes_dias_lookup = json.load(f)
            ativas = [r for r in excecoes_dias_lookup if r.get('ativo', True)]
            print(f"Sucesso: {len(ativas)} exceção(ões) ativa(s) de dias de segurança carregada(s) de '{excecoes_dias_path.name}'.")
            for r in ativas:
                print(f"  -> {r.get('descricao', 'Exceção sem descrição')} (modo: {r.get('modo', 'fixo')}, dias: {r.get('dias')})")
        except Exception as e:
            print(f"Erro ao carregar excecoes_dias_seguranca.json: {e}")

    # Carregar exposicao_ranking.json para percentual de exposição de gôndola por Ranking ABC
    exposicao_ranking_path = Path(__file__).parent / 'exposicao_ranking.json'
    exposicao_ranking_lookup = {}
    if exposicao_ranking_path.exists():
        try:
            with open(exposicao_ranking_path, 'r', encoding='utf-8') as f:
                exposicao_ranking_lookup = json.load(f)
            exposicao_ranking_lookup = {k.strip().upper(): float(v) for k, v in exposicao_ranking_lookup.items()}
            print(f"Sucesso: {len(exposicao_ranking_lookup)} níveis de exposição por Ranking carregados de '{exposicao_ranking_path.name}'.")
            resumo_exp = ", ".join(f"{k}: {v*100:.0f}%" for k, v in exposicao_ranking_lookup.items() if k in ['A+', 'A-', 'B+', 'B-', 'C+', 'C-'])
            if resumo_exp:
                print(f"  -> Exposição configurada: {resumo_exp}")
        except Exception as e:
            print(f"Erro ao carregar exposicao_ranking.json: {e}")
    else:
        print(f"[AVISO] Arquivo '{exposicao_ranking_path.name}' não encontrado. Usando padrão (A/B: 100%, C: 80%).")

    # Utilizar coluna RANK vinda diretamente do abase.parquet (Regra 18)
    if 'RANK' in df.columns:
        rank_from_query = df['RANK'].astype(str).str.strip().str.upper()
        df['RANK'] = rank_from_query.where(
            rank_from_query.isin(['A+', 'A-', 'B+', 'B-', 'C+', 'C-', 'A', 'B', 'C']),
            'C-'
        )
    else:
        df['RANK'] = 'C-'
    
    # 2. Computar mínimos e máximos por linha
    print("Rodando cálculos matemáticos matriz...")
    df[
        [
            'VENDA_MEDIA',
            'MINIMO',
            'MAXIMO',
            'REGRA_MINIMO',
            'REGRA_MAXIMO',
            'CAPACIDADE_GONDOLA_SUG',
        ]
    ] = df.apply(
        lambda row: calcular_min_max(row, dias_relatorio, capacidade_lookup, dias_seguranca_lookup, lojas_especiais_lookup, excecoes_dias_lookup, exposicao_ranking_lookup),
        axis=1,
    )

    # 3. Calcular coluna DIAS_ESTOQUE (Estoque Atual / Venda Média Diária)
    # Resultados negativos ou sem venda são definidos como 0.0
    print("Calculando cobertura / dias de estoque por produto...")
    def _calc_dias_estoque(row):
        v_med = float(row.get('VENDA_MEDIA', 0.0))
        estq = float(row.get('QUANTIDADE_DISPONIVEL', 0.0))
        if v_med > 0 and estq > 0:
            return round(estq / v_med, 1)
        return 0.0

    df['DIAS_ESTOQUE'] = df.apply(_calc_dias_estoque, axis=1)
    
    # 4. Aplicar Filtro de Diferença Mínima (>= 5 unidades no mínimo, ou sobreposição da Regra 18 para Ranking C)
    print("Filtrando alterações irrelevantes (< 5 unidades de diferença no mínimo)...")
    df['MINIMO'] = _to_numeric(df['MINIMO']).fillna(0).astype(int)
    df['MAXIMO'] = _to_numeric(df['MAXIMO']).fillna(0).astype(int)
    df['QUANTIDADE_ESTOQUE_MINIMO'] = _to_numeric(df['QUANTIDADE_ESTOQUE_MINIMO']).fillna(0).astype(int)
    df['QUANTIDADE_ESTOQUE_MAXIMO'] = _to_numeric(df['QUANTIDADE_ESTOQUE_MAXIMO']).fillna(0).astype(int)

    # Piso de exclusão dinâmica por loja, embalagem e Ranking C (Regra 18)
    def _get_min_floor_row(row):
        emb = int(row['EMBL_TRANSFERENCIA_NUM'])
        if str(row.get('RANK', '')).strip().upper().startswith('C'):
            if emb == 1:
                return 3.0
            return float(math.ceil(0.40 * emb))
        c_emp = str(int(float(str(row['CODIGO_EMPRESA']).strip())))
        regras_l = lojas_especiais_lookup.get(c_emp, {})
        if emb == 1:
            return float(regras_l.get('min_piso_unitario', 5.0))
        return math.ceil(0.60 * emb)

    min_floor_series = df.apply(_get_min_floor_row, axis=1)
    diff_min = (df['MINIMO'] - df['QUANTIDADE_ESTOQUE_MINIMO']).abs()
    is_rank_c_series = df['RANK'].fillna('').astype(str).str.strip().str.upper().str.startswith('C')
    mudou_rank_c = is_rank_c_series & (
        (df['MINIMO'] != df['QUANTIDADE_ESTOQUE_MINIMO'])
        | (df['MAXIMO'] != df['QUANTIDADE_ESTOQUE_MAXIMO'])
    )

    # Condição de manutenção da linha:
    # - Diferença do mínimo >= 5 unidades
    # - Ou mínimo atual zerado
    # - Ou mínimo atual violando o piso obrigatório da loja/embalagem
    # - Ou mínimo atual violando a paridade da embalagem (embalagem par -> mínimo par; embalagem ímpar -> mínimo ímpar)
    # - Ou produto Ranking C com alteração calculada pela Regra 18 (sobrepondo a Regra 12)
    emb_par_orig = (df['EMBL_TRANSFERENCIA_NUM'] % 2 == 0)
    min_orig_impar = (df['QUANTIDADE_ESTOQUE_MINIMO'] % 2 != 0)
    violou_paridade_orig = (emb_par_orig & min_orig_impar) | ((~emb_par_orig) & (~min_orig_impar))

    manter = (
        (diff_min >= 5)
        | (df['QUANTIDADE_ESTOQUE_MINIMO'] == 0)
        | (df['QUANTIDADE_ESTOQUE_MINIMO'] < min_floor_series)
        | violou_paridade_orig
        | mudou_rank_c
    )
    df = df[manter].copy()

    # Re-aplicar regras de paridade e proporcionalidade no resultado final (em todos os produtos, inclusive Ranking C)
    print("Re-aplicando regras de paridade e proporcionalidade no resultado final...")
    is_even_emb = (df['EMBL_TRANSFERENCIA_NUM'] % 2 == 0)
    is_odd_emb = (df['EMBL_TRANSFERENCIA_NUM'] % 2 != 0)

    # 1. Paridade do Mínimo
    df.loc[is_even_emb & (df['MINIMO'] % 2 != 0), 'MINIMO'] += 1
    df.loc[is_odd_emb & (df['MINIMO'] % 2 == 0), 'MINIMO'] += 1

    # 2. Proporcionalidade do Máximo
    for idx, row in df.iterrows():
        emb = int(row['EMBL_TRANSFERENCIA_NUM'])
        n_min = int(row['MINIMO'])
        n_max = int(row['MAXIMO'])
        
        if emb == 1:
            if n_max < n_min + 1:
                df.at[idx, 'MAXIMO'] = n_min + 1
        else:
            diff = n_max - n_min
            if diff < emb:
                df.at[idx, 'MAXIMO'] = n_min + emb
            else:
                K = math.ceil(diff / emb)
                df.at[idx, 'MAXIMO'] = n_min + K * emb

    # 3. Conversão para inteiros
    df['MINIMO'] = df['MINIMO'].astype(int)
    df['MAXIMO'] = df['MAXIMO'].astype(int)

    # Filtrar produtos sem alteração (onde tanto o novo min quanto o novo max são iguais aos originais)
    sem_mudanca = (df['MINIMO'] == df['QUANTIDADE_ESTOQUE_MINIMO']) & (df['MAXIMO'] == df['QUANTIDADE_ESTOQUE_MAXIMO'])
    df = df[~sem_mudanca].copy()
    print(f"Itens sem alteração relevante expurgados. Itens com alteração: {len(df)}")
    
    # 5. Input Terminal para opções de relatório/exportação
    print("\n" + "="*50)
    print("           OPÇÕES DE RELATÓRIO / EXPORTAÇÃO")
    print("="*50)
    print("[1] - Gerar APENAS sugestões para AUMENTAR")
    print("      (Filtra os casos onde o Novo Mínimo Calculado é maior que o Atual vigente no sistema)")
    print("\n[2] - Gerar TOTAL")
    print("      (Exporta a base total, englobando altas e baixas com alteração relevante)")
    print("\n[3] - Gerar APENAS sugestões para DIMINUIR")
    print("      (Filtra os casos onde o Novo Mínimo Calculado é menor que o Atual vigente no sistema)")
    print("\n[4] - Gerar APENAS AUMENTOS e REDUÇÕES (Os dois extremos)")
    print("      (Filtra os casos onde há alteração no Mínimo, ignorando itens onde apenas o Máximo mudou)")
    print("="*50)
    
    while True:
        opcao = input("-> Digite a opção escolhida (1, 2, 3 ou 4): ").strip()
        if opcao in ['1', '2', '3', '4']:
            break
        print("x Opção inválida. Digite 1, 2, 3 ou 4.")

    print("\n" + "="*50)
    print("           FILTRO POR RANKING ABC")
    print("="*50)
    print("[A] - Apenas Ranking A (A+ / A-)")
    print("[B] - Apenas Ranking B (B+ / B-)")
    print("[C] - Apenas Ranking C (C+ / C-)")
    print("[T] - Todos os Rankings (A, B e C)")
    print("="*50)

    while True:
        filtro_rank = input("-> Deseja filtrar por qual Ranking? (A, B, C ou T=Todos): ").strip().upper()
        if filtro_rank in ['A', 'B', 'C', 'T']:
            break
        print("x Opção inválida. Digite A, B, C ou T.")
        
    if opcao == '1':
        print("\n=> Filtrando exclusivamente os produtos apontando para AUMENTO...")
        df_resultado = df[df['MINIMO'] > df['QUANTIDADE_ESTOQUE_MINIMO']].copy()
    elif opcao == '3':
        print("\n=> Filtrando exclusivamente os produtos apontando para REDUÇÃO...")
        df_resultado = df[df['MINIMO'] < df['QUANTIDADE_ESTOQUE_MINIMO']].copy()
    elif opcao == '4':
        print("\n=> Filtrando exclusivamente os produtos com apontamento de AUMENTO ou REDUÇÃO...")
        df_resultado = df[df['MINIMO'] != df['QUANTIDADE_ESTOQUE_MINIMO']].copy()
    else:
        print("\n=> Exportando todos os produtos com alteração relevante...")
        df_resultado = df.copy()

    print(f"Total de linhas prontas para exportação: {len(df_resultado)}")
    
    # 6. Refaz o filtro de ativos para garantir que só exporta produtos ativos
    if 'ATIVO_COMPRA' in df_resultado.columns:
        antes = len(df_resultado)
        df_resultado = df_resultado[df_resultado['ATIVO_COMPRA'] == 'A'].copy()
        depois = len(df_resultado)
        print(f"Filtro final de ativos: de {antes} para {depois} linhas ativas exportadas.")
    else:
        print("[AVISO] Coluna 'ATIVO_COMPRA' não encontrada no resultado. Exportando todos os itens!")

    # Adiciona coluna 'Status' e prepara colunas para exportação
    colunas_finais = [
        'CODIGO_PRODUTO', 'DESCRICAO_PRODUTO', 'COMPRADOR', 'EMBL_TRANSFERENCIA',
        'CODIGO_EMPRESA', 'QUANTIDADE_DISPONIVEL', 'VENDA_MEDIA', 'DIAS_ESTOQUE',
        'MINIMO', 'MAXIMO', 'DIAS_RELATORIO_VENDA',
        'QUANTIDADE_ESTOQUE_MINIMO', 'QUANTIDADE_ESTOQUE_MAXIMO',
        'MINIMO_PONTO_EXTRA', 'MAXIMO_PONTO_EXTRA',
        'REGRA_MINIMO', 'REGRA_MAXIMO', 'CAPACIDADE_GONDOLA_SUG',
        'FORMA_ABASTECIMENTO'
    ]
    cols_existentes = [c for c in colunas_finais if c in df_resultado.columns]
    df_export = df_resultado[cols_existentes].copy()
    
    # Converter EMBL_TRANSFERENCIA para numérico e inteiro na exportação
    if 'EMBL_TRANSFERENCIA' in df_export.columns and 'EMBL_TRANSFERENCIA_NUM' in df_resultado.columns:
        df_export['EMBL_TRANSFERENCIA'] = df_resultado['EMBL_TRANSFERENCIA_NUM'].astype(int)
    
    if 'STATUS_COMPRA' in df.columns:
        if 'CODIGO_PRODUTO' in df_export.columns and 'CODIGO_EMPRESA' in df_export.columns:
            df_export = df_export.merge(
                df[['CODIGO_PRODUTO', 'CODIGO_EMPRESA', 'STATUS_COMPRA']],
                on=['CODIGO_PRODUTO', 'CODIGO_EMPRESA'],
                how='left',
                suffixes=('', '_orig')
            )
            df_export['Status'] = df_export['STATUS_COMPRA']
            df_export = df_export.drop(columns=[c for c in df_export.columns if c.startswith('STATUS_COMPRA') and c != 'Status'])
        else:
            df_export['Status'] = df['STATUS_COMPRA']
    else:
        df_export['Status'] = 'DESCONHECIDO'

    # Renomear colunas para conformidade com o robô de min/max (EMPRESA e capacidade_gondola)
    df_export = df_export.rename(columns={
        'CAPACIDADE_GONDOLA_SUG': 'capacidade_gondola',
        'CODIGO_EMPRESA': 'EMPRESA'
    })
        
    # Reordenar colunas para garantir posicionamento padrão
    cols_base = [c for c in df_export.columns if c not in ['capacidade_gondola', 'FORMA_ABASTECIMENTO']]
    cols_order = cols_base + ['capacidade_gondola']
    if 'FORMA_ABASTECIMENTO' in df_export.columns:
        cols_order.append('FORMA_ABASTECIMENTO')
    df_export = df_export[[c for c in cols_order if c in df_export.columns]]

    # Unificar com os itens que apresentam divergência de embalagem na base original
    print("\n[UNIFICAÇÃO] Verificando e anexando itens com divergência de embalagem da base original ao resultado final...")
    df_div_emb = obter_itens_diferenca_embalagem(df_original, dias_relatorio)
    if not df_div_emb.empty:
        antes_unif = len(df_export)
        # Garante a conformidade de tipos e colunas antes de unificar
        df_export['CODIGO_PRODUTO'] = pd.to_numeric(df_export['CODIGO_PRODUTO'], errors='coerce').fillna(-1).astype(int)
        df_export['EMPRESA'] = pd.to_numeric(df_export['EMPRESA'], errors='coerce').fillna(-1).astype(int)
        
        # Se o resultado exportado só contém itens ativos, garantimos que a adição também seja somente de itens ativos
        if 'Status' in df_export.columns and not df_div_emb.empty:
            df_div_emb = df_div_emb[df_div_emb['Status'].isin(['A', 'ATIVO'])].copy()
            
        cols_comuns = [c for c in cols_order if c in df_div_emb.columns]
        df_unificado = pd.concat([df_export, df_div_emb[cols_comuns]], ignore_index=True)
        
        # Remove duplicidades mantendo a projeção do cálculo principal onde já existia (keep='first')
        df_export = df_unificado.drop_duplicates(subset=['CODIGO_PRODUTO', 'EMPRESA'], keep='first').copy()
        df_export = df_export[[c for c in cols_order if c in df_export.columns]]
        adicionados = len(df_export) - antes_unif
        print(f"=> {adicionados} novos itens exclusivos com divergência de embalagem foram adicionados à planilha unificada.")
        print(f"=> Sem duplicidade (itens que já possuíam projeção no cálculo mantiveram a recomendação principal). Total unificado: {len(df_export)} itens.")
    else:
        print("=> Nenhum item com divergência de embalagem pendente encontrado na base.")

    # Adiciona a coluna RANK utilizando os dados nativos do abase.parquet (df_original / df_resultado)
    if 'CODIGO_PRODUTO' in df_export.columns:
        rank_lookup = {}
        for df_fonte in [df_original, df_resultado]:
            if 'RANK' in df_fonte.columns and 'CODIGO_PRODUTO' in df_fonte.columns:
                rank_prod_map = (
                    df_fonte[['CODIGO_PRODUTO', 'RANK']]
                    .dropna(subset=['CODIGO_PRODUTO'])
                    .assign(
                        CODIGO_PRODUTO=lambda x: pd.to_numeric(x['CODIGO_PRODUTO'], errors='coerce').fillna(-1).astype(int),
                        RANK=lambda x: x['RANK'].astype(str).str.strip().str.upper()
                    )
                )
                rank_prod_map = rank_prod_map[rank_prod_map['RANK'].isin(['A+', 'A-', 'B+', 'B-', 'C+', 'C-', 'A', 'B', 'C'])].drop_duplicates(subset=['CODIGO_PRODUTO'])
                for p_cod, r_val in zip(rank_prod_map['CODIGO_PRODUTO'], rank_prod_map['RANK']):
                    if p_cod > 0:
                        rank_lookup[p_cod] = r_val
        df_export['RANK'] = (
            pd.to_numeric(df_export['CODIGO_PRODUTO'], errors='coerce')
            .fillna(-1)
            .astype(int)
            .map(rank_lookup)
            .fillna('C-')
        )
        # Posiciona RANK logo após DESCRICAO_PRODUTO (ou ao final se DESCRICAO_PRODUTO não existir)
        cols_atuais = [c for c in df_export.columns if c != 'RANK']
        if 'DESCRICAO_PRODUTO' in cols_atuais:
            idx_desc = cols_atuais.index('DESCRICAO_PRODUTO') + 1
            cols_atuais.insert(idx_desc, 'RANK')
        else:
            cols_atuais.append('RANK')
        df_export = df_export[cols_atuais]

        # Aplica o filtro final por Ranking ABC (A, B, C ou T=Todos)
        if filtro_rank in ['A', 'B', 'C']:
            antes_rank = len(df_export)
            df_export = df_export[
                df_export['RANK'].astype(str).str.strip().str.upper().str.startswith(filtro_rank)
            ].copy()
            print(f"=> Filtro de Ranking '{filtro_rank}' aplicado: de {antes_rank} para {len(df_export)} linhas.")
        else:
            print("=> Filtro de Ranking: Todos (A, B e C) mantidos.")
        
    # Adiciona última coluna com percentual de crescimento/redução do mínimo anterior para o novo mínimo
    if 'MINIMO' in df_export.columns and 'QUANTIDADE_ESTOQUE_MINIMO' in df_export.columns:
        min_novo_num = pd.to_numeric(df_export['MINIMO'], errors='coerce')
        min_ant_num = pd.to_numeric(df_export['QUANTIDADE_ESTOQUE_MINIMO'], errors='coerce')
        perc_var = pd.Series(float('nan'), index=df_export.index, dtype='float64')
        mask_pos = min_ant_num > 0
        perc_var.loc[mask_pos] = (min_novo_num.loc[mask_pos] - min_ant_num.loc[mask_pos]) / min_ant_num.loc[mask_pos]
        mask_zero_zero = (min_ant_num == 0) & (min_novo_num == 0)
        perc_var.loc[mask_zero_zero] = 0.0
        df_export['PERC_VARIACAO_MINIMO'] = perc_var

    # Ordena pelo código do produto e depois pela empresa
    if 'CODIGO_PRODUTO' in df_export.columns and 'EMPRESA' in df_export.columns:
        df_export = df_export.sort_values(by=['CODIGO_PRODUTO', 'EMPRESA'], ascending=[True, True])
    
    def _exportar_excel_formatado(df_dados, caminho_arquivo):
        with pd.ExcelWriter(caminho_arquivo, engine='openpyxl') as writer:
            df_dados.to_excel(writer, index=False, sheet_name='Sheet1')
            ws = writer.sheets['Sheet1']
            ws.freeze_panes = 'A2'
            if ws.max_row >= 1 and ws.max_column >= 1:
                ws.auto_filter.ref = ws.dimensions
            if 'PERC_VARIACAO_MINIMO' in df_dados.columns:
                col_idx = list(df_dados.columns).index('PERC_VARIACAO_MINIMO') + 1
                for row_idx in range(2, ws.max_row + 1):
                    cell = ws.cell(row=row_idx, column=col_idx)
                    if cell.value is not None:
                        cell.number_format = '0.00%'

    print("Exportando os resultados para 'ajustepp.xlsx'...")
    arquivo_saida = Path('ajustepp.xlsx')

    try:
        _exportar_excel_formatado(df_export, arquivo_saida)
    except PermissionError:
        arquivo_saida = Path(
            f"resultado_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )
        print(
            "Aviso: 'ajustepp.xlsx' está em uso. "
            f"Exportando em '{arquivo_saida.name}'."
        )
        _exportar_excel_formatado(df_export, arquivo_saida)
    
    print("\n[SUCESSO] Trabalho finalizado com sucesso!")
    # Mover ajustepp.xlsx para a pasta bd_entrada, dentro da pasta GAM
    pasta_destino = Path(__file__).parent.parent / 'GAM' / 'bd_entrada'
    if not pasta_destino.exists():
        pasta_destino.mkdir(parents=True)
    destino_final = pasta_destino / arquivo_saida.name
    try:
        if destino_final.exists():
            destino_final.unlink()
        arquivo_saida.rename(destino_final)
        print(f"Arquivo '{arquivo_saida.name}' movido para '{destino_final}'.")
    except Exception as e:
        print(f"Erro ao mover arquivo para destino final: {e}")
        print(f"O arquivo permanece em '{arquivo_saida}'.")

if __name__ == "__main__":
    os.system('cls')
    print("\n" + "="*50)
    print("       GERENCIADOR DE ESTOQUE MÍNIMO E MÁXIMO")
    print("="*50)
    print("Executando cálculo completo (Cálculos + Exportação)...")
    processar_calculos()
