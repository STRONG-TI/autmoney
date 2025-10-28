import customtkinter as ctk
from tkinter import filedialog, messagebox
import pandas as pd
from PIL import Image, ImageSequence
import requests
import threading


def carregar_logo():
    try:
        return ctk.CTkImage(light_image=Image.open("logostrong.png"), size=(80, 80))
    except FileNotFoundError:
        return ctk.CTkImage(light_image=Image.new('RGB', (80, 80), color='gray'), size=(80, 80))


def gerar_json(usuario, senha, unidade, cpfs):
    return {
        "usuario": usuario,
        "senha": senha,
        "unidade": unidade,
        "cpfs": cpfs
    }


def analisar_erro(erro_original, resposta_api=None):
    """
    Analisa o erro e retorna informações traduzidas para o usuário final
    """
    erro_str = str(erro_original).lower()
    
    # Dicionário de padrões de erro e suas traduções
    padroes_erro = {
        # Erros de autenticação
        'usuario': {
            'padroes': ['login', 'user', 'usuário', 'autenticação', 'auth', 'password', 'senha', 'credential', 'invalid user', 'invalid password'],
            'titulo': '❌ Erro de Autenticação',
            'mensagem_usuario': 'Usuário ou senha incorretos',
            'sugestoes': [
                'Verifique se o usuário e senha estão corretos',
                'Confirme se possui acesso ao sistema Money',
                'Verifique se a unidade selecionada está correta'
            ]
        },
        
        # Erros de CPF
        'cpf': {
            'padroes': ['cpf', 'não encontrado', 'not found', 'invalid cpf', 'cpf inválido', 'não encontrados', 'falhas'],
            'titulo': '❌ CPF(s) Não Encontrado(s)',
            'mensagem_usuario': 'CPF(s) não encontrado(s) no sistema',
            'sugestoes': [
                'Verifique se os CPFs estão corretos na planilha',
                'Confirme se o(s) aluno(s) existem no sistema Money',
                'Verifique se está na unidade correta (Alpha/CESS)',
                'Verifique a formatação dos CPFs'
            ]
        },
        
        # Erros de conexão/rede
        'conexao': {
            'padroes': ['connection', 'connect', 'unreachable', 'refused', 'failed to connect'],
            'titulo': '❌ Erro de Conexão',
            'mensagem_usuario': 'Não foi possível conectar ao servidor',
            'sugestoes': [
                'Verifique sua conexão com a internet',
                'Confirme se o servidor está online',
                'Verifique o firewall e permissões de rede'
            ]
        },
        
        # Erros de acesso ao arquivo
        'arquivo': {
            'padroes': ['file not found', 'arquivo não encontrado', 'path not found', 'caminho não existe', 'permission denied'],
            'titulo': '❌ Erro de Acesso ao Arquivo',
            'mensagem_usuario': 'Problema ao acessar o sistema Money',
            'sugestoes': [
                'Verifique se o Money está instalado corretamente',
                'Confirme o caminho da unidade selecionada',
                'Execute o programa como administrador'
            ]
        }
    }
    
    # Buscar o tipo de erro mais provável
    tipo_detectado = None
    
    # Primeiro verifica se é um caso de sucesso
    if any(palavra in erro_str for palavra in ['sucesso', 'success', 'processados', 'executado', '200']):
        return None
    
    for tipo, info in padroes_erro.items():
        for padrao in info['padroes']:
            if padrao in erro_str:
                tipo_detectado = tipo
                break
        if tipo_detectado:
            break
    
    # Se não detectou nenhum padrão específico
    if not tipo_detectado:
        # Se for timeout, tratar como um caso especial
        if 'timeout' in erro_str or 'timed out' in erro_str:
            return {
                'tipo': '⏰ Processamento em Andamento',
                'mensagem_usuario': 'A automação está demorando mais que o esperado',
                'descricao_tecnica': f"O servidor está processando sua solicitação. Isso é normal para múltiplos CPFs.\nErro técnico: {erro_original}",
                'sugestoes': [
                    'A automação pode continuar executando no servidor',
                    'Verifique o sistema Money para confirmar se os CPFs foram processados',
                    'Para muitos CPFs, o processamento pode levar vários minutos'
                ],
                'resposta_api': resposta_api
            }
        else:
            return {
                'tipo': '❌ CPF não encontrado.',
                'mensagem_usuario': 'Selecione a unidade correta',
                'descricao_tecnica': f"Erro original: {erro_original}",
                'sugestoes': [
                    'Tente novamente em alguns minutos',
                    'Reinicie o aplicativo Money',
                    'Contate o suporte técnico'
                ],
                'resposta_api': resposta_api
            }
    else:
        info_erro = padroes_erro[tipo_detectado]
        return {
            'tipo': info_erro['titulo'],
            'mensagem_usuario': info_erro['mensagem_usuario'],
            'descricao_tecnica': f"Erro original: {erro_original}",
            'sugestoes': info_erro['sugestoes'],
            'resposta_api': resposta_api
        }


