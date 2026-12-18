/**
 * Mentor IA (Google Gemini Flash & Ollama) Controller para a Zona SQL ERP Totvs Consinco.
 * Gerencia a comunicação de alta velocidade com a nuvem (Gemini Flash) e local (Ollama),
 * chat interativo, depuração de erros com 1 clique e geração de consultas em linguagem natural.
 */

document.addEventListener('DOMContentLoaded', () => {
    initAiMentor();
});

function initAiMentor() {
    // Elementos DOM principais
    const btnOpenMentor = document.getElementById('btn-open-ai-mentor');
    const btnCloseMentor = document.getElementById('btn-close-ai-drawer');
    const aiDrawer = document.getElementById('ai-mentor-drawer');
    const aiStatusDot = document.querySelector('.ai-status-dot');
    const aiStatusText = document.getElementById('ai-status-text');
    const aiModelSelect = document.getElementById('ai-model-select');
    const aiLatencyBadge = document.getElementById('ai-latency-badge');
    const aiWelcomeText = document.getElementById('ai-welcome-text');

    // Elementos do Modal de Configuração (ISMA / Gemini)
    const btnOpenGeminiConfig = document.getElementById('btn-open-gemini-config');
    const geminiModal = document.getElementById('gemini-config-modal');
    const btnCloseGeminiModal = document.getElementById('btn-close-gemini-modal');
    const btnCancelGeminiModal = document.getElementById('btn-cancel-gemini-modal');
    const inputGeminiKey = document.getElementById('input-gemini-key');
    const btnToggleKeyVis = document.getElementById('btn-toggle-key-visibility');
    const selectGeminiModalModel = document.getElementById('select-gemini-modal-model');
    const inputIsmaUrl = document.getElementById('input-isma-url');
    const inputIsmaUser = document.getElementById('input-isma-user');
    const inputIsmaPassword = document.getElementById('input-isma-password');
    const selectIsmaModalModel = document.getElementById('select-isma-modal-model');
    const providerTabs = document.querySelectorAll('.ai-provider-tab');
    const panelIsma = document.getElementById('config-panel-isma');
    const panelGemini = document.getElementById('config-panel-gemini');
    const btnTestGeminiKey = document.getElementById('btn-test-gemini-key');
    const btnSaveGeminiKey = document.getElementById('btn-save-gemini-key');
    const geminiTestResult = document.getElementById('gemini-test-result');
    let activeConfigTab = 'isma';

    // Abas do Drawer
    const aiNavTabs = document.querySelectorAll('.ai-nav-tab');
    const aiTabPanes = document.querySelectorAll('.ai-tab-pane');

    // Chat
    const chatMessages = document.getElementById('ai-chat-messages');
    const chatInput = document.getElementById('ai-chat-input');
    const btnSendChat = document.getElementById('btn-ai-chat-send');
    const btnClearChat = document.getElementById('btn-ai-chat-clear');
    const chatChips = document.querySelectorAll('.ai-prompt-chip');

    // Text to SQL
    const textSqlInput = document.getElementById('ai-textsql-input');
    const btnGenSql = document.getElementById('btn-ai-generate-sql');
    const textSqlOutput = document.getElementById('ai-textsql-output');

    // Localizador de Tabelas
    const findTableInput = document.getElementById('ai-findtable-input');
    const btnFindTable = document.getElementById('btn-ai-findtable');
    const findTableOutput = document.getElementById('ai-findtable-output');

    // Histórico de Conversa em Memória
    let chatHistory = [];
    let isAiOnline = false;
    let hasGeminiKey = false;
    let isIsmaConfigured = false;
    let ismaModelsList = ['gpt-6.2-sol', 'gemini-argon', 'gemini-3.8-flash', 'gpt-6-luna', 'claude-sonnet-5-5', 'claude-haiku-5-5'];
    let ismaModelLabels = {
        'gpt-6.2-sol': 'GPT-6.2 Sol',
        'gemini-argon': 'Gemini 4 Argon',
        'gemini-3.8-flash': 'Gemini 3.8 Flash',
        'gpt-6-luna': 'GPT-6 Luna',
        'claude-sonnet-5-5': 'Claude Sonnet 5.5',
        'claude-haiku-5-5': 'Claude Haiku 5.5'
    };
    let currentProvider = 'isma';

    function detectModelProvider(modelName) {
        if (!modelName) return currentProvider || 'isma';
        if (ismaModelsList.includes(modelName) || modelName.startsWith('isma:')) return 'isma';
        const gemList = ['gemini-3.5-flash-lite', 'gemini-3.5-flash', 'gemini-3.7-flash', 'gemini-flash-latest'];
        if (gemList.includes(modelName)) return 'gemini';
        return 'ollama';
    }

    // 1. Verificar Status de IA ao Iniciar
    checkAiStatus();
    setInterval(checkAiStatus, 25000); // Polling a cada 25s

    async function checkAiStatus() {
        try {
            const resp = await fetch('/api/ai/status');
            const data = await resp.json();

            hasGeminiKey = !!data.has_gemini_key;
            isIsmaConfigured = !!data.isma_configured;
            if (Array.isArray(data.isma_models) && data.isma_models.length > 0) {
                ismaModelsList = data.isma_models;
            }
            if (data.isma_model_labels) {
                ismaModelLabels = { ...ismaModelLabels, ...data.isma_model_labels };
            }
            currentProvider = data.provider || 'isma';

            if (data.online) {
                isAiOnline = true;
                const providerTitle = currentProvider === 'isma'
                    ? 'ISMA IA'
                    : (currentProvider === 'gemini' ? 'Nuvem Gemini Flash' : 'Ollama Local');

                if (aiStatusDot) {
                    aiStatusDot.className = 'ai-status-dot online';
                    aiStatusDot.title = `Mentor Ativo: ${data.current_model_label || data.current_model} (${providerTitle})`;
                }

                if (aiStatusText) {
                    if (currentProvider === 'isma') {
                        aiStatusText.textContent = `ISMA · ${data.current_model_label || data.current_model}`;
                    } else if (currentProvider === 'gemini') {
                        aiStatusText.textContent = 'Gemini Flash';
                    } else {
                        aiStatusText.textContent = data.current_model || 'Ollama';
                    }
                }

                if (aiLatencyBadge) {
                    if (currentProvider === 'isma') {
                        aiLatencyBadge.className = 'badge-latency badge-isma';
                        aiLatencyBadge.textContent = `🧠 ISMA (${data.latency_ms}ms)`;
                    } else if (currentProvider === 'gemini') {
                        aiLatencyBadge.className = 'badge-latency badge-gemini';
                        aiLatencyBadge.textContent = `⚡ Flash (${data.latency_ms}ms)`;
                    } else {
                        aiLatencyBadge.className = 'badge-latency badge-ollama';
                        aiLatencyBadge.textContent = `🖥️ Local (${data.latency_ms}ms)`;
                    }
                }

                if (aiWelcomeText) {
                    if (currentProvider === 'isma') {
                        aiWelcomeText.innerHTML = `Estou conectado ao <strong>ISMA IA (${data.current_model_label || data.current_model})</strong> e conheço toda a arquitetura de tabelas e regras de performance do Totvs Consinco.`;
                    } else if (currentProvider === 'gemini') {
                        aiWelcomeText.innerHTML = 'Estou conectado ao <strong>Google Gemini Flash</strong> de alta velocidade e conheço toda a arquitetura de tabelas e regras de performance do Totvs Consinco.';
                    } else {
                        aiWelcomeText.innerHTML = 'Estou conectado ao seu <strong>Ollama local</strong> e conheço toda a arquitetura de tabelas e regras de performance do Totvs Consinco.';
                    }
                }

                updateModelDropdown(data);
            } else {
                isAiOnline = false;
                if (aiStatusDot) {
                    aiStatusDot.className = 'ai-status-dot offline';
                    aiStatusDot.title = 'Mentor Offline (Verifique ISMA, Gemini ou Ollama)';
                }
                if (aiStatusText) aiStatusText.textContent = 'Offline';
                if (aiLatencyBadge) {
                    aiLatencyBadge.className = 'badge-latency';
                    aiLatencyBadge.textContent = 'Offline';
                }
                updateModelDropdown(data);
            }
        } catch (e) {
            isAiOnline = false;
            if (aiStatusDot) aiStatusDot.className = 'ai-status-dot offline';
            if (aiStatusText) aiStatusText.textContent = 'Offline';
        }
    }

    function updateModelDropdown(data) {
        if (!aiModelSelect) return;
        const currentVal = data.current_model || 'gpt-6.2-sol';

        let html = '';

        // Grupo ISMA IA (Principal)
        html += '<optgroup label="🧠 ISMA IA (Servidor GPU Principal)">';
        const ismaModels = data.isma_models || ismaModelsList;
        const labels = data.isma_model_labels || ismaModelLabels;
        ismaModels.forEach(m => {
            const isSelected = m === currentVal ? 'selected' : '';
            const lbl = labels[m] || m;
            const statusHint = data.isma_online ? '' : (!data.isma_configured ? ' [⚙️ Configurar]' : ' [Offline]');
            html += `<option value="${m}" ${isSelected}>🧠 ${lbl}${statusHint}</option>`;
        });
        html += '</optgroup>';

        // Grupo Gemini Flash
        html += '<optgroup label="⚡ Google Gemini (API Direta)">';
        const geminiModels = data.gemini_models || ['gemini-3.5-flash-lite', 'gemini-3.5-flash', 'gemini-3.7-flash', 'gemini-flash-latest'];
        geminiModels.forEach(m => {
            const isSelected = m === currentVal ? 'selected' : '';
            const keyHint = !data.has_gemini_key ? ' [🔑 Inserir Chave]' : ' (Ativo ⚡)';
            html += `<option value="${m}" ${isSelected}>⚡ ${m}${keyHint}</option>`;
        });
        html += '</optgroup>';

        // Grupo Ollama Local
        if (data.ollama_models && data.ollama_models.length > 0) {
            html += '<optgroup label="🖥️ Ollama (Local)">';
            data.ollama_models.filter(m => !m.toLowerCase().includes('hermes')).forEach(m => {
                const isSelected = m === currentVal ? 'selected' : '';
                html += `<option value="${m}" ${isSelected}>🖥️ ${m}</option>`;
            });
            html += '</optgroup>';
        } else {
            html += '<optgroup label="🖥️ Ollama (Local)">';
            html += '<option value="qwen2.5-coder:1.5b">🖥️ qwen2.5-coder:1.5b</option>';
            html += '<option value="gemma4:latest">🖥️ gemma4:latest</option>';
            html += '</optgroup>';
        }

        aiModelSelect.innerHTML = html;
    }

    function switchConfigTab(tab) {
        activeConfigTab = tab;
        providerTabs.forEach(t => {
            t.classList.toggle('active', t.getAttribute('data-provider-tab') === tab);
        });
        if (panelIsma) panelIsma.style.display = tab === 'isma' ? 'block' : 'none';
        if (panelGemini) panelGemini.style.display = tab === 'gemini' ? 'block' : 'none';
        if (geminiTestResult) geminiTestResult.style.display = 'none';
    }

    providerTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            switchConfigTab(tab.getAttribute('data-provider-tab') || 'isma');
        });
    });

    // 2. Modal de Configuração (ISMA / Gemini)
    function openGeminiModal(preferredTab = null) {
        if (!geminiModal) return;
        geminiModal.style.display = 'flex';
        geminiModal.classList.add('active');
        if (geminiTestResult) geminiTestResult.style.display = 'none';

        fetch('/api/ai/config')
            .then(r => r.json())
            .then(cfg => {
                if (inputIsmaUrl) inputIsmaUrl.value = cfg.isma_url || 'https://isma.baklizi.com.br:8443';
                if (inputIsmaUser) inputIsmaUser.value = cfg.isma_user || '';
                if (inputIsmaPassword) {
                    inputIsmaPassword.value = '';
                    inputIsmaPassword.placeholder = cfg.isma_configured ? 'Senha configurada (deixe vazio para manter)' : 'Digite a senha do ISMA';
                }
                if (selectIsmaModalModel && cfg.current_model && detectModelProvider(cfg.current_model) === 'isma') {
                    selectIsmaModalModel.value = cfg.current_model;
                }
                if (cfg.has_gemini_key && inputGeminiKey) {
                    inputGeminiKey.placeholder = `Chave configurada (${cfg.masked_key}). Digite para alterar.`;
                }
                if (cfg.current_model && selectGeminiModalModel && detectModelProvider(cfg.current_model) === 'gemini') {
                    selectGeminiModalModel.value = cfg.current_model;
                }
                const targetTab = preferredTab || (cfg.provider === 'gemini' ? 'gemini' : 'isma');
                switchConfigTab(targetTab);
            })
            .catch(console.error);
    }

    function closeGeminiModal() {
        if (geminiModal) {
            geminiModal.classList.remove('active');
            geminiModal.style.display = 'none';
        }
    }

    if (btnOpenGeminiConfig) {
        btnOpenGeminiConfig.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            openGeminiModal();
        });
    }

    if (btnCloseGeminiModal) {
        btnCloseGeminiModal.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            closeGeminiModal();
        });
    }

    if (btnCancelGeminiModal) {
        btnCancelGeminiModal.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            closeGeminiModal();
        });
    }

    if (geminiModal) {
        geminiModal.addEventListener('click', (e) => {
            if (e.target === geminiModal) {
                closeGeminiModal();
            }
        });
    }

    if (btnToggleKeyVis && inputGeminiKey) {
        btnToggleKeyVis.addEventListener('click', () => {
            if (inputGeminiKey.type === 'password') {
                inputGeminiKey.type = 'text';
                btnToggleKeyVis.textContent = '🙈';
            } else {
                inputGeminiKey.type = 'password';
                btnToggleKeyVis.textContent = '👁️';
            }
        });
    }

    // Testar Conexão (ISMA ou Gemini)
    if (btnTestGeminiKey) {
        btnTestGeminiKey.addEventListener('click', async () => {
            btnTestGeminiKey.disabled = true;
            btnTestGeminiKey.textContent = '⏳ Testando...';
            if (geminiTestResult) {
                geminiTestResult.style.display = 'block';
                geminiTestResult.className = 'gemini-test-result testing';
                geminiTestResult.innerHTML = activeConfigTab === 'isma'
                    ? '🧠 Testando autenticação e modelos no servidor ISMA...'
                    : '⚡ Enviando requisição de teste para o Google Gemini Flash...';
            }

            try {
                let resp;
                if (activeConfigTab === 'isma') {
                    resp = await fetch('/api/ai/test_isma', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            isma_url: inputIsmaUrl ? inputIsmaUrl.value.trim() : '',
                            isma_user: inputIsmaUser ? inputIsmaUser.value.trim() : '',
                            isma_password: inputIsmaPassword ? inputIsmaPassword.value.trim() : '',
                            model: selectIsmaModalModel ? selectIsmaModalModel.value : 'gpt-6.2-sol'
                        })
                    });
                } else {
                    const keyVal = inputGeminiKey ? inputGeminiKey.value.trim() : '';
                    const modelVal = selectGeminiModalModel ? selectGeminiModalModel.value : 'gemini-3.5-flash-lite';
                    resp = await fetch('/api/ai/test_gemini', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ gemini_api_key: keyVal, model: modelVal })
                    });
                }

                const data = await resp.json();
                btnTestGeminiKey.disabled = false;
                btnTestGeminiKey.textContent = '🧪 Testar Conexão';

                if (data.success) {
                    geminiTestResult.className = 'gemini-test-result success';
                    geminiTestResult.innerHTML = `✅ <strong>Conexão bem-sucedida!</strong> ${data.message || `Respondido em ${data.latency_ms} ms`}`;
                } else {
                    geminiTestResult.className = 'gemini-test-result error';
                    geminiTestResult.innerHTML = `❌ <strong>Falha na validação:</strong> ${data.error || 'Verifique os dados informados.'}`;
                }
            } catch (err) {
                btnTestGeminiKey.disabled = false;
                btnTestGeminiKey.textContent = '🧪 Testar Conexão';
                if (geminiTestResult) {
                    geminiTestResult.className = 'gemini-test-result error';
                    geminiTestResult.innerHTML = `❌ Erro de rede: ${err.message}`;
                }
            }
        });
    }

    // Salvar Configurações (ISMA ou Gemini)
    if (btnSaveGeminiKey) {
        btnSaveGeminiKey.addEventListener('click', async () => {
            btnSaveGeminiKey.disabled = true;
            btnSaveGeminiKey.textContent = '⏳ Salvando...';

            const payload = activeConfigTab === 'isma'
                ? {
                    isma_url: inputIsmaUrl ? inputIsmaUrl.value.trim() : '',
                    isma_user: inputIsmaUser ? inputIsmaUser.value.trim() : '',
                    isma_password: inputIsmaPassword ? inputIsmaPassword.value.trim() : '',
                    model: selectIsmaModalModel ? selectIsmaModalModel.value : 'gpt-6.2-sol'
                }
                : {
                    gemini_api_key: inputGeminiKey ? inputGeminiKey.value.trim() : '',
                    model: selectGeminiModalModel ? selectGeminiModalModel.value : 'gemini-3.5-flash-lite'
                };

            try {
                const resp = await fetch('/api/ai/config', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await resp.json();
                btnSaveGeminiKey.disabled = false;
                btnSaveGeminiKey.textContent = '💾 Salvar e Ativar';

                if (data.success) {
                    const msgLabel = activeConfigTab === 'isma' ? `🧠 ISMA IA (${payload.model})` : `⚡ Gemini Flash (${payload.model})`;
                    showToast(`${msgLabel} ativado com sucesso!`);
                    closeGeminiModal();
                    checkAiStatus();
                    appendSystemMessage(`🚀 **${msgLabel}** ativado com sucesso!`);
                } else {
                    alert(`Erro ao salvar: ${data.error || 'Não foi possível salvar.'}`);
                }
            } catch (err) {
                btnSaveGeminiKey.disabled = false;
                btnSaveGeminiKey.textContent = '💾 Salvar e Ativar';
                alert(`Erro: ${err.message}`);
            }
        });
    }

    // 3. Abertura / Fechamento do Drawer
    if (btnOpenMentor) {
        btnOpenMentor.addEventListener('click', () => {
            toggleAiDrawer(true);
        });
    }

    if (btnCloseMentor) {
        btnCloseMentor.addEventListener('click', () => {
            toggleAiDrawer(false);
        });
    }

    const aiDrawerBackdrop = document.getElementById('ai-drawer-backdrop');

    function toggleAiDrawer(forceOpen) {
        if (!aiDrawer) return;
        const shouldOpen = (forceOpen !== undefined) ? Boolean(forceOpen) : !aiDrawer.classList.contains('active');
        if (shouldOpen) {
            aiDrawer.classList.add('active');
            if (aiDrawerBackdrop) aiDrawerBackdrop.classList.add('active');
            if (chatInput) chatInput.focus();
        } else {
            aiDrawer.classList.remove('active');
            if (aiDrawerBackdrop) aiDrawerBackdrop.classList.remove('active');
        }
    }
    window.toggleAiDrawer = toggleAiDrawer;

    // Botão de Abrir no Cabeçalho Superior
    if (btnOpenMentor) {
        btnOpenMentor.addEventListener('click', (e) => {
            e.stopPropagation();
            toggleAiDrawer();
        });
    }

    // Botão ✕ de Fechar no Topo do Drawer
    if (btnCloseMentor) {
        btnCloseMentor.addEventListener('click', (e) => {
            e.stopPropagation();
            toggleAiDrawer(false);
        });
    }

    // Clique no Backdrop Translúcido fecha o Drawer imediatamente
    if (aiDrawerBackdrop) {
        aiDrawerBackdrop.addEventListener('click', () => {
            toggleAiDrawer(false);
        });
    }

    // Atalhos de Teclado (F2 ou Esc)
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            if (geminiModal && geminiModal.classList.contains('active')) {
                closeGeminiModal();
            } else if (aiDrawer && aiDrawer.classList.contains('active')) {
                toggleAiDrawer(false);
            }
        } else if (e.key === 'F2') {
            e.preventDefault();
            toggleAiDrawer();
        }
    });

    // Fechar ao clicar fora do Drawer
    document.addEventListener('mousedown', (e) => {
        if (aiDrawer && aiDrawer.classList.contains('active')) {
            const isClickInsideDrawer = aiDrawer.contains(e.target);
            const isClickOnOpenBtn = btnOpenMentor && btnOpenMentor.contains(e.target);
            const isClickOnGeminiModal = geminiModal && geminiModal.contains(e.target);
            const isClickOnDebugBtn = e.target.closest && e.target.closest('#btn-ai-explain-error');
            
            if (!isClickInsideDrawer && !isClickOnOpenBtn && !isClickOnGeminiModal && !isClickOnDebugBtn) {
                toggleAiDrawer(false);
            }
        }
    });

    // 4. Troca de Abas do Mentor
    aiNavTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            aiNavTabs.forEach(t => t.classList.remove('active'));
            aiTabPanes.forEach(p => p.classList.remove('active'));
            tab.classList.add('active');
            const targetId = tab.getAttribute('data-target');
            const targetPane = document.getElementById(targetId);
            if (targetPane) targetPane.classList.add('active');
        });
    });

    // 5. Mudança de Modelo Ativo no Dropdown
    if (aiModelSelect) {
        aiModelSelect.addEventListener('change', async () => {
            const selectedModel = aiModelSelect.value;
            const prov = detectModelProvider(selectedModel);

            if (prov === 'isma' && !isIsmaConfigured) {
                openGeminiModal('isma');
                return;
            }
            if (prov === 'gemini' && !hasGeminiKey) {
                openGeminiModal('gemini');
                if (selectGeminiModalModel) selectGeminiModalModel.value = selectedModel;
                return;
            }

            try {
                const resp = await fetch('/api/ai/model', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ model: selectedModel })
                });
                const res = await resp.json();
                if (res.success) {
                    const badgeTxt = prov === 'isma'
                        ? '🧠 ISMA IA'
                        : (prov === 'gemini' ? '⚡ Google Gemini Flash' : '🖥️ Ollama Local');
                    const displayLabel = ismaModelLabels[selectedModel] || selectedModel;
                    appendSystemMessage(`Modelo do Mentor alterado para **${displayLabel}** (${badgeTxt}).`);
                    checkAiStatus();
                } else if (prov === 'isma' || prov === 'gemini') {
                    openGeminiModal(prov);
                }
            } catch (e) {
                console.error(e);
            }
        });
    }

    // 6. Chat com o Mentor IA
    if (btnSendChat) {
        btnSendChat.addEventListener('click', sendUserChatMessage);
    }

    if (chatInput) {
        chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendUserChatMessage();
            }
        });
    }

    if (btnClearChat) {
        btnClearChat.addEventListener('click', () => {
            chatHistory = [];
            if (chatMessages) {
                chatMessages.innerHTML = `
                    <div class="ai-welcome-card">
                        <div class="ai-welcome-icon">🤖</div>
                        <h4>Olá! Eu sou o seu Mentor IA de SQL Consinco.</h4>
                        <p>${currentProvider === 'isma' ? 'Estou conectado ao <strong>ISMA IA</strong>' : (currentProvider === 'gemini' ? 'Estou conectado ao <strong>Google Gemini Flash</strong> de alta velocidade' : 'Estou conectado ao seu <strong>Ollama local</strong>')} e conheço toda a arquitetura de tabelas e regras de performance do Totvs Consinco.</p>
                        <p>Pergunte-me qualquer dúvida, peça para criar consultas ou corrigir erros!</p>
                    </div>
                `;
            }
        });
    }

    // Chips de perguntas rápidas
    chatChips.forEach(chip => {
        chip.addEventListener('click', () => {
            const promptText = chip.getAttribute('data-prompt') || chip.textContent;
            if (chatInput) chatInput.value = promptText;
            sendUserChatMessage();
        });
    });

    async function sendUserChatMessage() {
        const text = chatInput ? chatInput.value.trim() : '';
        if (!text) return;

        // Limpar input
        if (chatInput) chatInput.value = '';

        // Obter SQL atual do editor principal se houver
        let currentSql = '';
        if (window.editor) {
            currentSql = window.editor.getValue();
        } else {
            const ta = document.getElementById('sql-editor');
            if (ta) currentSql = ta.value;
        }

        // Adicionar mensagem do usuário na tela
        appendChatMessage('user', text);

        // Adicionar indicador de digitando
        const typingId = appendTypingIndicator();

        try {
            const resp = await fetch('/api/ai/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: text,
                    current_sql: currentSql,
                    history: chatHistory,
                    model: aiModelSelect ? aiModelSelect.value : undefined
                })
            });

            removeTypingIndicator(typingId);
            const data = await resp.json();

            if (data.success) {
                chatHistory.push({ role: 'user', content: text });
                chatHistory.push({ role: 'assistant', content: data.response });
                appendChatMessage('assistant', data.response, data.extracted_sql, data.elapsed_seconds, data.provider);
            } else {
                if (data.requires_isma_config) {
                    appendChatMessage('assistant', `⚙️ **Configuração ISMA Necessária:** Clique no ícone ⚙️ no topo para configurar URL, usuário e senha do ISMA.`);
                    openGeminiModal('isma');
                } else if (data.error && data.error.includes('Chave de API do Gemini não configurada')) {
                    appendChatMessage('assistant', `🔑 **Chave Necessária:** Para usar o **Gemini Flash**, clique no ícone ⚙️ no topo para colar sua chave gratuita do Google AI Studio.`);
                    openGeminiModal('gemini');
                } else {
                    appendChatMessage('assistant', `⚠️ **Aviso:** ${data.error || 'Não foi possível obter resposta do Mentor.'}`);
                }
            }
        } catch (err) {
            removeTypingIndicator(typingId);
            appendChatMessage('assistant', `❌ **Erro de Comunicação:** Falha ao contatar o servidor local.`);
        }
    }

    function appendChatMessage(role, text, extractedSql = null, elapsed = null, provider = null) {
        if (!chatMessages) return;

        // Remover o card de boas-vindas se existir
        const welcome = chatMessages.querySelector('.ai-welcome-card');
        if (welcome) welcome.remove();

        const msgDiv = document.createElement('div');
        msgDiv.className = `ai-msg ${role}`;

        const avatar = role === 'user' ? '👤' : (provider === 'isma' ? '🧠' : (provider === 'gemini' ? '⚡' : '🤖'));
        const author = role === 'user' ? 'Você' : (provider === 'isma' ? 'Mentor ISMA' : (provider === 'gemini' ? 'Mentor Gemini Flash' : 'Mentor IA'));
        const meta = elapsed ? `<span class="ai-meta">⏱️ ${elapsed}s</span>` : '';

        // Formatação simples de Markdown
        const formattedText = formatMarkdown(text);

        let sqlActionHtml = '';
        if (extractedSql && role === 'assistant') {
            sqlActionHtml = `
                <div class="ai-sql-card">
                    <div class="ai-sql-header">
                        <span>⚡ SQL Sugerido pelo Mentor</span>
                        <div class="ai-sql-actions">
                            <button class="btn-xs btn-outline btn-copy-ai-sql" data-sql="${encodeURIComponent(extractedSql)}">📋 Copiar</button>
                            <button class="btn-xs btn-primary btn-apply-ai-sql" data-sql="${encodeURIComponent(extractedSql)}">▶️ Inserir no Editor</button>
                        </div>
                    </div>
                    <pre><code>${escapeHtml(extractedSql)}</code></pre>
                </div>
            `;
        }

        msgDiv.innerHTML = `
            <div class="ai-msg-header">
                <span class="ai-msg-avatar">${avatar}</span>
                <span class="ai-msg-author">${author}</span>
                ${meta}
            </div>
            <div class="ai-msg-body">${formattedText}</div>
            ${sqlActionHtml}
        `;

        chatMessages.appendChild(msgDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        // Bind dos botões de ação do SQL
        const btnApply = msgDiv.querySelector('.btn-apply-ai-sql');
        if (btnApply) {
            btnApply.addEventListener('click', () => {
                const sqlToApply = decodeURIComponent(btnApply.getAttribute('data-sql'));
                applySqlToEditor(sqlToApply);
            });
        }

        const btnCopy = msgDiv.querySelector('.btn-copy-ai-sql');
        if (btnCopy) {
            btnCopy.addEventListener('click', () => {
                const sqlToCopy = decodeURIComponent(btnCopy.getAttribute('data-sql'));
                navigator.clipboard.writeText(sqlToCopy);
                btnCopy.textContent = '✅ Copiado!';
                setTimeout(() => btnCopy.textContent = '📋 Copiar', 2000);
            });
        }
    }

    function appendSystemMessage(text) {
        if (!chatMessages) return;
        const div = document.createElement('div');
        div.className = 'ai-sys-msg';
        div.innerHTML = `<em>ℹ️ ${formatMarkdown(text)}</em>`;
        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    let typingTimerInterval = null;

    function appendTypingIndicator() {
        const id = 'typing-' + Date.now();
        const div = document.createElement('div');
        div.id = id;
        div.className = 'ai-msg assistant ai-typing';
        let seconds = 0;
        const prov = detectModelProvider(aiModelSelect ? aiModelSelect.value : '');
        const providerName = prov === 'isma' ? 'ISMA' : (prov === 'gemini' ? 'Gemini Flash' : 'Ollama Local');
        const avatarIcon = prov === 'isma' ? '🧠' : (prov === 'gemini' ? '⚡' : '🤖');

        div.innerHTML = `
            <div class="ai-msg-header">
                <span class="ai-msg-avatar">${avatarIcon}</span>
                <span class="ai-msg-author" id="typing-author-text">Mentor ${providerName} está processando... (0s)</span>
            </div>
            <div class="ai-typing-dots">
                <span></span><span></span><span></span>
            </div>
        `;
        if (chatMessages) {
            chatMessages.appendChild(div);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        if (typingTimerInterval) clearInterval(typingTimerInterval);
        typingTimerInterval = setInterval(() => {
            seconds++;
            const authorEl = document.getElementById('typing-author-text');
            if (authorEl) {
                authorEl.textContent = `Mentor ${providerName} está processando... (${seconds}s)`;
            }
        }, 1000);

        return id;
    }

    function removeTypingIndicator(id) {
        if (typingTimerInterval) {
            clearInterval(typingTimerInterval);
            typingTimerInterval = null;
        }
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    // 7. Texto para SQL
    if (btnGenSql) {
        btnGenSql.addEventListener('click', async () => {
            const reqText = textSqlInput ? textSqlInput.value.trim() : '';
            if (!reqText) return;

            const prov = detectModelProvider(aiModelSelect ? aiModelSelect.value : '');
            const provLabel = prov === 'isma' ? 'ISMA IA' : (prov === 'gemini' ? 'Google Gemini Flash' : 'modelo local');
            btnGenSql.disabled = true;
            btnGenSql.textContent = '⏳ Gerando SQL com IA...';
            if (textSqlOutput) textSqlOutput.innerHTML = `<div class="ai-loading-box">Consultando ${provLabel}...</div>`;

            try {
                const resp = await fetch('/api/ai/text_to_sql', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        request: reqText,
                        model: aiModelSelect ? aiModelSelect.value : undefined
                    })
                });
                const data = await resp.json();
                btnGenSql.disabled = false;
                btnGenSql.textContent = '🪄 Gerar SQL Consinco';

                if (data.success) {
                    const formattedExp = formatMarkdown(data.explanation);
                    textSqlOutput.innerHTML = `
                        <div class="ai-result-box">
                            <div class="ai-result-header">
                                <span>⚡ Consulta Gerada (${data.model || 'Gemini Flash'}) [${data.elapsed_seconds}s]</span>
                                <div class="ai-sql-actions">
                                    <button id="btn-copy-gen-sql" class="btn-xs btn-outline">📋 Copiar</button>
                                    <button id="btn-apply-gen-sql" class="btn-xs btn-primary">▶️ Inserir no Editor</button>
                                </div>
                            </div>
                            <pre class="code-preview-block"><code>${escapeHtml(data.generated_sql)}</code></pre>
                            <div class="ai-explanation-box">
                                <h5>📖 Explicação da Lógica:</h5>
                                ${formattedExp}
                            </div>
                        </div>
                    `;

                    document.getElementById('btn-apply-gen-sql')?.addEventListener('click', () => {
                        applySqlToEditor(data.generated_sql);
                    });

                    document.getElementById('btn-copy-gen-sql')?.addEventListener('click', () => {
                        navigator.clipboard.writeText(data.generated_sql);
                        const b = document.getElementById('btn-copy-gen-sql');
                        if (b) {
                            b.textContent = '✅ Copiado!';
                            setTimeout(() => b.textContent = '📋 Copiar', 2000);
                        }
                    });
                } else {
                    if (data.requires_isma_config) {
                        openGeminiModal('isma');
                    } else if (data.error && data.error.includes('Chave de API')) {
                        openGeminiModal('gemini');
                    }
                    textSqlOutput.innerHTML = `<div class="ai-error-box">❌ ${data.error}</div>`;
                }
            } catch (e) {
                btnGenSql.disabled = false;
                btnGenSql.textContent = '🪄 Gerar SQL Consinco';
                if (textSqlOutput) textSqlOutput.innerHTML = `<div class="ai-error-box">❌ Erro ao processar requisição.</div>`;
            }
        });
    }

    // 8. Localizador de Tabelas
    if (btnFindTable) {
        btnFindTable.addEventListener('click', async () => {
            const query = findTableInput ? findTableInput.value.trim() : '';
            if (!query) return;

            btnFindTable.disabled = true;
            btnFindTable.textContent = '⏳ Localizando...';
            if (findTableOutput) findTableOutput.innerHTML = '<div class="ai-loading-box">Buscando na arquitetura Consinco...</div>';

            try {
                const resp = await fetch('/api/ai/find_table', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        query: query,
                        model: aiModelSelect ? aiModelSelect.value : undefined
                    })
                });
                const data = await resp.json();
                btnFindTable.disabled = false;
                btnFindTable.textContent = '🔍 Onde está o Dado?';

                if (data.success) {
                    const formatted = formatMarkdown(data.answer);
                    findTableOutput.innerHTML = `
                        <div class="ai-result-box">
                            <div class="ai-explanation-box">
                                ${formatted}
                            </div>
                            ${data.sample_sql ? `
                                <div class="ai-sql-card" style="margin-top: 1rem;">
                                    <div class="ai-sql-header">
                                        <span>Exemplo Prático de Consulta</span>
                                        <button id="btn-apply-find-sql" class="btn-xs btn-primary">▶️ Inserir no Editor</button>
                                    </div>
                                    <pre><code>${escapeHtml(data.sample_sql)}</code></pre>
                                </div>
                            ` : ''}
                        </div>
                    `;

                    document.getElementById('btn-apply-find-sql')?.addEventListener('click', () => {
                        applySqlToEditor(data.sample_sql);
                    });
                } else {
                    findTableOutput.innerHTML = `<div class="ai-error-box">❌ ${data.error}</div>`;
                }
            } catch (e) {
                btnFindTable.disabled = false;
                btnFindTable.textContent = '🔍 Onde está o Dado?';
                if (findTableOutput) findTableOutput.innerHTML = `<div class="ai-error-box">❌ Erro na comunicação.</div>`;
            }
        });
    }

    // 9. Função Global Exposta: Depuração de Erro com IA em 1 Clique
    window.explainErrorWithAi = async function(sql, errorMsg, binds = {}) {
        toggleAiDrawer(true);

        // Ativar aba de chat
        const chatTabBtn = document.querySelector('.ai-nav-tab[data-target="ai-tab-chat"]');
        if (chatTabBtn) chatTabBtn.click();

        appendChatMessage('user', `Estou com erro na execução da minha query:\n\`\`\`sql\n${sql}\n\`\`\`\nErro retornado: **${errorMsg}**.\nPor favor, me explique o que causou o erro e me mostre a consulta corrigida.`);

        const typingId = appendTypingIndicator();

        try {
            const resp = await fetch('/api/ai/explain_error', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    sql: sql,
                    error: errorMsg,
                    binds: binds,
                    model: aiModelSelect ? aiModelSelect.value : undefined
                })
            });

            removeTypingIndicator(typingId);
            const data = await resp.json();

            if (data.success) {
                appendChatMessage('assistant', data.explanation, data.fixed_sql, data.elapsed_seconds, data.provider);
            } else {
                if (data.requires_isma_config) {
                    appendChatMessage('assistant', `⚙️ **Configuração ISMA Necessária:** Clique no ícone **⚙️** no topo para configurar o servidor ISMA.`);
                    openGeminiModal('isma');
                } else if (data.requires_key || (data.error && data.error.includes('Chave da API'))) {
                    appendChatMessage('assistant', `🔑 **Ativação Necessária do Gemini Flash:** Para obter diagnósticos e correções em menos de 1 segundo, clique no ícone **⚙️** no topo para colar sua chave gratuita do Google AI Studio.`);
                    openGeminiModal('gemini');
                } else {
                    appendChatMessage('assistant', `⚠️ Não foi possível analisar o erro: ${data.error}`);
                }
            }
        } catch (e) {
            removeTypingIndicator(typingId);
            appendChatMessage('assistant', `❌ Falha ao acionar depurador IA.`);
        }
    };

    // Helper: Inserir SQL no Editor
    function applySqlToEditor(sql) {
        if (window.editor) {
            window.editor.setValue(sql);
            window.editor.focus();
        } else {
            const ta = document.getElementById('sql-editor');
            if (ta) {
                ta.value = sql;
                ta.focus();
            }
        }

        showToast('Consulta inserida no editor com sucesso!');
        toggleAiDrawer(false);
    }

    // Helper: Toast de Notificação Global
    function showToast(msg) {
        const toast = document.createElement('div');
        toast.className = 'ai-toast';
        toast.textContent = msg;
        document.body.appendChild(toast);
        setTimeout(() => toast.classList.add('show'), 50);
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 2500);
    }

    window.showAppToast = showToast;

    // Helper: Formatação de Markdown simples
    function formatMarkdown(txt) {
        if (!txt) return '';
        let s = escapeHtml(txt);

        // Bloco de código ```sql ... ```
        s = s.replace(/```(sql)?\s*([\s\S]*?)```/gi, '<pre class="code-block"><code>$2</code></pre>');
        // Código inline `code`
        s = s.replace(/`([^`]+)`/g, '<code class="inline-code">$1</code>');
        // Negrito **texto**
        s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
        // Itálico *texto*
        s = s.replace(/\*([^*]+)\*/g, '<em>$1</em>');
        // Quebras de linha
        s = s.replace(/\n/g, '<br>');

        return s;
    }

    function escapeHtml(string) {
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return String(string).replace(/[&<>"']/g, m => map[m]);
    }
}
