from config import *

import pandas as pd
import numpy as np

print("\n==============================")
print("27 - FEATURES HEMODINÂMICAS")
print("==============================")

base = pd.read_pickle(BASE_OFICIAL / "coorte_704_analise_clinica_features_v1.pkl")

def num(col):
    if col in base.columns:
        return pd.to_numeric(base[col], errors="coerce")
    return pd.Series(np.nan, index=base.index)

PAS = num("pas_primeiro")
PAD = num("pad_primeiro")
PAM = num("pam_primeiro")
FC = num("fc_primeiro")
FR = num("fr_primeiro")

# ===========================================================
# FEATURES CONTÍNUAS
# ===========================================================

base["indice_choque_modificado"] = FC / PAM

base["double_product"] = FC * PAS

base["pressao_pulso_relativa"] = (PAS - PAD) / PAS

# ===========================================================
# FEATURES BINÁRIAS
# ===========================================================

base["pas_muito_baixa_90"] = (PAS < 90).astype(int)

base["pas_alta_160"] = (PAS >= 160).astype(int)

base["taquicardia"] = (FC >= 100).astype(int)

base["bradicardia"] = (FC < 60).astype(int)

base["taquipneia_grave"] = (FR >= 30).astype(int)

# ===========================================================
# RELATÓRIO
# ===========================================================

novas = [

"indice_choque_modificado",

"double_product",

"pressao_pulso_relativa",

"pas_muito_baixa_90",

"pas_alta_160",

"taquicardia",

"bradicardia",

"taquipneia_grave"

]

rel = []

for c in novas:

    s = pd.to_numeric(base[c], errors="coerce")

    rel.append({

        "variavel": c,

        "preenchimento_%": round(s.notna().mean()*100,1),

        "media": round(s.mean(),3),

        "mediana": round(s.median(),3),

        "min": round(s.min(),3),

        "max": round(s.max(),3)

    })

rel = pd.DataFrame(rel)

# ===========================================================
# SALVAR
# ===========================================================

base.to_pickle(BASE_OFICIAL / "coorte_704_analise_clinica_features_v2.pkl")

base.to_csv(
    BASE_OFICIAL / "coorte_704_analise_clinica_features_v2.csv",
    sep=";",
    index=False
)

base.to_excel(
    BASE_OFICIAL / "coorte_704_analise_clinica_features_v2.xlsx",
    index=False
)

out = OUTPUT_TABELAS / "Features_Hemodinamicas_v2.xlsx"

with pd.ExcelWriter(out) as writer:
    rel.to_excel(writer, sheet_name="Resumo", index=False)

print("\nDataset:", base.shape)

print("\nFeatures criadas:")

for x in novas:
    print("-", x)

print("\nArquivo:")
print(out)

print("\n==============================")
print("FEATURES HEMODINÂMICAS CONCLUÍDAS")
print("==============================")

