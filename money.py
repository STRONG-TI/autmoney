import customtkinter as ctk
from tkinter import filedialog, messagebox
import pandas as pd
import time
from PIL import Image, ImageTk, ImageSequence
import json
import os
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


def mostrar_resultado_bonito(parent, sucesso, titulo, resultado, erro=None):
    """Exibe uma janela personalizada com os resultados (sucesso ou erro)"""
    janela_resultado = ctk.CTkToplevel(parent)
    janela_resultado.title("Resultado da Automação")
    janela_resultado.geometry("500x450")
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
        cor_titulo = "#2E8B57"  # Verde
        cor_botao = "#2E8B57"
        cor_hover = "#228B22"
    else:
        icon = "❌"
        cor_titulo = "#DC143C"  # Vermelho
        cor_botao = "#DC143C"
        cor_hover = "#B22222"
    
    # Ícone
    icon_label = ctk.CTkLabel(container, text=icon, font=("Arial", 24))
    icon_label.pack(pady=(20, 10))
    
    # Título
    titulo_label = ctk.CTkLabel(container, text=titulo, 
                               font=("Arial", 18, "bold"), 
                               text_color=cor_titulo)
    titulo_label.pack(pady=(0, 20))
    
    # Frame para os detalhes
    frame_detalhes = ctk.CTkFrame(container, corner_radius=10)
    frame_detalhes.pack(fill="both", expand=True, padx=20, pady=10)
    
    # Processar o resultado
    texto_detalhes = ""
    
    if sucesso:
        if isinstance(resultado, dict):
            status = resultado.get('status', 'N/A')
            texto_detalhes += f"📊 Status: {status}\n\n"
            
            # Informações da tarefa
            if 'tarefa' in resultado:
                texto_detalhes += f"🔧 Tarefa: {resultado['tarefa']}\n"
            
            # Parâmetros
            if 'parametros' in resultado:
                params = resultado['parametros']
                if isinstance(params, list) and len(params) > 0:
                    texto_detalhes += f"📁 Unidade: {params[0].get('unidade', 'N/A')}\n"
                    texto_detalhes += f"🔢 CPFs Processados: {params[0].get('quantidade_cpfs', 0)}\n"
            
            # Resultado detalhado
            if 'resultado' in resultado:
                res = resultado['resultado']
                texto_detalhes += f"\n📈 Status Execução: {res.get('status', 'N/A')}\n"
                
                # CPFs processados
                processados = res.get('processados', [])
                texto_detalhes += f"✅ CPFs com Sucesso: {len(processados)}\n"
                if processados:
                    texto_detalhes += f"   └─ {', '.join(processados[:3])}"
                    if len(processados) > 3:
                        texto_detalhes += f" ... (+{len(processados)-3} mais)"
                    texto_detalhes += "\n"
                
                # Falhas
                falhas = res.get('falhas', [])
                texto_detalhes += f"❌ CPFs com Falha: {len(falhas)}\n"
                if falhas:
                    texto_detalhes += f"   └─ {', '.join(falhas[:3])}"
                    if len(falhas) > 3:
                        texto_detalhes += f" ... (+{len(falhas)-3} more)"
        
        else:
            texto_detalhes = f"📋 Resposta: {str(resultado)}"
    
    else:
        # Exibição de erro
        texto_detalhes += f"🚨 Tipo de Erro: {erro.get('tipo', 'Erro desconhecido')}\n\n"
        texto_detalhes += f"📝 Descrição:\n{erro.get('descricao', 'Nenhuma descrição disponível')}\n\n"
        
        # Detalhes técnicos (se disponíveis)
        if 'detalhes' in erro:
            texto_detalhes += f"🔍 Detalhes Técnicos:\n{erro['detalhes']}\n\n"
        
        # Sugestões de solução
        texto_detalhes += "💡 Sugestões:\n"
        texto_detalhes += "• Verifique usuário e senha\n"
        texto_detalhes += "• Confirme o acesso ao sistema\n"
        texto_detalhes += "• Verifique a conexão com a rede\n"
        texto_detalhes += "• Contate o suporte técnico se o problema persistir"
    
    # Área de texto para detalhes
    textbox = ctk.CTkTextbox(frame_detalhes, 
                            width=400, 
                            height=220,
                            font=("Consolas", 11 if not sucesso else 12),
                            corner_radius=8)
    textbox.pack(fill="both", expand=True, padx=10, pady=10)
    textbox.insert("1.0", texto_detalhes)
    textbox.configure(state="disabled")  # Torna read-only
    
    # Botão OK
    btn_ok = ctk.CTkButton(container, 
                          text="Fechar", 
                          command=janela_resultado.destroy,
                          fg_color=cor_botao,
                          hover_color=cor_hover,
                          width=120,
                          height=35)
    btn_ok.pack(pady=20)


