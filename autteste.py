import customtkinter as ctk
from tkinter import filedialog, messagebox
import pandas as pd
from pywinauto import Application
from pywinauto.keyboard import send_keys
import time
from PIL import Image


# carregar logo
def carregar_logo():
    try:
        return ctk.CTkImage(light_image=Image.open("logostrong.png"), size=(80, 80))
    except FileNotFoundError:
        return ctk.CTkImage(light_image=Image.new('RGB', (80, 80), color='gray'), size=(80, 80))


# Variáveis globais
arquivo_planilha = None
cpf_lista = []
caminho_access = None


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AutMoney - Strong Business School")
        self.geometry("400x450")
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

    def verificar_login(self):
        # Captura os valores digitados
        usuario = self.entry_usuario.get()
        senha = self.entry_senha.get()

        # Criar variavel global para usar em qualquer lugar
        global usuario_global, senha_global
        usuario_global = usuario
        senha_global = senha

        # if usuario.lower() == "financeiro" and senha.lower() == "financeiro":
        self.mostrar_tela_selecao()
        # else:
        #     messagebox.showerror("Erro", "Usuário ou senha incorretos!")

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
        global caminho_access
        if unidade == "Alpha":
            caminho_access = r"C:\money\alpha\Mon2016.accdr"
        elif unidade == "CESS":
            caminho_access = r"C:\money\Cess\Mon2016.accdr"

        self.mostrar_tela_principal()

    def mostrar_tela_principal(self):
        # Limpar container
        for widget in self.container.winfo_children():
            widget.destroy()

        # Tela Principal
        self.title("Automação Access")
        self.geometry("400x450")  # Aumentei a altura para caber o botão Voltar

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
                                             command=self.automatizar, state="disabled", fg_color="gray")
        self.btn_automatizar.pack(pady=15)

        # Botão Voltar - pequeno e na parte inferior
        btn_voltar = ctk.CTkButton(self.container, text="↩️ Voltar",
                                   command=self.mostrar_tela_selecao,
                                   width=100, height=30,  # Tamanho menor
                                   fg_color="#c73825", hover_color="#BE0C0C")
        btn_voltar.pack(pady=10)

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
        except Exception as e:
            messagebox.showerror("Erro ao ler planilha", str(e))

    def automatizar(self):

        try:
            if not cpf_lista:
                messagebox.showerror("Erro", "Nenhum CPF carregado ainda!")
                return

            # Abrir Access
            app = Application(backend="uia").start(
                fr'"C:\Program Files\Microsoft Office\root\Office16\MSACCESS.EXE" /runtime "{caminho_access}"'
            )
            dlg = app.window(title_re=".*Access.*")

            # Login
            # usuariomoney = self.entry_usuario.get()
            # senhamoney = self.entry_senha.get()
            dlg["UsuárioEdit"].type_keys(usuario_global)
            time.sleep(0.5)
            send_keys('{ENTER}')
            dlg["SenhaEdit"].type_keys(senha_global)
            dlg["Continuar"].click()
            time.sleep(0.5)

            primeiro = True

            while cpf_lista:
                cpf_atual = cpf_lista.pop(0)
                print(f"Processando CPF: {cpf_atual}")

                main_dlg = app.window(title_re=".*Access.*")

                if primeiro:
                    main_dlg["Contas a Receber"].click()
                    time.sleep(0.2)
                    primeiro = False

                main_dlg["Transferencia entre Carteiras"].click()
                time.sleep(0.2)

                main_dlg["SELCRI Grupo de opções, Sómente as de uma Firma"].click()
                time.sleep(0.2)

                main_dlg["<<<"].click()
                time.sleep(0.2)

                send_keys('{TAB}')
                time.sleep(0.1)
                send_keys('{TAB}')
                time.sleep(0.1)
                send_keys('{TAB}')
                time.sleep(0.3)

                send_keys(cpf_atual)
                time.sleep(0.2)
                send_keys('{ENTER}')
                time.sleep(0.1)

                main_dlg["Continua"].click()
                time.sleep(0.1)

                main_dlg["Marca todasButton"].click()
                time.sleep(0.1)

                main_dlg["Continua"].click()
                time.sleep(0.1)

                main_dlg["Detalhe0 Seção, Sair"].click()
                time.sleep(0.1)

            messagebox.showinfo(
                "Sucesso", "Automação concluída para todos os CPFs!")

        except Exception as e:
            messagebox.showerror("Erro na automação", str(e))
            print(str(e))


# Configuração do tema
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

# Iniciar aplicação
if __name__ == "__main__":
    app = App()
    app.mainloop()
