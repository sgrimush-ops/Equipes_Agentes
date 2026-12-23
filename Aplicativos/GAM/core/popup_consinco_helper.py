import ctypes
import time
import numpy as np
import pyautogui
import cv2


class PopupConsincoHelper:
    """Helper compartilhado para detectar, classificar, corrigir ou pausar em popups do Consinco."""

    def __init__(self, templates_cv2=None, update_callback=None, stop_event=None):
        self.templates_cv2 = templates_cv2 or []
        self.update_callback = update_callback
        self.stop_event = stop_event
        self._ocr_engine = None
        self._ocr_tentou_init = False

    def _obter_ocr(self):
        if not self._ocr_tentou_init:
            self._ocr_tentou_init = True
            try:
                import rapidocr_onnxruntime
                self._ocr_engine = rapidocr_onnxruntime.RapidOCR()
            except Exception:
                self._ocr_engine = None
        return self._ocr_engine

    @staticmethod
    def normalizar_texto(texto):
        mapa_acentos = str.maketrans("ÁÉÍÓÚÀÈÌÒÙÃÕÂÊÎÔÛÇ", "AEIOUAEIOUAOAEIOUC")
        return str(texto or "").upper().translate(mapa_acentos)

    def classificar_texto_popup(self, texto_bruto, titulo=""):
        texto = self.normalizar_texto(texto_bruto)
        titulo_norm = self.normalizar_texto(titulo)
        combinado = f"{titulo_norm} {texto}".strip()

        if (
            ("SELECAO INVERSA" in combinado)
            or ("NORMA DE SELECAO" in combinado)
            or ("NAO PODE SER DIFERENTE" in combinado)
            or ("DIFERENTE DO PULMAO" in combinado)
        ):
            return "selecao_inversa"

        if (
            ("CADASTRO DE FAMILIA" in combinado)
            or ("FAMILIA SELECIONADA" in combinado)
            or ("ABRIR A APLICACAO" in combinado and "FAMILIA" in combinado)
        ):
            return "familia_caracteres"

        if (
            ("ACENTUACAO" in combinado)
            or ("ACENTUA" in combinado)
            or ("CARACTERES ESPECIAIS" in combinado)
            or ("DESEJA LIMPAR" in combinado)
        ):
            return "limpeza_caracteres"

        return "modal_erro"

    def detectar_aviso_popup(self, timeout_segundos=0.5, confianca=0.8):
        inicio = time.time()
        ocr = self._obter_ocr()

        while True:
            # 1. Checagem prioritária via janela modal ativa em foco (Delphi / Consinco)
            try:
                import win32gui
                hwnd = win32gui.GetForegroundWindow()
                title = win32gui.GetWindowText(hwnd).strip()
                title_norm = self.normalizar_texto(title)
                titulos_modal = ("ATENCAO", "AVISO", "MENSAGEM", "ERRO", "CONFIRMACAO", "SELECAO INVERSA")

                if any(title_norm == t or title_norm.startswith(t) or t in title_norm for t in titulos_modal):
                    rect = win32gui.GetWindowRect(hwnd)
                    x1, y1, x2, y2 = rect
                    w_pop = max(1, x2 - x1)
                    h_pop = max(1, y2 - y1)

                    if 50 < w_pop < 1200 and 30 < h_pop < 800:
                        texto_popup = ""
                        pop_np = None
                        try:
                            pop_shot = pyautogui.screenshot(region=(max(0, x1), max(0, y1), w_pop, h_pop))
                            pop_np = np.array(pop_shot)
                            if ocr:
                                res, _ = ocr(pop_np)
                                if res:
                                    texto_popup = " ".join([item[1] for item in res])
                        except Exception:
                            pass

                        tipo = self.classificar_texto_popup(texto_popup, title)
                        if tipo == "modal_erro" and not texto_popup and pop_np is not None:
                            try:
                                import os
                                base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                                pop_bgr = cv2.cvtColor(pop_np, cv2.COLOR_RGB2BGR)
                                for nome_tmpl, tipo_tmpl in [
                                    ("popup_familia_caracteres.png", "familia_caracteres"),
                                    ("popup_limpeza_caracteres.png", "limpeza_caracteres"),
                                ]:
                                    tmpl_p = os.path.join(base_dir, "captura_tela", nome_tmpl)
                                    if os.path.exists(tmpl_p):
                                        tmpl_img = cv2.imread(tmpl_p)
                                        if tmpl_img is not None and pop_np.shape[0] >= tmpl_img.shape[0] and pop_np.shape[1] >= tmpl_img.shape[1]:
                                            res_m = cv2.matchTemplate(pop_bgr, tmpl_img, cv2.TM_CCOEFF_NORMED)
                                            _, mv, _, _ = cv2.minMaxLoc(res_m)
                                            if mv >= 0.85:
                                                tipo = tipo_tmpl
                                                break
                            except Exception:
                                pass
                        detalhe = f"{title}: {texto_popup[:140]}".strip(": ")
                        return True, tipo, detalhe
            except Exception:
                pass

            # 2. Fallback por Template Matching
            if self.templates_cv2:
                try:
                    tela_pil = pyautogui.screenshot()
                    tela_bgr = cv2.cvtColor(np.array(tela_pil), cv2.COLOR_RGB2BGR)
                    for _, template in self.templates_cv2:
                        try:
                            res = cv2.matchTemplate(tela_bgr, template, cv2.TM_CCOEFF_NORMED)
                            _, max_val, _, max_loc = cv2.minMaxLoc(res)
                            if max_val >= confianca:
                                texto_regiao = ""
                                if ocr:
                                    try:
                                        sw, sh = pyautogui.size()
                                        rx = max(0, max_loc[0] - 80)
                                        ry = max(0, max_loc[1] - 40)
                                        rw = min(sw - rx, 560)
                                        rh = min(sh - ry, 280)
                                        if rw > 20 and rh > 20:
                                            reg_shot = pyautogui.screenshot(region=(rx, ry, rw, rh))
                                            res_ocr, _ = ocr(np.array(reg_shot))
                                            if res_ocr:
                                                texto_regiao = " ".join([item[1] for item in res_ocr])
                                    except Exception:
                                        pass
                                tipo = self.classificar_texto_popup(texto_regiao)
                                detalhe = texto_regiao[:140] if texto_regiao else "Popup visual detectado na tela"
                                return True, tipo, detalhe
                        except Exception:
                            pass
                except Exception:
                    pass

            if (time.time() - inicio) >= timeout_segundos:
                break
            time.sleep(0.2)

        return False, None, ""

    @staticmethod
    def confirmar_popup_sim():
        pyautogui.hotkey('alt', 's')
        time.sleep(0.3)
        pyautogui.press('s')
        time.sleep(0.3)
        pyautogui.press('enter')
        time.sleep(0.5)

    @staticmethod
    def responder_popup_nao():
        pyautogui.hotkey('alt', 'n')
        time.sleep(0.7)

    @staticmethod
    def pausar_para_intervencao_manual(mensagem_usuario):
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            pass

        # MB_OKCANCEL (0x1) | MB_ICONWARNING (0x30) | MB_TOPMOST (0x40000)
        MB_OKCANCEL_WARNING_TOPMOST = 0x00040031
        resposta = ctypes.windll.user32.MessageBoxW(
            0,
            mensagem_usuario,
            "GAM - Execução Pausada (Intervenção Necessária)",
            MB_OKCANCEL_WARNING_TOPMOST,
        )
        return resposta == 1

    def corrigir_selecao_inversa(self, codigo_prod=None):
        """
        Reutiliza o tratamento de Seleção Inversa do MixProcessor (core/digitador_mix.py):
        fecha o popup, acessa Forma de Abastecimento, replica Pulmão para Seleção Inversa e salva (F4).
        """
        pause_anterior = pyautogui.PAUSE
        try:
            from core.digitador_mix import MixProcessor
            mix_proc = MixProcessor()
            if not mix_proc.coords or not (
                mix_proc.coords.get('linha_selecao_inversa_mix') or mix_proc.coords.get('linha_pulmao_mix')
            ):
                if self.update_callback:
                    self.update_callback({
                        'log': 'Coordenadas de Seleção Inversa (linha_selecao_inversa_mix / linha_pulmao_mix) não calibradas em coords.json.'
                    })
                return False

            if self.update_callback:
                prod_info = f"Produto {int(codigo_prod)}" if codigo_prod is not None else "Produto atual"
                self.update_callback({
                    'status': 'Corrigindo Seleção Inversa...',
                    'log': f'Seleção Inversa detectada ({prod_info}). Executando correção automática...'
                })

            ok = mix_proc.tratar_popup_selecao_inversa_e_abastecimento(
                update_callback=self.update_callback,
                stop_event=self.stop_event,
            )
            return bool(ok)
        except Exception as e:
            if self.update_callback:
                self.update_callback({'log': f'Falha ao tentar corrigir Seleção Inversa automaticamente: {e}'})
            return False
        finally:
            pyautogui.PAUSE = pause_anterior

    def tratar_popup_seguro(
        self,
        timeout_detect=0.3,
        contexto_log="",
        codigo_prod=None,
        auto_corrigir_inversa=True,
    ):
        detectado, tipo_popup, detalhe = self.detectar_aviso_popup(timeout_segundos=timeout_detect)
        if not detectado:
            return True

        if tipo_popup == "familia_caracteres":
            if self.update_callback:
                self.update_callback({
                    'log': f'Popup de Cadastro de Família detectado {contexto_log}. Respondendo Não (Alt+N)...'
                })
            self.responder_popup_nao()

            ainda_aberto, novo_tipo, novo_detalhe = self.detectar_aviso_popup(timeout_segundos=1.0)
            if not ainda_aberto:
                return True
            tipo_popup = novo_tipo
            detalhe = novo_detalhe

        if tipo_popup == "limpeza_caracteres":
            if self.update_callback:
                self.update_callback({
                    'log': f'Popup de limpeza de caracteres detectado {contexto_log}. Confirmando Sim (S)...'
                })
            self.confirmar_popup_sim()

            ainda_aberto, novo_tipo, novo_detalhe = self.detectar_aviso_popup(timeout_segundos=1.0)
            if not ainda_aberto:
                return True
            tipo_popup = novo_tipo
            detalhe = novo_detalhe

        if tipo_popup == "selecao_inversa" and auto_corrigir_inversa:
            if self.corrigir_selecao_inversa(codigo_prod=codigo_prod):
                ainda_aberto, novo_tipo, novo_detalhe = self.detectar_aviso_popup(timeout_segundos=0.8)
                if not ainda_aberto:
                    if self.update_callback:
                        self.update_callback({'log': 'Seleção Inversa corrigida automaticamente. Continuando...'})
                    return True
                tipo_popup = novo_tipo
                detalhe = novo_detalhe

        # Pausa para o usuário resolver manualmente quando não for possível corrigir automaticamente
        prod_info = f"Produto {int(codigo_prod)}" if codigo_prod is not None else "Produto atual"
        rotulo = "Erro de Seleção Inversa" if tipo_popup == "selecao_inversa" else "Erro / Aviso no Consinco"
        msg_log = f'PAUSADO ({rotulo}) {contexto_log} [{prod_info}]: {detalhe}'
        if self.update_callback:
            self.update_callback({'status': f'PAUSADO - {rotulo}', 'log': msg_log})

        texto_dialogo = (
            f"{rotulo} detectado {contexto_log} ({prod_info}).\n\n"
            f"Detalhe: {detalhe}\n\n"
            "Resolva o erro na tela do Consinco e clique em OK para continuar,\n"
            "ou clique em Cancelar para interromper a execução."
        )
        if not self.pausar_para_intervencao_manual(texto_dialogo):
            if self.update_callback:
                self.update_callback({'error': f'Execução cancelada pelo usuário após {rotulo} {contexto_log}.'})
            if self.stop_event:
                self.stop_event.set()
            return False

        if self.update_callback:
            self.update_callback({'log': f'Retomando execução após resolução manual ({prod_info}).'})
        time.sleep(0.5)
        return True
