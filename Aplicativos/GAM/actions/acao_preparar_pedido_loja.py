import os
import re
import pandas as pd
import math
import subprocess
from pathlib import Path
from actions.base_action import BaseAction


def _resolver_arquivo_entrada(base_dir: Path) -> Path:
    candidatos = [
        base_dir / 'bd_entrada' / 'pedidos_aprovados.xlsx',
        base_dir / 'bd_entrada' / 'pedido.xlsx',
        base_dir / 'bd_entrada' / 'pedidos.xlsx',
    ]
    for caminho in candidatos:
        if caminho.exists():
            return caminho
    return candidatos[0]


class AcaoPrepararDados(BaseAction):
    @staticmethod
    def _parse_numeric_value(value, default=0.0):
        if pd.isna(value):
            return default

        if isinstance(value, (int, float)):
            return float(value)

        text = str(value).strip()
        if not text or text.lower() in {'nan', 'none'}:
            return default

        text = text.replace(' ', '')
        negative = text.startswith('-')
        if negative:
            text = text[1:]

        if ',' in text and '.' in text:
            if text.rfind(',') > text.rfind('.'):
                text = text.replace('.', '').replace(',', '.')
            else:
                text = text.replace(',', '')
        elif ',' in text:
            text = text.replace(',', '.')
        elif text.count('.') > 1:
            integer_part, decimal_part = text.rsplit('.', 1)
            text = integer_part.replace('.', '') + '.' + decimal_part

        try:
            number = float(text)
        except ValueError:
            return default

        return -number if negative else number

    @classmethod
    def _parse_numeric_series(cls, series, default=0.0):
        if pd.api.types.is_numeric_dtype(series):
            return series.fillna(default)
        return series.apply(
            lambda value: cls._parse_numeric_value(value, default=default)
        )

    @property
    def name(self) -> str:
        return "Preparar XLSX Pedido de Loja"
        
    @property
    def description(self) -> str:
        return "Converte e formata o arquivo 'pedidos_aprovados.xlsx' (ou 'pedido.xlsx') em 'bd_saida/digitar.xlsx'."
        
    def execute(self, update_callback=None, stop_event=None, pause_event=None):
        base_dir = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        input_file = _resolver_arquivo_entrada(base_dir)
        output_file = base_dir / 'bd_saida' / 'digitar.xlsx'
        
        if update_callback:
            update_callback({'status': 'Preparando dados...', 'log': f"Lendo {input_file.name}..."})

        if stop_event and stop_event.is_set(): return

        try:
            # Lê o Excel original
            df_excel = pd.read_excel(input_file)
            
            if pause_event and pause_event.is_set():
                if update_callback: update_callback({'status': 'PAUSADO'})
                while pause_event.is_set():
                    if stop_event and stop_event.is_set(): return
                    import time
                    time.sleep(0.5)
                if update_callback: update_callback({'status': 'Preparando dados...'})

            # Limpar espaços no nome das colunas
            df_excel.columns = [str(col).strip() for col in df_excel.columns]

            # Mapeamento robusto por substring
            col_loja = None
            col_cod = None
            col_desc = None
            col_emb = None
            col_pedir = None
            col_status = None

            for col in df_excel.columns:
                col_lower = col.lower()
                if 'loja' in col_lower and not col_loja:
                    col_loja = col
                elif 'consinco' in col_lower and not col_cod:
                    col_cod = col
                elif 'desc' in col_lower and not col_desc:
                    col_desc = col
                elif 'emb' in col_lower and not col_emb:
                    col_emb = col
                elif ('quantidade' in col_lower or 'total' in col_lower or 'pedir' in col_lower or 'cx' in col_lower) and not col_pedir:
                    col_pedir = col
                elif 'status' in col_lower and not col_status:
                    col_status = col

            # Fallback secundário se não achou código por consinco
            if not col_cod:
                for col in df_excel.columns:
                    col_lower = col.lower()
                    if 'codigo' in col_lower or 'código' in col_lower or 'cód' in col_lower or 'cod' in col_lower or 'prod' in col_lower:
                        col_cod = col
                        break

            # Validar colunas essenciais
            if not col_loja:
                raise ValueError("Coluna de Loja ('Lojas de Destino' ou 'Loja') não encontrada na planilha.")
            if not col_cod:
                raise ValueError("Coluna de Código de Produto ('Cód. Produto' ou 'Consinco') não encontrada na planilha.")
            if not col_pedir:
                raise ValueError("Coluna de quantidade ('Quantidade (CX)' ou 'Total CX') não encontrada na planilha.")

            # Se houver coluna Status, mantém apenas aprovados (ou vazios)
            if col_status:
                status_str = df_excel[col_status].astype(str).str.strip().str.lower()
                df_excel = df_excel[status_str.str.contains('aprovad', na=False) | status_str.isin({'', 'nan', 'none'})].copy()

            # Expandir linhas caso 'Lojas de Destino' venha no formato '004: 10cx' (ou múltiplas lojas separadas)
            registros = []
            padrao_loja_qtd = re.compile(r'(\d+)\s*:\s*([\d.,]+)\s*cx', re.IGNORECASE)
            for _, row in df_excel.iterrows():
                cod_prod = int(round(self._parse_numeric_value(row[col_cod], default=0)))
                desc_prod = '' if not col_desc or pd.isna(row[col_desc]) else str(row[col_desc]).strip()
                emb_val = self._parse_numeric_value(row[col_emb], default=1) if col_emb else 1.0
                if emb_val == 0:
                    emb_val = 1.0
                qtd_padrao = self._parse_numeric_value(row[col_pedir], default=0)

                loja_raw = '' if pd.isna(row[col_loja]) else str(row[col_loja]).strip()
                matches = padrao_loja_qtd.findall(loja_raw)
                if matches:
                    for loja_str, qtd_str in matches:
                        loja_num = int(self._parse_numeric_value(loja_str, default=0))
                        qtd_num = self._parse_numeric_value(qtd_str, default=qtd_padrao)
                        registros.append({
                            'CODIGO_EMPRESA': loja_num,
                            'CODIGO_PRODUTO': cod_prod,
                            'DESCRICAO': desc_prod,
                            'Pedir': qtd_num if qtd_num > 0 else qtd_padrao,
                            'EMBL_TRANSFERENCIA': emb_val,
                            'EMBL_COMPRA': emb_val,
                        })
                else:
                    match_loja = re.search(r'\d+', loja_raw)
                    loja_num = int(match_loja.group()) if match_loja else int(round(self._parse_numeric_value(loja_raw, default=0)))
                    registros.append({
                        'CODIGO_EMPRESA': loja_num,
                        'CODIGO_PRODUTO': cod_prod,
                        'DESCRICAO': desc_prod,
                        'Pedir': qtd_padrao,
                        'EMBL_TRANSFERENCIA': emb_val,
                        'EMBL_COMPRA': emb_val,
                    })

            df_final = pd.DataFrame(registros)
            
            # Arredondar customizado para Pedir
            def arredondar_customizado(valor):
                if pd.isna(valor):
                    return 0
                if valor <= 0:
                    return 0
                return int(math.ceil(valor))
            
            df_final['Pedir'] = df_final['Pedir'].apply(arredondar_customizado)

            # Tenta carregar abase.parquet para obter informações extras e o estoque da loja 15 (CD)
            parquet_path = Path('c:/Users/usr/Downloads/Equipes_Agentes/Aplicativos/import_querys/abase.parquet')
            estoque_loja15 = {}
            df_pq = None
            if parquet_path.exists():
                try:
                    df_pq = pd.read_parquet(parquet_path)
                    df_15 = df_pq[df_pq['CODIGO_EMPRESA'] == 15]
                    for _, row in df_15.iterrows():
                        prod = row['CODIGO_PRODUTO']
                        est = row['QUANTIDADE_DISPONIVEL']
                        try:
                            est_val = float(est) if not pd.isna(est) else 0.0
                        except:
                            est_val = 0.0
                        estoque_loja15[int(float(prod))] = est_val if est_val > 0 else 0.0
                except Exception as e:
                    if update_callback:
                        update_callback({'log': f"Aviso: erro ao ler abase.parquet: {e}"})

            # Adicionar Estq_CD_cx
            def calcular_estq_cd(row):
                prod = int(row['CODIGO_PRODUTO'])
                emb = row['EMBL_TRANSFERENCIA']
                if prod in estoque_loja15:
                    return round(estoque_loja15[prod] / emb, 2)
                # se não achar no CD, colocar um valor alto para não filtrar por padrão
                return 999999.0

            df_final['Estq_CD_cx'] = df_final.apply(calcular_estq_cd, axis=1)

            # Trazer outras colunas de abase.parquet se possível por mesclagem
            # Colunas originais em abase.parquet: 
            # DEPARTAMENTO, COMPRADOR, STATUS_COMPRA, QUANTIDADE_DISPONIVEL, QTD_PEND_PEDCOMPRA, QTD_VENDIDA, QUANTIDADE_ESTOQUE_MINIMO, QUANTIDADE_ESTOQUE_MAXIMO, DATA_CADASTRO_PRODUTO
            colunas_extras = [
                'DEPARTAMENTO', 'COMPRADOR', 'STATUS_COMPRA', 'QUANTIDADE_DISPONIVEL', 
                'QTD_PEND_PEDCOMPRA', 'QTD_PEND_PEDTRANSF', 'QTD_VENDIDA', 'QUANTIDADE_ESTOQUE_MINIMO', 
                'QUANTIDADE_ESTOQUE_MAXIMO', 'DATA_CADASTRO_PRODUTO'
            ]

            if df_pq is not None:
                try:
                    # Limpar chaves da parquet
                    df_pq_clean = df_pq.copy()
                    if 'QTD_VENDIDA' not in df_pq_clean.columns and 'QTD_VENDIDA_PERIODO' in df_pq_clean.columns:
                        df_pq_clean['QTD_VENDIDA'] = df_pq_clean['QTD_VENDIDA_PERIODO']
                    df_pq_clean['CODIGO_EMPRESA'] = self._parse_numeric_series(df_pq_clean['CODIGO_EMPRESA'], default=0).round(0).astype(int)
                    df_pq_clean['CODIGO_PRODUTO'] = self._parse_numeric_series(df_pq_clean['CODIGO_PRODUTO'], default=0).round(0).astype(int)
                    
                    # Remover duplicatas para evitar explosão de linhas
                    df_pq_clean = df_pq_clean.drop_duplicates(subset=['CODIGO_EMPRESA', 'CODIGO_PRODUTO'])

                    # Fazer merge
                    df_merged = pd.merge(
                        df_final, 
                        df_pq_clean[['CODIGO_EMPRESA', 'CODIGO_PRODUTO'] + [col for col in colunas_extras if col in df_pq_clean.columns]], 
                        on=['CODIGO_EMPRESA', 'CODIGO_PRODUTO'], 
                        how='left'
                    )
                    df_final = df_merged
                except Exception as e:
                    if update_callback:
                        update_callback({'log': f"Aviso: erro ao mesclar com abase.parquet: {e}"})

            # Garantir a existência de todas as colunas
            for col in colunas_extras:
                if col not in df_final.columns:
                    df_final[col] = ''

            # Garantir CODIGO_EMPRESA como inteiro puro (1 a 18, sem "Loja 00"/"Loja 0" ou zeros à esquerda)
            df_final['CODIGO_EMPRESA'] = self._parse_numeric_series(df_final['CODIGO_EMPRESA'], default=0).round(0).astype(int)

            # Filtrar somente registros onde Pedir > 0, loja entre 1 e 18, e a Loja não seja 15 (CD)
            df_final = df_final[
                (df_final['Pedir'] > 0) &
                (df_final['CODIGO_EMPRESA'] >= 1) &
                (df_final['CODIGO_EMPRESA'] <= 18) &
                (df_final['CODIGO_EMPRESA'] != 15)
            ].copy()

            # Ordenar por Empresa e Código Produto
            df_final = df_final.sort_values(by=['CODIGO_EMPRESA', 'CODIGO_PRODUTO'])

            # Garantir a ordem exata das colunas sem duplicidades
            df_final['Código Empresa'] = df_final['CODIGO_EMPRESA']
            df_final['Código Produto'] = df_final['CODIGO_PRODUTO']
            df_final['Descrição'] = df_final['DESCRICAO']

            ordem_colunas = [
                'Código Empresa', 'Código Produto', 'Descrição', 'Pedir',
                'DEPARTAMENTO', 'COMPRADOR', 'STATUS_COMPRA', 'EMBL_COMPRA', 'EMBL_TRANSFERENCIA', 
                'QUANTIDADE_DISPONIVEL', 'QTD_PEND_PEDCOMPRA', 'QTD_PEND_PEDTRANSF', 'QTD_VENDIDA', 
                'QUANTIDADE_ESTOQUE_MINIMO', 'QUANTIDADE_ESTOQUE_MAXIMO', 
                'DATA_CADASTRO_PRODUTO', 'Estq_CD_cx'
            ]
            
            # Reordenar garantindo todas as colunas
            df_final = df_final.reindex(columns=ordem_colunas)

            if stop_event and stop_event.is_set(): return

            # Garantir pasta bd_saida e salvar em bd_saida/digitar.xlsx
            output_file.parent.mkdir(parents=True, exist_ok=True)
            df_final.to_excel(output_file, index=False)
            
            msg = f"Arquivo '{output_file}' gerado com sucesso com {len(df_final)} linhas!"
            if update_callback:
                update_callback({'status': 'Concluído', 'finished': True, 'log': msg})

            # Executa o filtro de estoque de CD (estq_cd_maior_q_.py), se existir
            filtro_path = base_dir / 'bd_saida' / 'estq_cd_maior_q_.py'
            if filtro_path.exists():
                try:
                    subprocess.run(['python', str(filtro_path)], cwd=str(base_dir / 'bd_saida'), check=True)
                    if update_callback:
                        update_callback({'log': 'Filtro estq_cd_maior_q_.py executado com sucesso.'})
                except Exception as e:
                    if update_callback:
                        update_callback({'log': f"Aviso: erro ao rodar filtro final: {e}"})

        except FileNotFoundError:
            if update_callback:
                update_callback({'error': f"Nenhum arquivo de entrada encontrado em 'bd_entrada' (esperado: {input_file.name})."})
        except Exception as e:
            if update_callback:
                update_callback({'error': f"Erro inesperado ao converter planilha: {str(e)}"})

    def has_calibration(self) -> bool:
        return False
        
    def calibrate(self, parent_window):
        pass

def get_action():
    return AcaoPrepararDados()
