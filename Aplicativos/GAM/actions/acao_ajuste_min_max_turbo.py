import os
import json
import time
import pandas as pd
import threading
import tkinter as tk
from tkinter import messagebox
from pynput import mouse
import pyautogui
import cv2
import numpy as np
import ctypes
import re
from actions.base_action import BaseAction
from core.popup_consinco_helper import PopupConsincoHelper



class MinMaxCalibrationWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Calibração - Ajuste Min/Max")
        self.geometry("400x350")
        self.resizable(False, False)
        
        self.coords_file = BaseAction.get_coords_path('coords_ajuste_min_max.json')
        # Coordinates needed for the min/max adjustment action
        self.coords = {"aba_local": None, "minimo_loja_2": None}
        self.load_existing_coords()
        
        tk.Label(self, text="Calibração do Ajuste Min/Max", font=("Segoe UI", 12, "bold")).pack(pady=10)
        tk.Label(self, text="Clique nos botões abaixo para definir as posições na tela.", wraplength=380).pack(pady=5)
        
        # Aba Local
        self.btn_aba_local = tk.Button(self, text="1. Aba Local", command=lambda: self.start_capture("aba_local"), width=30)
        self.btn_aba_local.pack(pady=5)
        self.lbl_aba_local = tk.Label(self, text="Não definido", fg="red")
        self.lbl_aba_local.pack()
        

        # Mínimo Loja 2 (primeiro mapeamento)
        self.btn_minimo_loja_2 = tk.Button(self, text="2. Mínimo Loja 2", command=lambda: self.start_capture("minimo_loja_2"), width=30)
        self.btn_minimo_loja_2.pack(pady=5)
        self.lbl_minimo_loja_2 = tk.Label(self, text="Não definido", fg="red")
        self.lbl_minimo_loja_2.pack()



        # Botão Salvar e Fechar (deve ser criado apenas aqui)
        self.btn_save = tk.Button(self, text="Salvar e Fechar", command=self.save_coords, state="disabled", bg="#4CAF50", fg="white")
        self.btn_save.pack(pady=15, fill='x', padx=20)
        self.update_initial_view()



    def load_existing_coords(self):
        if os.path.exists(self.coords_file):
            try:
                with open(self.coords_file, 'r') as f:
                    saved = json.load(f)
                    for k in self.coords.keys():
                        if k in saved:
                            self.coords[k] = saved[k]
            except Exception:
                pass

    def update_initial_view(self):
        for key, lbl in [("aba_local", self.lbl_aba_local), ("minimo_loja_2", self.lbl_minimo_loja_2)]:
            if self.coords.get(key):
                x, y = self.coords[key]
                lbl.config(text=f"Salvo: {x}, {y}", fg="green")
        if all(self.coords.values()):
            self.btn_save.config(state="normal")

    def start_capture(self, key):
        btns = {"aba_local": self.btn_aba_local, "minimo_loja_2": self.btn_minimo_loja_2}
        btn = btns[key]
        btn.config(text="Aponte e CLIQUE", state="disabled")
        threading.Thread(target=self.capture_thread, args=(key, btn, btn.cget("text")), daemon=True).start()

    def capture_thread(self, key, btn, orig_text):
        click_x, click_y = 0, 0
        def on_click(x, y, button, pressed):
            nonlocal click_x, click_y
            if pressed and button == mouse.Button.left:
                click_x, click_y = int(x), int(y)
                return False
                
        with mouse.Listener(on_click=on_click) as listener:
            listener.join()
            
        self.coords[key] = [click_x, click_y]
        self.after(0, lambda: self.update_ui_after_capture(key, click_x, click_y, btn, orig_text))

    def update_ui_after_capture(self, key, x, y, btn, orig_text):
        labels = {"aba_local": ("1. Aba Local", self.lbl_aba_local), 
              "minimo_loja_2": ("2. Mínimo Loja 2", self.lbl_minimo_loja_2)}
        original_title, lbl = labels[key]
        btn.config(text=original_title, state="normal")
        lbl.config(text=f"Capturado: {x}, {y}", fg="green")
        if all(self.coords.values()):
            self.btn_save.config(state="normal")

    def save_coords(self):
        with open(self.coords_file, 'w') as f:
            json.dump(self.coords, f)
        messagebox.showinfo("Sucesso", "Coordenadas salvas com sucesso!")
        self.destroy()


