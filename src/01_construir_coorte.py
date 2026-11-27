from config import *

import pandas as pd
import numpy as np
from pathlib import Path

print("\n==============================")
print("CRIANDO BASE OFICIAL 704")
print("==============================")

ROOT = PROJECT_ROOT
OUT = ROOT / "bases"
OUT.mkdir(exist_ok=True)

# =========================
# 1. CARREGAR ARQUIVOS
# =========================
redcap = pd.read_excel(REDCAP)
obitos = pd.read_excel(OBITOS)
lab_total = pd.read_csv(LAB_TOTAL, sep=";")
lab48h = pd.read_csv(LAB48H, sep=";")
sv48h = pd.read_csv(SV48H, sep=";")

# =========================
# 2. PADRONIZAR COLUNAS E IDs
# =========================
for df in [redcap, obitos, lab_total, lab48h, sv48h]:
    df.columns = df.columns.astype(str).str.strip()
    df["id"] = df["id"].astype(str).str.strip()

# =========================
# 3. DEFINIR COORTE 704
# =========================
ids_704 = (
    set(redcap["id"])
    & set(lab_total["id"])
    & set(lab48h["id"])
    & set(sv48h["id"])
)

base = redcap[redcap["id"].isin(ids_704)].copy()
base["id"] = base["id"].astype(str).str.strip()

print("N da coorte completa:", base.shape[0])

# =========================
# 4. INCORPORAR LOS E MORTALIDADE
# =========================
obitos_unique = obitos.drop_duplicates(subset="id").copy()

base = base.merge(
    obitos_unique[["id", "LOS", "Óbito", "data_adm", "data_alta", "Data óbito"]],
    on="id",
    how="left",
    suffixes=("_redcap", "_obitos")
)

# coluna correta de óbito vem da planilha_com_obitos
if "Óbito_obitos" in base.columns:
    obito_col = "Óbito_obitos"
elif "Óbito" in base.columns:
    obito_col = "Óbito"
else:
    raise KeyError("Coluna de óbito não encontrada após merge.")

base["Óbito_final"] = base[obito_col]

base["mortalidade"] = (
    base["Óbito_final"]
    .fillna("Não")
    .astype(str)
    .str.strip()
    .str.lower()
    .eq("sim")
).astype(int)

# =========================
# 5. CALCULAR IDADE
# =========================
if "data_nasc" in base.columns and "data_adm" in base.columns:
    base["data_nasc"] = pd.to_datetime(base["data_nasc"], errors="coerce")
    base["data_adm"] = pd.to_datetime(base["data_adm"], errors="coerce")
    base["idade"] = ((base["data_adm"] - base["data_nasc"]).dt.days / 365.25).round(1)

# AKI (KDIGO) is classified only in 02_processar_base_oficial.py.

# =========================
# 6. SALVAR BASE OFICIAL
# =========================
base.to_pickle(OUT / "base_704.pkl")
base.to_csv(OUT / "base_704.csv", index=False, sep=";")
base.to_excel(OUT / "base_704.xlsx", index=False)

# =========================
# 7. RELATÓRIO FINAL
# =========================
print("\n==============================")
print("BASE OFICIAL CRIADA")
print("==============================")
print("N final:", base.shape[0])
print("Óbitos:", int(base["mortalidade"].sum()))
print("Prevalência mortalidade (%):", round(base["mortalidade"].mean() * 100, 1))
print("\nArquivos salvos:")
print("bases/base_704.pkl")
print("bases/base_704.csv")
print("bases/base_704.xlsx")
print("==============================\n")
