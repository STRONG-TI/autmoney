import customtkinter as ctk
from tkinter import filedialog, messagebox
import pandas as pd
from pywinauto import Application
from pywinauto.keyboard import send_keys
import time
from PIL import Image

# Config. Logo app
logo_image = ctk.CTkImage(light_image=Image.open(
    "logostrong.png"), size=(80, 80))

# Variáveis globais
arquivo_planilha = None
nomes_lista = []
caminho_access = r"C:\money\alpha\Mon2016.accdr"

# Função para anexar planilha


def anexar_planilha():
    global arquivo_planilha
    arquivo_planilha = filedialog.askopenfilename(
        filetypes=[("Planilhas Excel", "*.xlsx;*.xls")])
    if arquivo_planilha:
        btn_verificar.configure(state="normal", fg_color="green")

# Função para verificar planilha


def verificar():
    global cpf_lista
    try:
        df = pd.read_excel(arquivo_planilha)
        if "NOME" not in df.columns:
            messagebox.showerror(
                "Erro", "A planilha não contém a coluna 'NOME'.")
            return

        # Transformar nomes em lowercase
        cpf_lista = df["CPF"].dropna().astype(str).str.lower().tolist()
        messagebox.showinfo(
            "Sucesso", f"Foram carregados {len(cpf_lista)} alunos.")
        btn_automatizar.configure(state="normal", fg_color="orange")
        # print(cpf_lista)
    except Exception as e:
        messagebox.showerror("Erro ao ler planilha", str(e))

# Função de automação com pywinauto


def automatizar():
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
        dlg["UsuárioEdit"].type_keys("ENZOGASP")
        time.sleep(0.5)
        send_keys('{ENTER}')
        dlg["SenhaEdit"].type_keys("ENZOGASP")
        dlg["Continuar"].click()
        time.sleep(0.5)

        primeiro = True  # Flag para tratar o primeiro CPF

        while cpf_lista:
            cpf_atual = cpf_lista.pop(0)
            print(f"Processando CPF: {cpf_atual}")

            main_dlg = app.window(title_re=".*Access.*")

            if primeiro:
                # Só na primeira execução
                main_dlg["Contas a Receber"].click()
                time.sleep(0.2)

                primeiro = False  # A partir do próximo CPF, não clicar mais nesse botão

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


# ----------------- Interface CustomTkinter ----------------- #
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

root = ctk.CTk()
root.title("Automação Access")
root.geometry("400x325")
root.resizable(False, False)

titulo = ctk.CTkLabel(root, text="Automação Money - Serasa",
                      font=("Arial", 20, "bold"))
titulo.pack(pady=20)

btn_planilha = ctk.CTkButton(

    root, text="📂 Anexar Planilha", command=anexar_planilha, fg_color="#1f538d")
btn_planilha.pack(pady=10)

btn_verificar = ctk.CTkButton(
    root, text="✅ Verificar", command=verificar, state="disabled", fg_color="gray")
btn_verificar.pack(pady=10)

btn_automatizar = ctk.CTkButton(
    root, text="⚙️ Realizar Automação", command=automatizar, state="disabled", fg_color="gray")
btn_automatizar.pack(pady=25)


logo_label = ctk.CTkLabel(root, image=logo_image, text="")
logo_label.pack(pady=(0, 10))

root.mainloop()