class AcaoAjusteMinMaxTurbo(BaseAction):
    @property
    def name(self) -> str:
        return "Ajuste de Min/Max Turbo"
        
    @property
    def description(self) -> str:
        return "Ajusta os valores Mínimo e Máximo por loja com digitação rápida (modo supervisionado) baseado na planilha ajustepp.xlsx."

    def execute(self, update_callback=None, stop_event=None, pause_event=None):
        # Ajustes de desempenho da etapa de leitura/edicao de campos (Modo Turbo).
        SLEEP_CAMPO = 0.01
        SLEEP_TAB = 0.015
        SLEEP_NAVEGACAO = 0.02
        INTERVAL_DIGITACAO = 0.01
        pause_original = pyautogui.PAUSE
        pyautogui.PAUSE = 0.01
        try:
            self._execute_turbo(
                SLEEP_CAMPO=SLEEP_CAMPO,
                SLEEP_TAB=SLEEP_TAB,
                SLEEP_NAVEGACAO=SLEEP_NAVEGACAO,
                INTERVAL_DIGITACAO=INTERVAL_DIGITACAO,
                update_callback=update_callback,
                stop_event=stop_event,
                pause_event=pause_event,
            )
        finally:
            pyautogui.PAUSE = pause_original

    def _execute_turbo(self, SLEEP_CAMPO, SLEEP_TAB, SLEEP_NAVEGACAO, INTERVAL_DIGITACAO, update_callback=None, stop_event=None, pause_event=None):

        if update_callback:
            update_callback({'status': 'Iniciando', 'log': 'Lendo arquivo de dados...'})

        # File reading
        file_path = 'bd_entrada/ajustepp.xlsx'
        coords_file = BaseAction.get_coords_path('coords_ajuste_min_max.json')

        if not os.path.exists(file_path):
            if update_callback:
                update_callback({'error': f'Arquivo {file_path} não encontrado.'})
            return
            
        if not os.path.exists(coords_file):
            if update_callback:
                update_callback({'error': 'Coordenadas não calibradas.'})
            return

        with open(coords_file, 'r') as f:
            coords = json.load(f)

        try:
            # Forçando releitura do disco sem cache do sistema/pandas:
            with open(file_path, 'rb') as f:
                df = pd.read_excel(f, engine='openpyxl')
            
            # Normalização de nomes de colunas
            df.columns = [str(c).strip() for c in df.columns]
            col_map = {str(c).strip().upper(): c for c in df.columns}
            
            col_empresa = col_map.get('EMPRESA', 'EMPRESA')
            col_prod = col_map.get('CODIGO_PRODUTO', col_map.get('SEQPRODUTO', 'CODIGO_PRODUTO'))
            col_desc = col_map.get('DESCRICAO_PRODUTO', col_map.get('DESCRICAO', 'DESCRICAO_PRODUTO'))
            
            # Expansão de empresas separadas por vírgula (ex: "2,3,6,11,12" -> várias linhas)
            df[col_empresa] = df[col_empresa].astype(str).str.split(',')
            df = df.explode(col_empresa)
            
            # Conversão e limpeza de tipos numéricos
            df[col_empresa] = pd.to_numeric(df[col_empresa].str.strip(), errors='coerce')
            df[col_prod] = pd.to_numeric(df[col_prod], errors='coerce')
            df = df.dropna(subset=[col_prod, col_empresa])
            df[col_empresa] = df[col_empresa].astype(int)
            df[col_prod] = df[col_prod].astype(int)
            
            # Renomear para colunas canônicas para consistência
            df = df.rename(columns={col_empresa: 'EMPRESA', col_prod: 'CODIGO_PRODUTO'})
            if col_desc in df.columns and col_desc != 'DESCRICAO_PRODUTO':
                df = df.rename(columns={col_desc: 'DESCRICAO_PRODUTO'})
            
            # Remove duplicidades caso a mesma loja e produto apareçam em linhas repetidas
            df = df.drop_duplicates(subset=['CODIGO_PRODUTO', 'EMPRESA'], keep='last')
            
            # Ordenando de forma crescente
            df = df.sort_values(by=['CODIGO_PRODUTO', 'EMPRESA'], ascending=[True, True])
            
            produtos_agrupados = df.groupby('CODIGO_PRODUTO')
            total_produtos = len(produtos_agrupados)
            
            if update_callback:
                update_callback({'log': f'Encontrados {total_produtos} produtos para ajustar.'})
                
        except Exception as e:
            if update_callback:
                update_callback({'error': f'Erro ao ler planilha: {str(e)}'})
            return

        # Pausa inicial
        if update_callback:
            update_callback({'log': 'Aguardando 5 segundos para você trocar para a tela do sistema...'})
        time.sleep(5)

        count = 0

        # Precarrega os templates do popup uma unica vez para reduzir custo por item.
        imagens_para_procurar = [
            'captura_tela/aviso_icone.png',
            'captura_tela/aviso_crop_nativo.png',
            'captura_tela/popup_consinco.png',
            'captura_tela/popup_consinco_icone_perfect.png',
            'captura_tela/popup_consinco_icone_clean.png',
            'captura_tela/popup_consinco_icone.png',
            'captura_tela/popup_consinco_icone_super_clean.png',
            'captura_tela/aviso.png'
        ]
        templates_cv2 = []
        for img_path in imagens_para_procurar:
            if os.path.exists(img_path):
                template = cv2.imread(img_path)
                if template is not None:
                    templates_cv2.append((img_path, template))

        popup_helper = PopupConsincoHelper(
            templates_cv2=templates_cv2,
            update_callback=update_callback,
            stop_event=stop_event,
        )

        def tratar_popup_seguro(timeout_detect=0.2, contexto_log="", codigo_prod=None):
            return popup_helper.tratar_popup_seguro(
                timeout_detect=timeout_detect,
                contexto_log=contexto_log,
                codigo_prod=codigo_prod,
                auto_corrigir_inversa=False,
            )

        CF_UNICODETEXT = 13

        def ler_clipboard_texto():
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32

            if not user32.OpenClipboard(0):
                return ""

            texto = ""
            try:
                h_data = user32.GetClipboardData(CF_UNICODETEXT)
                if not h_data:
                    return ""

                ptr = kernel32.GlobalLock(h_data)
                if not ptr:
                    return ""

                try:
                    texto = ctypes.wstring_at(ptr)
                finally:
                    kernel32.GlobalUnlock(h_data)
            except Exception:
                texto = ""
            finally:
                user32.CloseClipboard()

            return texto.strip()

        def normalizar_numero_campo(valor_texto):
            if valor_texto is None:
                return ""

            texto = str(valor_texto).strip()
            if texto == "":
                return ""

            # Aceita formatos comuns da tela: 12, 12,00, 1.234,00 etc.
            texto = texto.replace(" ", "")
            texto = texto.replace(".", "")
            texto = texto.replace(",", ".")

            try:
                numero = float(texto)
                if numero.is_integer():
                    return int(numero)
                return int(round(numero))
            except Exception:
                encontrados = re.findall(r"\d+", texto)
                if encontrados:
                    return int(encontrados[0])
                return ""

        def buscar_valor_coluna(dados_dict, *nomes_possiveis):
            if not isinstance(dados_dict, dict):
                return None
            for nome in nomes_possiveis:
                if nome in dados_dict:
                    return dados_dict[nome]
            mapa_upper = {str(k).strip().upper(): v for k, v in dados_dict.items()}
            for nome in nomes_possiveis:
                nome_up = str(nome).strip().upper()
                if nome_up in mapa_upper:
                    return mapa_upper[nome_up]
            return None

        def formatar_ponto_extra(val):
            if pd.isna(val) or val is None or str(val).strip() in ('', 'nan', 'None'):
                return "P.Extra: Não"
            try:
                num = float(str(val).replace(',', '.'))
                if num > 0:
                    int_num = int(num) if num.is_integer() else round(num, 2)
                    return f"P.Extra: {int_num}"
                return "P.Extra: Não"
            except Exception:
                texto = str(val).strip()
                return f"P.Extra: {texto}" if texto and texto != '0' else "P.Extra: Não"

        def formatar_gondola(val):
            if pd.isna(val) or val is None or str(val).strip() in ('', 'nan', 'None'):
                return "Cap.Gôndola: -"
            try:
                num = float(str(val).replace(',', '.'))
                if num > 0:
                    int_num = int(num) if num.is_integer() else round(num, 2)
                    return f"Cap.Gôndola: {int_num}"
                return "Cap.Gôndola: -"
            except Exception:
                texto = str(val).strip()
                return f"Cap.Gôndola: {texto}" if texto and texto != '0' else "Cap.Gôndola: -"

        def formatar_abastecimento(val):
            if pd.isna(val) or val is None or str(val).strip() in ('', 'nan', 'None'):
                return "Abast: -"
            return f"Abast: {str(val).strip()}"

        def formatar_rank(val):
            if pd.isna(val) or val is None or str(val).strip() in ('', 'nan', 'None'):
                return "Rank: -"
            return f"Rank: {str(val).strip().upper()}"

        def formatar_variacao(val, min_novo=None, min_ant=None):
            pct = None
            if not (pd.isna(val) or val is None or str(val).strip() in ('', 'nan', 'None')):
                texto = str(val).strip()
                if texto.endswith('%'):
                    try:
                        pct = float(texto[:-1].replace(',', '.'))
                    except Exception:
                        return f"Var: {texto}"
                else:
                    try:
                        pct = float(texto.replace(',', '.')) * 100.0
                    except Exception:
                        return f"Var: {texto}"
            elif min_novo not in ("", None) and min_ant not in ("", None) and not (pd.isna(min_novo) or pd.isna(min_ant)):
                try:
                    m_novo = float(str(min_novo).replace(',', '.'))
                    m_ant = float(str(min_ant).replace(',', '.'))
                    if m_ant > 0:
                        pct = ((m_novo - m_ant) / m_ant) * 100.0
                    elif m_novo > 0:
                        return "Var: Novo (+)"
                    else:
                        pct = 0.0
                except Exception:
                    return "Var: -"
            if pct is None:
                return "Var: -"
            sinal = "+" if pct > 0 else ""
            return f"Var: {sinal}{pct:.1f}%"

        def escrever_valor_campo(valor):
            pyautogui.write(str(valor), interval=INTERVAL_DIGITACAO)
            time.sleep(SLEEP_CAMPO)

        for codigo_produto, df_grupo in produtos_agrupados:
            if stop_event and stop_event.is_set():
                if update_callback:
                    update_callback({'log': 'Processo interrompido pelo usuário.'})
                return
            while pause_event and pause_event.is_set():
                time.sleep(0.5)

            count += 1
            faltam = total_produtos - count
            descricao_produto = str(df_grupo['DESCRICAO_PRODUTO'].iloc[0]) if 'DESCRICAO_PRODUTO' in df_grupo.columns else ""
            rank_produto_str = formatar_rank(df_grupo['RANK'].iloc[0] if 'RANK' in df_grupo.columns else None)
            lojas_processar = df_grupo.set_index('EMPRESA').to_dict('index')
            ultima_loja = max(lojas_processar.keys()) if lojas_processar else 1

            if update_callback:
                update_callback({
                    'status': f'Processando {count}/{total_produtos} (Faltam {faltam})',
                    'log': f'Iniciando: {int(codigo_produto)} - {descricao_produto} | {rank_produto_str} | Lojas: 1 até {ultima_loja}'
                })

            # 2. Comando "F2", limpa a tela para digitação;
            pyautogui.press('f2')
            time.sleep(0.2)
            
            # Se a limpeza abrir popup de caracteres especiais, confirmar com Sim; outros erros pausam.
            if not tratar_popup_seguro(timeout_detect=0.2, contexto_log="após F2 (limpeza)", codigo_prod=codigo_produto):
                return
            
            # 3. vai digitar o código do produto;
            pyautogui.write(str(int(codigo_produto)), interval=INTERVAL_DIGITACAO)
            time.sleep(0.1)
            
            # 4. comando "F8";
            pyautogui.press('f8')
            time.sleep(0.7) # Dar tempo para carregar a tela do produto
            
            # Se a busca carregar produto com acentuação e abrir popup, confirmar com Sim; outros erros pausam.
            if not tratar_popup_seguro(timeout_detect=0.2, contexto_log="após F8 (carregar produto)", codigo_prod=codigo_produto):
                return
            
            # 5. mapear a aba local, para isso vamos usar um clique;
            pyautogui.click(coords['aba_local'][0], coords['aba_local'][1])
            time.sleep(0.2)
            
            # 6. mapear local para um clique para focar no minimo da loja 2;
            pyautogui.click(coords['minimo_loja_2'][0], coords['minimo_loja_2'][1])
            time.sleep(0.2)
            # Acionar up para garantir o registro do campo na janela
            pyautogui.press('up')
            time.sleep(0.05)
            
            # Lógica otimizada de salto direto para as lojas alvo
            lojas_validas = []
            for k, v in lojas_processar.items():
                if not (pd.isna(v['MINIMO']) and pd.isna(v['MAXIMO'])):
                    lojas_validas.append(k)
            lojas_validas.sort()

            loja_atual = 1
            for num_loja in lojas_validas:
                # Verificando pause/stop event constantemente
                if stop_event and stop_event.is_set(): return
                while pause_event and pause_event.is_set(): time.sleep(0.5)

                saltos = num_loja - loja_atual
                if saltos > 0:
                    _pause_old = pyautogui.PAUSE
                    pyautogui.PAUSE = 0.0
                    pyautogui.press('down', presses=saltos, interval=0.01)
                    pyautogui.PAUSE = _pause_old
                    time.sleep(0.05) # Breve pausa para a tela do Consinco estabilizar após o salto rápido
                    loja_atual = num_loja

                min_val = lojas_processar[num_loja].get('MINIMO', '')
                max_val = lojas_processar[num_loja].get('MAXIMO', '')

                # Converte para inteiro preservando o 0
                min_val = int(min_val) if not pd.isna(min_val) and min_val != "" else ""
                max_val = int(max_val) if not pd.isna(max_val) and max_val != "" else ""

                dados_loja = lojas_processar[num_loja]
                val_pe = buscar_valor_coluna(dados_loja, 'MAXIMO_PONTO_EXTRA', 'MAX_PONTO_EXTRA', 'PONTO_EXTRA', 'MAXIMO_PE')
                val_gondola = buscar_valor_coluna(dados_loja, 'capacidade_gondola', 'CAPACIDADE_GONDOLA', 'CAP_GONDOLA', 'GONDOLA')
                val_abast = buscar_valor_coluna(dados_loja, 'FORMA_ABASTECIMENTO', 'forma_abastecimento', 'ABASTECIMENTO', 'FORMA_ABAST')
                val_rank = buscar_valor_coluna(dados_loja, 'RANK', 'rank')
                val_var = buscar_valor_coluna(dados_loja, 'PERC_VARIACAO_MINIMO', 'perc_variacao_minimo')
                val_min_ant = buscar_valor_coluna(dados_loja, 'QUANTIDADE_ESTOQUE_MINIMO', 'quantidade_estoque_minimo')

                pe_str = formatar_ponto_extra(val_pe)
                gondola_str = formatar_gondola(val_gondola)
                abast_str = formatar_abastecimento(val_abast)
                rank_str = formatar_rank(val_rank)
                var_str = formatar_variacao(val_var, min_val, val_min_ant)

                if update_callback:
                    update_callback({
                        'log': (
                            f'Loja {num_loja} | Produto: {int(codigo_produto)} - {descricao_produto} | {rank_str} | '
                            f'Escrevendo min={min_val!r} max={max_val!r} ({var_str}) | '
                            f'{pe_str} | {gondola_str} | {abast_str}'
                        )
                    })

                # Escreve mínimo diretamente no campo atual
                if min_val != "":
                    escrever_valor_campo(min_val)
                pyautogui.press('tab')
                time.sleep(SLEEP_TAB)

                # Escreve máximo
                if max_val != "":
                    escrever_valor_campo(max_val)

                time.sleep(SLEEP_CAMPO)

                # Voltar para a coluna de Mínimo, mantendo-se na mesma linha
                pyautogui.hotkey('shift', 'tab')
                time.sleep(SLEEP_NAVEGACAO)

            # Finalizar essa etapa com a gravação "F4"
            pyautogui.press('f4')
            time.sleep(0.5) # Dar tempo para processar o save

            # Verificar se ocorreu popup após a gravação (limpeza confirma; seleção inversa ou erro pausa).
            if not tratar_popup_seguro(timeout_detect=0.5, contexto_log="após F4 (gravação)", codigo_prod=codigo_produto):
                return

        if update_callback:
            update_callback({'status': 'Concluído (Faltam 0)', 'finished': True, 'log': 'Todos os produtos processados com sucesso.'})

    def has_calibration(self) -> bool:
        return True
        
    def calibrate(self, parent_window):
        MinMaxCalibrationWindow(parent_window)

def get_action():
    return AcaoAjusteMinMaxTurbo()
