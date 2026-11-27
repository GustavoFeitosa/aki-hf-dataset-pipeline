from config import *
import pandas as pd
import numpy as np

print("\n==============================")
print("28 - FEATURES LABORATORIAIS AVANÇADAS")
print("==============================")

base = pd.read_pickle(BASE_OFICIAL / "coorte_704_analise_clinica_features_v2.pkl")

def num(c):
    if c in base.columns:
        return pd.to_numeric(base[c], errors="coerce")
    return pd.Series(np.nan, index=base.index)

idade = num("idade_recalculada")
creat = num("creatinina_primeiro_48h")
ureia = num("ureia_primeiro_48h")
sodio = num("sodio_primeiro_48h")
potassio = num("potassio_primeiro_48h")
hb = num("hemoglobina_primeiro_48h")
ht = num("hematocrito_primeiro_48h")
leuco = num("leucocitos_primeiro_48h")
linfo = num("linfocitos_primeiro_48h")
nt = num("ntprobnp_primeiro_48h")

# ===================================================
# TRANSFORMAÇÕES
# ===================================================

base["log_creatinina"] = np.log1p(creat)
base["log_ureia"] = np.log1p(ureia)
base["log_ntprobnp"] = np.log1p(nt)

# ===================================================
# RAZÕES
# ===================================================

base["razao_sodio_potassio"] = sodio / potassio
base["razao_hb_ht"] = hb / ht
base["razao_leuco_linfo"] = leuco / linfo

# ===================================================
# INTERAÇÕES
# ===================================================

base["idade_x_creatinina"] = idade * creat
base["idade_x_ureia"] = idade * ureia
base["idade_x_ntprobnp"] = idade * nt

novas = [
    "log_creatinina",
    "log_ureia",
    "log_ntprobnp",
    "razao_sodio_potassio",
    "razao_hb_ht",
    "razao_leuco_linfo",
    "idade_x_creatinina",
    "idade_x_ureia",
    "idade_x_ntprobnp"
]

rel = []

for c in novas:
    s = pd.to_numeric(base[c], errors="coerce")

    rel.append({
        "variavel": c,
        "preenchimento_%": round(s.notna().mean()*100,1),
        "media": round(s.mean(),3),
        "mediana": round(s.median(),3),
        "DP": round(s.std(),3),
        "min": round(s.min(),3),
        "max": round(s.max(),3)
    })

rel = pd.DataFrame(rel)

base.to_pickle(BASE_OFICIAL / "coorte_704_analise_clinica_features_v3.pkl")
base.to_csv(BASE_OFICIAL / "coorte_704_analise_clinica_features_v3.csv", sep=";", index=False)
base.to_excel(BASE_OFICIAL / "coorte_704_analise_clinica_features_v3.xlsx", index=False)

out = OUTPUT_TABELAS / "Features_Laboratoriais_v3.xlsx"

with pd.ExcelWriter(out) as writer:
    rel.to_excel(writer, sheet_name="Resumo", index=False)

print("\nDataset:", base.shape)

print("\nFeatures criadas:")
for f in novas:
    print("-", f)

print("\nArquivo:")
print(out)

print("\n==============================")
print("FEATURES LABORATORIAIS CONCLUÍDAS")
print("==============================")
