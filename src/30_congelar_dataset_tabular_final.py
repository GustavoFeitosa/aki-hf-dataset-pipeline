from config import *

import pandas as pd
import numpy as np
from pathlib import Path

print("\n==============================")
print("30 - CONGELAMENTO DO DATASET TABULAR")
print("==============================")

# ==========================================================
# CARREGAR ÚLTIMA VERSÃO
# ==========================================================

arquivo = BASE_OFICIAL / "coorte_704_analise_clinica_features_v3.pkl"

base = pd.read_pickle(arquivo)

# ==========================================================
# REMOVER COLUNAS TÉCNICAS (SE EXISTIREM)
# ==========================================================

remover = [
    "sv_prontuario",
    "sv_internacao_num"
]

remover = [c for c in remover if c in base.columns]

if remover:
    base = base.drop(columns=remover)

# ==========================================================
# IDENTIFICAR VARIÁVEIS
# ==========================================================

desfechos = [
    c for c in [
        "IRA",
        "IRA_48h",
        "IRA_7dias",
        "mortalidade",
        "LOS"
    ] if c in base.columns
]

preditores = [c for c in base.columns if c not in desfechos]

# ==========================================================
# DICIONÁRIO DAS VARIÁVEIS
# ==========================================================

dic = []

for c in base.columns:

    s = pd.to_numeric(base[c], errors="coerce")

    dic.append({

        "Variável": c,

        "Tipo":
            "Desfecho"
            if c in desfechos
            else "Preditor",

        "Classe": str(base[c].dtype),

        "Preenchimento (%)":
            round(base[c].notna().mean()*100,1),

        "Valores únicos":
            base[c].nunique(dropna=True),

        "Média":
            round(s.mean(),3),

        "Mediana":
            round(s.median(),3),

        "Mínimo":
            round(s.min(),3),

        "Máximo":
            round(s.max(),3)

    })

dic = pd.DataFrame(dic)

# ==========================================================
# SALVAR DATASET FINAL
# ==========================================================

nome = "coorte_704_tabular_final_v1"

base.to_pickle(BASE_OFICIAL / f"{nome}.pkl")
base.to_csv(BASE_OFICIAL / f"{nome}.csv", sep=";", index=False)
base.to_excel(BASE_OFICIAL / f"{nome}.xlsx", index=False)

# ==========================================================
# SALVAR DICIONÁRIO
# ==========================================================

out_dic = OUTPUT_TABELAS / "Dicionario_Dataset_Tabular_Final.xlsx"

with pd.ExcelWriter(out_dic) as writer:
    dic.to_excel(writer, sheet_name="Variaveis", index=False)

# ==========================================================
# RELATÓRIO
# ==========================================================

print("\nDATASET OFICIAL CONGELADO")

print("\nArquivo principal:")
print(BASE_OFICIAL / f"{nome}.pkl")

print("\nResumo")

print("Pacientes:", base.shape[0])
print("Variáveis:", base.shape[1])
print("Preditores:", len(preditores))
print("Desfechos:", len(desfechos))

print("\nDesfechos:")

for d in desfechos:

    if d == "LOS":
        print(
            d,
            "mediana:",
            round(base[d].median(),2)
        )

    else:

        print(
            d,
            int(base[d].sum())
        )

print("\nDicionário:")
print(out_dic)

print("\n===================================================")
print("A PARTIR DE AGORA ESTE É O DATASET OFICIAL")
print("===================================================")