def mostrar_resultado_bonito(parent, sucesso, titulo, resultado, erro_info=None):
    """Exibe uma janela personalizada com os resultados (sucesso ou erro)"""
    janela_resultado = ctk.CTkToplevel(parent)
    janela_resultado.title("Resultado da Automação")
    janela_resultado.geometry("500x500")
    janela_resultado.resizable(False, False)
    janela_resultado.transient(parent)
    janela_resultado.grab_set()
    
    # Centralizar na tela
    janela_resultado.update_idletasks()
    x = parent.winfo_x() + (parent.winfo_width() - janela_resultado.winfo_width()) // 2
    y = parent.winfo_y() + (parent.winfo_height() - janela_resultado.winfo_height()) // 2
    janela_resultado.geometry(f"+{x}+{y}")
    
    # Container principal
    container = ctk.CTkFrame(janela_resultado, corner_radius=15)
    container.pack(fill="both", expand=True, padx=20, pady=20)
    
    # Ícone e cores baseados no resultado
    if sucesso:
        icon = "✅"
        cor_titulo = "#2E8B57"
        cor_botao = "#2E8B57"
        cor_hover = "#228B22"
    else:
        if erro_info and 'Processamento em Andamento' in erro_info['tipo']:
            icon = "⏳"
            cor_titulo = "#FF8C00"
            cor_botao = "#FF8C00"
            cor_hover = "#FFA500"
        else:
            icon = "❌"
            cor_titulo = "#DC143C"
            cor_botao = "#DC143C"
            cor_hover = "#B22222"
    
    # Ícone
    icon_label = ctk.CTkLabel(container, text=icon, font=("Arial", 24))
    icon_label.pack(pady=(20, 10))
    
    # Título
    titulo_label = ctk.CTkLabel(container, text=titulo, 
                               font=("Arial", 18, "bold"), 
                               text_color=cor_titulo)
    titulo_label.pack(pady=(0, 15))
    
    # Se for erro, mostrar mensagem clara para o usuário
    if not sucesso and erro_info:
        mensagem_user_label = ctk.CTkLabel(container, 
                                         text=erro_info['mensagem_usuario'],
                                         font=("Arial", 14, "bold"),
                                         text_color=cor_titulo,
                                         wraplength=400)
        mensagem_user_label.pack(pady=(0, 10))
    
    # Frame para os detalhes
    frame_detalhes = ctk.CTkFrame(container, corner_radius=10)
    frame_detalhes.pack(fill="both", expand=True, padx=20, pady=10)
    
    # Processar o resultado
    texto_detalhes = ""
    
    if sucesso:
        if isinstance(resultado, dict):
            status = resultado.get('status', 'N/A')
            texto_detalhes += f"📊 Status: {status}\n\n"
            
            if 'tarefa' in resultado:
                texto_detalhes += f"🔧 Tarefa: {resultado['tarefa']}\n"
            
            if 'parametros' in resultado:
                params = resultado['parametros']
                if isinstance(params, list) and len(params) > 0:
                    texto_detalhes += f"📁 Unidade: {params[0].get('unidade', 'N/A')}\n"
                    texto_detalhes += f"🔢 CPFs Processados: {params[0].get('quantidade_cpfs', 0)}\n"
            
            if 'resultado' in resultado:
                res = resultado['resultado']
                texto_detalhes += f"\n📈 Status Execução: {res.get('status', 'N/A')}\n"
                
                processados = res.get('processados', [])
                texto_detalhes += f"✅ CPFs com Sucesso: {len(processados)}\n"
                if processados:
                    texto_detalhes += f"   └─ {', '.join(processados[:3])}"
                    if len(processados) > 3:
                        texto_detalhes += f" ... (+{len(processados)-3} mais)"
                    texto_detalhes += "\n"
                
                falhas = res.get('falhas', [])
                texto_detalhes += f"❌ CPFs com Falha: {len(falhas)}\n"
                if falhas:
                    texto_detalhes += f"   └─ {', '.join(falhas[:3])}"
                    if len(falhas) > 3:
                        texto_detalhes += f" ... (+{len(falhas)-3} mais)"
        
        else:
            texto_detalhes = f"📋 Resposta: {str(resultado)}"
    
    else:
        if erro_info:
            texto_detalhes += f"🚨 {erro_info['tipo']}\n\n"
            texto_detalhes += f"📝 Descrição:\n{erro_info['descricao_tecnica']}\n\n"
            
            texto_detalhes += "💡 O que fazer:\n"
            for sugestao in erro_info['sugestoes']:
                texto_detalhes += f"• {sugestao}\n"
            
            if erro_info.get('resposta_api'):
                texto_detalhes += f"\n🔍 Resposta da API:\n{erro_info['resposta_api']}"
    
    # Área de texto para detalhes
    textbox = ctk.CTkTextbox(frame_detalhes, 
                            width=400, 
                            height=250,
                            font=("Consolas", 11),
                            corner_radius=8)
    textbox.pack(fill="both", expand=True, padx=10, pady=10)
    textbox.insert("1.0", texto_detalhes)
    textbox.configure(state="disabled")
    
    # Botão OK
    btn_ok = ctk.CTkButton(container, 
                          text="Fechar", 
                          command=janela_resultado.destroy,
                          fg_color=cor_botao,
                          hover_color=cor_hover,
                          width=120,
                          height=35)
    btn_ok.pack(pady=20)


