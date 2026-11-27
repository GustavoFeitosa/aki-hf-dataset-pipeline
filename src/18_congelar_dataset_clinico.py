from config import *
import pandas as pd
import numpy as np

print("\n==============================")
print("18 - CONGELAR DATASET CLÍNICO")
print("==============================")

# Base definitiva
base = pd.read_pickle(BASE_OFICIAL / "coorte_704_modelo_admissao_v4.pkl")

# Salvar versão congelada
base.to_pickle(BASE_OFICIAL / "coorte_704_analise_clinica_v1.pkl")
base.to_csv(BASE_OFICIAL / "coorte_704_analise_clinica_v1.csv", sep=";", index=False)
base.to_excel(BASE_OFICIAL / "coorte_704_analise_clinica_v1.xlsx", index=False)

# Construir dicionário de dados
linhas = []

for c in base.columns:

    serie = base[c]

    if pd.api.types.is_numeric_dtype(serie):
        tipo = "Numérica"
    elif pd.api.types.is_datetime64_any_dtype(serie):
        tipo = "Data/Hora"
    else:
        tipo = "Texto/Categórica"

    if serie.dropna().nunique() <= 2:
        subtipo = "Binária"
    elif tipo == "Numérica":
        subtipo = "Contínua"
    else:
        subtipo = ""

    if "_primeiro" in c:
        momento = "Admissão"
    elif "_48h" in c:
        momento = "Primeiras 48h"
    elif c in ["IRA","IRA_48h","IRA_7dias","mortalidade","LOS"]:
        momento = "Desfecho"
    elif c in ["idade_recalculada","Sexo","IMC_final"] or "Comorbidades" in c:
        momento = "Características basais"
    else:
        momento = ""

    linhas.append({
        "Variável": c,
        "Tipo": tipo,
        "Subtipo": subtipo,
        "Momento": momento,
        "N preenchido": int(serie.notna().sum()),
        "N ausente": int(serie.isna().sum()),
        "% preenchido": round(100*serie.notna().mean(),1),
        "Valores únicos": int(serie.nunique(dropna=True))
    })

dicionario = pd.DataFrame(linhas)

out = OUTPUT_TABELAS / "Dicionario_Dados_Coorte_704.xlsx"
dicionario.to_excel(out, index=False)

print("\nDataset congelado:")
print(base.shape)

print("\nArquivo do dicionário:")
print(out)

print("\n==============================")
print("DATASET CLÍNICO CONGELADO")
print("==============================")