arquivo_planilha = None
cpf_lista = []
caminho_access = None


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AutMoney - Strong Business School")
        self.geometry("400x550")
        self.resizable(False, False)

        # Container principal
        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True)

        self.logo = carregar_logo()

        # Mostrar tela de login inicialmente
        self.mostrar_tela_login()

    def mostrar_tela_login(self):
        # Limpar container
        for widget in self.container.winfo_children():
            widget.destroy()

        # Tela de Login
        titulo = ctk.CTkLabel(self.container, text="Tela de Login - AutMoney",
                              font=("Arial", 15, "bold"))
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
        estado = "normal" if habilitar else "disabled"
        self.btn_planilha.configure(state=estado)
        self.btn_verificar.configure(state=estado)
        self.btn_automatizar.configure(state=estado)
        self.btn_voltar.configure(state=estado)

    def mostrar_loader(self):
        """Mostra um GIF animado e texto de aguarde"""
        self.loader_frame = ctk.CTkFrame(self.container, corner_radius=10)
        self.loader_frame.pack(pady=10)

        self.loader_label = ctk.CTkLabel(
            self.loader_frame, text="Aguarde, API sendo processada...")
        self.loader_label.pack(pady=5)

        # Carregar GIF como CTkImage
        self.gif_frames = self.carregar_gif_como_ctkimage("loading.gif", size=(50, 50))
        self.gif_index = 0

        self.gif_label = ctk.CTkLabel(self.loader_frame, text="", image=self.gif_frames[0])
        self.gif_label.pack()

        self.animar_gif()

    def carregar_gif_como_ctkimage(self, caminho_gif, size=(50, 50)):
        """Carrega um GIF e converte cada frame para CTkImage"""
        try:
            gif = Image.open(caminho_gif)
            frames = []
            for frame in ImageSequence.Iterator(gif):
                # Redimensiona o frame e converte para CTkImage
                frame_resized = frame.copy().resize(size)
                ctk_frame = ctk.CTkImage(light_image=frame_resized, size=size)
                frames.append(ctk_frame)
            return frames
        except Exception as e:
            print(f"Erro ao carregar GIF: {e}")
            # Retorna uma imagem padrão em caso de erro
            default_image = ctk.CTkImage(light_image=Image.new('RGB', size, color='gray'), size=size)
            return [default_image]

    def animar_gif(self):
        """Atualiza o frame do gif"""
        if hasattr(self, 'gif_frames') and hasattr(self, 'gif_label'):
            self.gif_label.configure(image=self.gif_frames[self.gif_index])
            self.gif_index = (self.gif_index + 1) % len(self.gif_frames)
            self.after(100, self.animar_gif)  # 100ms entre os frames

    def esconder_loader(self):
        """Remove o GIF da tela"""
        if hasattr(self, "loader_frame"):
            self.loader_frame.destroy()
        # Para a animação removendo referências
        if hasattr(self, 'gif_frames'):
            del self.gif_frames
        if hasattr(self, 'gif_label'):
            del self.gif_label

    def verificar_login(self):
        # Captura os valores digitados
        usuario = self.entry_usuario.get()
        senha = self.entry_senha.get()

        # Criar variavel global para usar em qualquer lugar
        global usuario_global, senha_global
        usuario_global = usuario
        senha_global = senha

        self.mostrar_tela_selecao()

    def mostrar_tela_selecao(self):
        # Limpar container
        for widget in self.container.winfo_children():
            widget.destroy()

        # Tela de Seleção
        titulo = ctk.CTkLabel(self.container, text="Selecione a Unidade",
                              font=("Arial", 20, "bold"))
        titulo.pack(pady=20)

        btn_osasco = ctk.CTkButton(self.container, text="Alpha", width=150,
                                   command=lambda: self.selecionar_unidade(
                                       "Alpha"),
                                   fg_color="#1f538d")
        btn_osasco.pack(pady=10)

        btn_cess = ctk.CTkButton(self.container, text="CESS", width=150,
                                 command=lambda: self.selecionar_unidade(
                                     "CESS"),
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
        # Limpar container
        for widget in self.container.winfo_children():
            widget.destroy()

        # Tela Principal
        self.title("Automação Access")
        self.geometry("400x450")

        titulo = ctk.CTkLabel(self.container, text="Automação Money - Serasa",
                              font=("Arial", 20, "bold"))
        titulo.pack(pady=20)

        self.btn_planilha = ctk.CTkButton(self.container, text="📂 Anexar Planilha",
                                          command=self.anexar_planilha, fg_color="#1f538d")
        self.btn_planilha.pack(pady=10)

        self.btn_verificar = ctk.CTkButton(self.container, text="✅ Verificar",
                                           command=self.verificar, state="disabled", fg_color="gray")
        self.btn_verificar.pack(pady=10)

        self.btn_automatizar = ctk.CTkButton(self.container, text="⚙️ Realizar Automação",
                                             command=self.enviar_para_api, state="disabled", fg_color="gray")
        self.btn_automatizar.pack(pady=15)

        # Botão Voltar - pequeno e na parte inferior
        self.btn_voltar = ctk.CTkButton(self.container, text="↩️ Voltar",
                                        command=self.mostrar_tela_selecao,
                                        width=100, height=30,
                                        fg_color="#c73825", hover_color="#BE0C0C")
        self.btn_voltar.pack(pady=10)

        logo_label = ctk.CTkLabel(self.container, image=self.logo, text="")
        logo_label.pack(pady=10)

    def anexar_planilha(self):
        global arquivo_planilha
        arquivo_planilha = filedialog.askopenfilename(
            filetypes=[("Planilhas Excel", "*.xlsx;*.xls")])
        if arquivo_planilha:
            self.btn_verificar.configure(state="normal", fg_color="green")

    def verificar(self):
        global cpf_lista
        try:
            df = pd.read_excel(arquivo_planilha)
            if "CPF" not in df.columns:
                messagebox.showerror(
                    "Erro", "A planilha não contém a coluna 'CPF'.")
                return

            cpf_lista = df["CPF"].dropna().astype(str).str.lower().tolist()
            messagebox.showinfo(
                "Sucesso", f"Foram carregados {len(cpf_lista)} CPFs.")
            self.btn_automatizar.configure(state="normal", fg_color="orange")

            self.dados_json = gerar_json(
                usuario_global, senha_global, caminho_access, cpf_lista)
            print(self.dados_json)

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
                    url_api, json=self.dados_json, headers=headers)

                if response.status_code == 200:
                    resultado = response.json()
                    
                    # Verifica se houve erro interno na execução (como usuário/senha incorretos)
                    if isinstance(resultado, dict) and 'resultado' in resultado:
                        resultado_interno = resultado['resultado']
                        if isinstance(resultado_interno, dict) and resultado_interno.get('status') == 'erro':
                            # Erro interno da automação (usuário/senha, etc)
                            erro_info = {
                                'tipo': 'Erro na Execução da Automação',
                                'descricao': resultado_interno.get('mensagem', 'Erro durante a execução da automação'),
                                'detalhes': str(resultado_interno)
                            }
                            self.after(0, lambda: [
                                self.set_botoes(True),
                                self.esconder_loader(),
                                mostrar_resultado_bonito(self, False, "❌ Automação Apresentou Erro", resultado, erro_info)
                            ])
                        else:
                            # Sucesso
                            self.after(0, lambda: [
                                self.set_botoes(True),
                                self.esconder_loader(),
                                mostrar_resultado_bonito(self, True, "✅ Automação Concluída com Sucesso!", resultado)
                            ])
                    else:
                        # Formato inesperado, mas status 200
                        self.after(0, lambda: [
                            self.set_botoes(True),
                            self.esconder_loader(),
                            mostrar_resultado_bonito(self, True, "✅ Automação Concluída com Sucesso!", resultado)
                        ])

                else:
                    # Erro HTTP (status code diferente de 200)
                    erro_info = {
                        'tipo': f'Erro HTTP {response.status_code}',
                        'descricao': 'Falha na comunicação com o servidor',
                        'detalhes': response.text
                    }
                    self.after(0, lambda: [
                        self.set_botoes(True),
                        self.esconder_loader(),
                        mostrar_resultado_bonito(self, False, "❌ Erro na Comunicação", None, erro_info)
                    ])

            except requests.exceptions.ConnectionError:
                erro_info = {
                    'tipo': 'Erro de Conexão',
                    'descricao': 'Não foi possível conectar ao servidor',
                    'detalhes': 'Verifique se o servidor está online e acessível'
                }
                self.after(0, lambda: [
                    self.set_botoes(True),
                    self.esconder_loader(),
                    mostrar_resultado_bonito(self, False, "❌ Erro de Conexão", None, erro_info)
                ])

            except Exception as e:
                erro_info = {
                    'tipo': 'Erro Inesperado',
                    'descricao': 'Ocorreu um erro inesperado durante a execução',
                    'detalhes': str(e)
                }
                self.after(0, lambda: [
                    self.set_botoes(True),
                    self.esconder_loader(),
                    mostrar_resultado_bonito(self, False, "❌ Erro Inesperado", None, erro_info)
                ])

        threading.Thread(target=tarefa, daemon=True).start()


# Configuração do tema
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

# Iniciar aplicação
if __name__ == "__main__":
    app = App()
    app.mainloop()