# Variáveis globais
arquivo_planilha = None
cpf_lista = []
caminho_access = None
usuario_global = ""
senha_global = ""
local_unidade = ""


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AutMoney - Strong Business School")
        self.geometry("400x550")
        self.resizable(False, False)

        # Container principal
        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True, padx=20, pady=20)

        self.logo = carregar_logo()

        # Mostrar tela de login inicialmente
        self.mostrar_tela_login()

    def mostrar_tela_login(self):
        # Limpar container
        for widget in self.container.winfo_children():
            widget.destroy()

        # Tela de Login
        titulo = ctk.CTkLabel(self.container, text="Tela de Login - AutMoney",
                              font=("Arial", 16, "bold"))
        titulo.pack(pady=20)

        frame_login = ctk.CTkFrame(self.container, corner_radius=10)
        frame_login.pack(pady=10, padx=20, fill="both", expand=True)

        ctk.CTkLabel(frame_login, text="Usuário:",
                     font=("Arial", 12)).pack(pady=(20, 5))
        self.entry_usuario = ctk.CTkEntry(frame_login, width=200)
        self.entry_usuario.pack(pady=5)

        ctk.CTkLabel(frame_login, text="Senha:",
                     font=("Arial", 12)).pack(pady=(10, 5))
        self.entry_senha = ctk.CTkEntry(frame_login, show="*", width=200)
        self.entry_senha.pack(pady=5)

        btn_login = ctk.CTkButton(frame_login, text="🔑 Login", width=100,
                                  command=self.verificar_login, fg_color="#1f538d")
        btn_login.pack(pady=20)

        logo_label = ctk.CTkLabel(self.container, image=self.logo, text="")
        logo_label.pack(pady=10)

    def set_botoes(self, habilitar: bool):
        if hasattr(self, 'btn_planilha'):
            estado = "normal" if habilitar else "disabled"
            self.btn_planilha.configure(state=estado)
            self.btn_verificar.configure(state=estado)
            self.btn_automatizar.configure(state=estado)
            if hasattr(self, 'btn_voltar'):
                self.btn_voltar.configure(state=estado)

    def mostrar_loader(self):
        #"""Loader moderno e compacto SEM fundo preto"""
        # Card do loader flutuante - sem overlay escuro
            self.loader_frame = ctk.CTkFrame(self.container, corner_radius=20,
                                       fg_color=("white", "#1E293B"), 
                                       width=280, height=160)  # Menor
            self.loader_frame.place(relx=0.5, rely=0.5, anchor="center")
            self.loader_frame.pack_propagate(False)
        
        # Ícone animado (menor)
            self.loader_icon = ctk.CTkLabel(self.loader_frame, text="⚡", 
                                      font=("Arial", 28),  # Menor
                                      text_color="#4A90E2")
            self.loader_icon.pack(pady=(20, 10))  # Menos padding
        
        # Texto principal
            self.loader_text = ctk.CTkLabel(self.loader_frame, 
                                      text="Processando...",
                                      font=("Segoe UI", 14, "bold"))  # Fonte menor
            self.loader_text.pack()
        
        # Dots animados (menores)
            self.dots_label = ctk.CTkLabel(self.loader_frame, text="●○○",
                                     font=("Arial", 18),  # Menor
                                     text_color="#4A90E2")
            self.dots_label.pack(pady=5)  # Menos padding
        
        # Barra de progresso sutil
            self.progress_bar = ctk.CTkProgressBar(self.loader_frame, 
                                             height=2,  # Mais fina
                                             progress_color="#4A90E2",
                                             fg_color=("#F1F5F9", "#374151"))
            self.progress_bar.pack(pady=10, padx=30, fill="x")  # Menos padding
            self.progress_bar.set(0)
            self.animar_progresso()
        
        # Iniciar animações
            self.animar_icon()
            self.animar_dots()


    def animar_icon(self):
        """Anima o ícone do loader"""
        if hasattr(self, 'loader_icon'):
            icons = ["⚡", "✨", "🌟", "💫"]
            current_icon = self.loader_icon.cget("text")
            next_index = (icons.index(current_icon) + 1) % len(icons) if current_icon in icons else 0
            self.loader_icon.configure(text=icons[next_index])
            self.after(800, self.animar_icon)

    def animar_dots(self):
        """Anima os dots do loader"""
        if hasattr(self, 'dots_label'):
            dots_states = ["●○○", "○●○", "○○●", "○●○"]
            current_text = self.dots_label.cget("text")
            next_index = (dots_states.index(current_text) + 1) % len(dots_states) if current_text in dots_states else 0
            self.dots_label.configure(text=dots_states[next_index])
            self.after(400, self.animar_dots)

    def animar_progresso(self):
        """Anima a barra de progresso"""
        if hasattr(self, 'progress_bar'):
            current_progress = self.progress_bar.get()
            if current_progress >= 0.9:
                self.progress_bar.set(0)
            else:
                self.progress_bar.set(current_progress + 0.05)
            self.after(200, self.animar_progresso)

    def esconder_loader(self):
    #""Remove o loader da tela"""
        if hasattr(self, "loader_frame"):
            self.loader_frame.destroy()

    def verificar_login(self):
        usuario = self.entry_usuario.get()
        senha = self.entry_senha.get()

        global usuario_global, senha_global
        usuario_global = usuario
        senha_global = senha

        self.mostrar_tela_selecao()

    def mostrar_tela_selecao(self):
        for widget in self.container.winfo_children():
            widget.destroy()

        titulo = ctk.CTkLabel(self.container, text="Selecione a Unidade",
                              font=("Arial", 20, "bold"))
        titulo.pack(pady=20)

        btn_alpha = ctk.CTkButton(self.container, text="Alpha", width=150,
                                   command=lambda: self.selecionar_unidade("Alpha"),
                                   fg_color="#1f538d")
        btn_alpha.pack(pady=10)

        btn_cess = ctk.CTkButton(self.container, text="CESS", width=150,
                                 command=lambda: self.selecionar_unidade("CESS"),
                                 fg_color="#1f538d")
        btn_cess.pack(pady=10)

        logo_label = ctk.CTkLabel(self.container, image=self.logo, text="")
        logo_label.pack(pady=20)

    def selecionar_unidade(self, unidade):
        global caminho_access, local_unidade
        if unidade == "Alpha":
            caminho_access = r"C:\money\alpha\Mon2016.accdr"
            local_unidade = "Alpha"
        elif unidade == "CESS":
            caminho_access = r"C:\money\cess2\Mon2016.accdr"
            local_unidade = "CESS"

        self.mostrar_tela_principal()

    def mostrar_tela_principal(self):
        for widget in self.container.winfo_children():
            widget.destroy()

        self.title("Automação - Strong Business School")
        self.geometry("380x520")

        # Header com gradiente visual
        header_frame = ctk.CTkFrame(self.container, height=100, corner_radius=0,
                                   fg_color="#1f538d")
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)
        
        ctk.CTkLabel(header_frame, text="Alteração de carteira - PEFI", 
                    font=("Segoe UI", 20, "bold"), text_color="white").pack(pady=15)
        ctk.CTkLabel(header_frame, text="Automação Money - Strong FGV",
                    font=("Segoe UI", 11), text_color="#e3f2fd").pack()

        # Container dos botões
        main_frame = ctk.CTkFrame(self.container, corner_radius=15)
        main_frame.pack(pady=20, padx=20, fill="both", expand=True)

        # Função para criar botões estilizados
        def criar_botao_moderno(texto, comando, cor, estado="normal", emoji="📄"):
            return ctk.CTkButton(
                main_frame,
                text=f"   {emoji}  {texto}",
                command=comando,
                state=estado,
                fg_color=cor,
                hover_color=self.escurecer_cor(cor),
                height=42,
                font=("Segoe UI", 12),
                corner_radius=8,
                anchor="w"
            )

        # Botões
        self.btn_planilha = criar_botao_moderno(
            "Anexar Planilha", self.anexar_planilha, "#4A90E2", "normal", "📂"
        )
        self.btn_planilha.pack(pady=8, padx=15, fill="x")

        self.btn_verificar = criar_botao_moderno(
            "Verificar Dados", self.verificar, "#6c757d", "disabled", "✅"
        )
        self.btn_verificar.pack(pady=8, padx=15, fill="x")

        self.btn_automatizar = criar_botao_moderno(
            "Executar Automação", self.enviar_para_api, "#6c757d", "disabled", "⚙️"
        )
        self.btn_automatizar.pack(pady=8, padx=15, fill="x")

        # Espaçamento
        ctk.CTkLabel(main_frame, text="", height=10).pack()

        # Botão voltar estilo link
        self.btn_voltar = ctk.CTkButton(
            main_frame,
            text="↩️  Voltar para Unidades",
            command=self.mostrar_tela_selecao,
            fg_color="transparent",
            hover_color="#f8f9fa",
            height=38,
            font=("Segoe UI", 11),
            corner_radius=6,
            border_width=1,
            border_color="#e9ecef",
            text_color="#6c757d"
        )
        self.btn_voltar.pack(pady=5, padx=15, fill="x")

        # Logo no final
        logo_label = ctk.CTkLabel(self.container, image=self.logo, text="")
        logo_label.pack(pady=15)

    def escurecer_cor(self, cor, fator=0.8):
        """Escurece uma cor hexadecimal"""
        if cor.startswith('#'):
            cor = cor[1:]
        r = int(cor[0:2], 16)
        g = int(cor[2:4], 16)
        b = int(cor[4:6], 16)
        r = int(r * fator)
        g = int(g * fator)
        b = int(b * fator)
        return f"#{r:02x}{g:02x}{b:02x}"

    def anexar_planilha(self):
        global arquivo_planilha
        arquivo_planilha = filedialog.askopenfilename(
            filetypes=[("Planilhas Excel", "*.xlsx;*.xls")])
        if arquivo_planilha:
            self.btn_verificar.configure(state="normal", fg_color="#10B981", hover_color="#ECFDF5")

    def verificar(self):
        global cpf_lista
        try:
            df = pd.read_excel(arquivo_planilha)
            if "CPF" not in df.columns:
                messagebox.showerror("Erro", "A planilha não contém a coluna 'CPF'.")
                return

            cpf_lista = df["CPF"].dropna().astype(str).str.lower().tolist()
            messagebox.showinfo("Sucesso", f"Foram carregados {len(cpf_lista)} CPFs.")
            self.btn_automatizar.configure(state="normal", fg_color="#F59E0B", hover_color="#FFFBEB")

            self.dados_json = gerar_json(
                usuario_global, senha_global, caminho_access, cpf_lista)

        except Exception as e:
            messagebox.showerror("Erro ao ler planilha", str(e))

    def enviar_para_api(self):
        self.set_botoes(False)
        self.mostrar_loader()

        def tarefa():
            url_api = "http://10.0.1.125:5110/executar"
            try:
                headers = {"Content-Type": "application/json"}
                response = requests.post(
                    url_api, json=self.dados_json, headers=headers, timeout=300)

                if response.status_code == 200:
                    resultado = response.json()
                    
                    # DEBUG: Mostrar resposta completa para análise
                    print("RESPOSTA COMPLETA DA API:")
                    print(resultado)
                    print("Tipo do resultado:", type(resultado))
                    
                    if isinstance(resultado, dict):
                        # Verifica se há resultado interno
                        if 'resultado' in resultado:
                            resultado_interno = resultado['resultado']
                            
                            # Verifica se há CPFs com falha (não encontrados)
                            if isinstance(resultado_interno, dict):
                                falhas = resultado_interno.get('falhas', [])
                                processados = resultado_interno.get('processados', [])
                                
                                # Se há falhas E nenhum processado com sucesso, considera como erro
                                if falhas and not processados:
                                    # Todos os CPFs falharam - erro de CPF não encontrado
                                    mensagem_erro = f"CPFs não encontrados: {', '.join(falhas[:3])}{'...' if len(falhas) > 3 else ''}"
                                    erro_info = analisar_erro(mensagem_erro, resultado)
                                    
                                    self.after(0, lambda: [
                                        self.set_botoes(True),
                                        self.esconder_loader(),
                                        mostrar_resultado_bonito(self, False, erro_info['tipo'], resultado, erro_info)
                                    ])
                                elif falhas and processados:
                                    # Alguns CPFs falharam, outros deram certo - mostra como sucesso parcial
                                    self.after(0, lambda: [
                                        self.set_botoes(True),
                                        self.esconder_loader(),
                                        mostrar_resultado_bonito(self, True, "✅ Automação Concluída com Sucesso Parcial", resultado)
                                    ])
                                elif not falhas and processados:
                                    # Todos os CPFs foram processados com sucesso
                                    self.after(0, lambda: [
                                        self.set_botoes(True),
                                        self.esconder_loader(),
                                        mostrar_resultado_bonito(self, True, "✅ Automação Concluída com Sucesso!", resultado)
                                    ])
                                else:
                                    # Caso onde não há nem falhas nem processados - situação estranha
                                    if resultado_interno.get('status') == 'erro':
                                        mensagem_erro = resultado_interno.get('mensagem', 'Erro desconhecido na execução')
                                        erro_info = analisar_erro(mensagem_erro, resultado)
                                        self.after(0, lambda: [
                                            self.set_botoes(True),
                                            self.esconder_loader(),
                                            mostrar_resultado_bonito(self, False, erro_info['tipo'], resultado, erro_info)
                                        ])
                                    else:
                                        self.after(0, lambda: [
                                            self.set_botoes(True),
                                            self.esconder_loader(),
                                            mostrar_resultado_bonito(self, True, "✅ Automação Concluída com Sucesso!", resultado)
                                        ])
                            else:
                                # Formato inesperado do resultado interno
                                self.after(0, lambda: [
                                    self.set_botoes(True),
                                    self.esconder_loader(),
                                    mostrar_resultado_bonito(self, True, "✅ Automação Concluída com Sucesso!", resultado)
                                ])
                        else:
                            # Não há resultado interno - formato diferente
                            if resultado.get('status') == 'erro' or 'error' in str(resultado).lower():
                                mensagem_erro = resultado.get('mensagem', str(resultado))
                                erro_info = analisar_erro(mensagem_erro, resultado)
                                
                                if erro_info:
                                    self.after(0, lambda: [
                                        self.set_botoes(True),
                                        self.esconder_loader(),
                                        mostrar_resultado_bonito(self, False, erro_info['tipo'], resultado, erro_info)
                                    ])
                                else:
                                    self.after(0, lambda: [
                                        self.set_botoes(True),
                                        self.esconder_loader(),
                                        mostrar_resultado_bonito(self, True, "✅ Automação Concluída com Sucesso!", resultado)
                                    ])
                            else:
                                self.after(0, lambda: [
                                    self.set_botoes(True),
                                    self.esconder_loader(),
                                    mostrar_resultado_bonito(self, True, "✅ Automação Concluída com Sucesso!", resultado)
                                ])
                    else:
                        # Resposta não é um dicionário
                        self.after(0, lambda: [
                            self.set_botoes(True),
                            self.esconder_loader(),
                            mostrar_resultado_bonito(self, True, "✅ Automação Concluída com Sucesso!", resultado)
                        ])

                else:
                    # Erro HTTP
                    erro_info = analisar_erro(f"HTTP {response.status_code}", response.text)
                    self.after(0, lambda: [
                        self.set_botoes(True),
                        self.esconder_loader(),
                        mostrar_resultado_bonito(self, False, erro_info['tipo'], None, erro_info)
                    ])

            except requests.exceptions.ConnectionError as e:
                erro_info = analisar_erro(e)
                self.after(0, lambda: [
                    self.set_botoes(True),
                    self.esconder_loader(),
                    mostrar_resultado_bonito(self, False, erro_info['tipo'], None, erro_info)
                ])

            except requests.exceptions.Timeout as e:
                erro_info = analisar_erro(e)
                self.after(0, lambda: [
                    self.set_botoes(True),
                    self.esconder_loader(),
                    mostrar_resultado_bonito(self, False, erro_info['tipo'], None, erro_info)
                ])

            except Exception as e:
                erro_info = analisar_erro(e)
                self.after(0, lambda: [
                    self.set_botoes(True),
                    self.esconder_loader(),
                    mostrar_resultado_bonito(self, False, erro_info['tipo'], None, erro_info)
                ])

        threading.Thread(target=tarefa, daemon=True).start()


# Configuração do tema
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

# Iniciar aplicação
if __name__ == "__main__":
    app = App()
    app.mainloop()