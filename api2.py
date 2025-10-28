from fastapi import FastAPI, status, HTTPException
from pydantic import BaseModel, Field
from typing import List
import uvicorn
from pywinauto import Application
from pywinauto.keyboard import send_keys
import time
import re
from datetime import datetime

app = FastAPI(title="API Automação Access")


class ExecRequest(BaseModel):
    usuario: str
    senha: str
    unidade: str
    cpfs: List[str]


def automatizar(usuario: str, senha: str, caminho_access: str, cpf_lista: List[str]):

    if not cpf_lista:
        return {"status": "erro", "msg": "Nenhum CPF fornecido"}

    access_app = None
    try:
        access_app = Application(backend="uia").start(
            fr'"C:\Program Files\Microsoft Office\root\Office16\MSACCESS.EXE" /runtime "{caminho_access}"'
        )
        dlg = access_app.window(title_re=".*Access.*")


        time.sleep(2.0)
        dlg["UsuárioEdit"].type_keys(usuario)
        time.sleep(0.5)
        send_keys('{ENTER}')
        dlg["SenhaEdit"].type_keys(senha)
        dlg["Continuar"].click()
        time.sleep(0.5)

        primeiro = True
        processados = []
        falhas = []

        while cpf_lista:
            cpf_atual = cpf_lista.pop(0)
            print(f"Processando CPF: {cpf_atual}")

            main_dlg = access_app.window(title_re=".*Access.*")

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
            processados.append(cpf_atual)

        return {"status": "sucesso", "processados": processados, "falhas": falhas}

    except Exception as e:
        return {"status": "erro", "mensagem": str(e)}

    finally:
        try:
            if access_app:
                access_app.kill()
        except Exception:
            pass


@app.post("/executar", status_code=status.HTTP_200_OK)
def executar_automacao(req: ExecRequest):

    print("[API] Recebido:", req.model_dump())

    cpfs_formatados = req.cpfs

    if not cpfs_formatados:
        raise HTTPException(
            status_code=400, detail="Lista de CPFs vazia ou inválida")

    resultado = automatizar(
        usuario=req.usuario,
        senha=req.senha,
        caminho_access=req.unidade,
        cpf_lista=cpfs_formatados
    )

    return {
        "status": "recebido",
        "tarefa": "executar_transferencias",
        "parametros": {"unidade": req.unidade, "quantidade_cpfs": len(req.cpfs)},
        "resultado": resultado
    }

@app.get("/status")

def status():

    print("Checando status API...")

    return{

        "status": "Online",

        "hora": datetime.now().isoformat()
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5110)
