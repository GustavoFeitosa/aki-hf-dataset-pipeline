from config import *

import pandas as pd
import numpy as np
from pathlib import Path

print("\n==============================")
print("PREPARANDO BASE FINAL 704")
print("==============================")

ROOT = PROJECT_ROOT
OUT = ROOT / "bases"
OUT.mkdir(exist_ok=True)

# =========================
# 1. CARREGAR BASE REVISADA
# =========================
base = pd.read_excel(OUT / "base_704_v2.xlsx")

DADOS = ROOT / "dados_brutos"
lab_total = pd.read_csv(LAB_TOTAL, sep=";")
lab48h = pd.read_csv(LAB48H, sep=";")

for df in [base, lab_total, lab48h]:
    df.columns = df.columns.astype(str).str.strip()
    df["id"] = df["id"].astype(str).str.strip()

# =========================
# 2. DATA_ALTA, LOS, DATA_ADM, IDADE
# =========================
base["LOS"] = pd.to_numeric(base["LOS"], errors="coerce")

base["data_alta"] = pd.to_datetime(base["data_alta"], errors="coerce")
base["data_adm_recalculada"] = base["data_alta"] - pd.to_timedelta(base["LOS"], unit="D")

base["data_nasc"] = pd.to_datetime(base["data_nasc"], errors="coerce")
base["idade_recalculada"] = (
    (base["data_adm_recalculada"] - base["data_nasc"]).dt.days / 365.25
).round(1)

# =========================
# 3. IMC ORIGINAL E RECALCULADO
# =========================
if "IMC" in base.columns:
    base["IMC_original"] = pd.to_numeric(
        base["IMC"].astype(str).str.replace(",", ".", regex=False),
        errors="coerce"
    )
else:
    base["IMC_original"] = np.nan

base["Altura (cm)"] = pd.to_numeric(
    base["Altura (cm)"].astype(str).str.replace(",", ".", regex=False),
    errors="coerce"
)

base["Peso (kilograms)"] = pd.to_numeric(
    base["Peso (kilograms)"].astype(str).str.replace(",", ".", regex=False),
    errors="coerce"
)

base["IMC_recalculado"] = (
    base["Peso (kilograms)"] / ((base["Altura (cm)"] / 100) ** 2)
).round(1)

base["IMC_final"] = base["IMC_recalculado"]

# =========================
# 4. UNIFICAR LAB_TOTAL + LAB48H
# =========================
lab_total["fonte_lab"] = "lab_total"
lab48h["fonte_lab"] = "lab48h"

labs = pd.concat([lab_total, lab48h], ignore_index=True)

labs["exame_original"] = labs["exame"].astype(str)
labs["exame"] = labs["exame"].astype(str).str.lower().str.strip()

labs["valor"] = (
    labs["valor"]
    .astype(str)
    .str.replace(",", ".", regex=False)
)
labs["valor"] = pd.to_numeric(labs["valor"], errors="coerce")
labs["data_hora"] = pd.to_datetime(labs["data_hora"], errors="coerce")

# manter apenas IDs da coorte
labs = labs[labs["id"].isin(base["id"])].copy()

# =========================
# 5. FILTRAR CREATININA
# =========================
creat = labs[
    labs["exame"].str.contains("creatin", na=False)
    & ~labs["exame"].str.contains("kinase", na=False)
    & ~labs["exame"].str.contains("ck", na=False)
].copy()

creat = creat.dropna(subset=["valor", "data_hora"])

# identificar duplicatas presentes nas duas fontes
creat["chave"] = (
    creat["id"].astype(str) + "|" +
    creat["data_hora"].astype(str) + "|" +
    creat["valor"].astype(str)
)

fonte_por_chave = (
    creat.groupby("chave")["fonte_lab"]
    .apply(lambda x: "+".join(sorted(set(x))))
    .reset_index()
    .rename(columns={"fonte_lab": "fonte_combinada"})
)

creat = creat.merge(fonte_por_chave, on="chave", how="left")

creat = creat.drop_duplicates(subset=["id", "data_hora", "valor"])
creat = creat.sort_values(["id", "data_hora"])

# =========================
# 6. PREPARAR ALTA PARA CENSURA
# =========================
base_info = base[["id", "data_alta", "data_adm_recalculada", "LOS"]].copy()

# permitir exames no mesmo dia da alta até 23:59:59
base_info["data_alta_fim"] = base_info["data_alta"].dt.normalize() + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)

creat = creat.merge(base_info[["id", "data_alta_fim"]], on="id", how="left")

# excluir exames após a alta
creat = creat[
    creat["data_alta_fim"].isna() |
    (creat["data_hora"] <= creat["data_alta_fim"])
].copy()

# =========================
# 7. DEFINIR KDIGO POR ID
# =========================
resultados = []

for id_, g in creat.groupby("id"):
    g = g.sort_values("data_hora").copy()

    creat_basal = g.iloc[0]["valor"]
    data_basal = g.iloc[0]["data_hora"]
    fonte_basal = g.iloc[0]["fonte_combinada"]
    data_alta_fim = g.iloc[0]["data_alta_fim"]

    janela_48h = data_basal + pd.Timedelta(hours=48)
    janela_7d = data_basal + pd.Timedelta(days=7)

    if pd.notna(data_alta_fim):
        fim_48h = min(janela_48h, data_alta_fim)
        fim_7d = min(janela_7d, data_alta_fim)
    else:
        fim_48h = janela_48h
        fim_7d = janela_7d

    g48 = g[(g["data_hora"] >= data_basal) & (g["data_hora"] <= fim_48h)].copy()
    g7 = g[(g["data_hora"] >= data_basal) & (g["data_hora"] <= fim_7d)].copy()

    g_follow = g7.copy()

    # Critério 1: aumento absoluto >=0,3 mg/dL em até 48h
    g48["delta_abs"] = g48["valor"] - creat_basal
    ira_48h = int((g48["delta_abs"] >= 0.3).any())

    # Critério 2: aumento >=1,5x basal em até 7 dias ou até alta
    g7["delta_rel"] = g7["valor"] / creat_basal
    ira_7dias = int((g7["delta_rel"] >= 1.5).any())

    ira_final = int((ira_48h == 1) or (ira_7dias == 1))

    if ira_48h == 0 and ira_7dias == 0:
        criterio = "Sem IRA"
    elif ira_48h == 1 and ira_7dias == 0:
        criterio = "Apenas aumento ≥0,3 mg/dL em 48h"
    elif ira_48h == 0 and ira_7dias == 1:
        criterio = "Apenas aumento ≥1,5x em até 7 dias"
    else:
        criterio = "Ambos os critérios"

    creat_pico = g_follow["valor"].max()
    data_pico = g_follow.loc[g_follow["valor"].idxmax(), "data_hora"]
    delta_abs_max = creat_pico - creat_basal
    delta_rel_max = creat_pico / creat_basal if creat_basal > 0 else np.nan

    # Estágio KDIGO por creatinina
    if ira_final == 0:
        kdigo_estagio = 0
    elif delta_rel_max >= 3 or creat_pico >= 4.0:
        kdigo_estagio = 3
    elif delta_rel_max >= 2:
        kdigo_estagio = 2
    else:
        kdigo_estagio = 1

    # tempo até primeiro critério
    tempos = []

    if ira_48h == 1:
        primeira_48 = g48[g48["delta_abs"] >= 0.3]["data_hora"].min()
        tempos.append(primeira_48)

    if ira_7dias == 1:
        primeira_7 = g7[g7["delta_rel"] >= 1.5]["data_hora"].min()
        tempos.append(primeira_7)

    if tempos:
        data_ira = min(tempos)
        tempo_ira_horas = round((data_ira - data_basal).total_seconds() / 3600, 1)
    else:
        data_ira = pd.NaT
        tempo_ira_horas = np.nan

    resultados.append({
        "id": id_,
        "n_creatininas": g.shape[0],
        "creatinina_basal": creat_basal,
        "data_creatinina_basal": data_basal,
        "fonte_creatinina_basal": fonte_basal,
        "creatinina_pico_ate_7d_ou_alta": creat_pico,
        "data_creatinina_pico": data_pico,
        "delta_creatinina_abs_max": round(delta_abs_max, 3),
        "delta_creatinina_rel_max": round(delta_rel_max, 3),
        "IRA_48h": ira_48h,
        "IRA_7dias": ira_7dias,
        "IRA": ira_final,
        "criterio_KDIGO": criterio,
        "KDIGO_estagio": kdigo_estagio,
        "data_primeiro_criterio_IRA": data_ira,
        "tempo_ate_IRA_horas": tempo_ira_horas
    })

kdigo = pd.DataFrame(resultados)

# =========================
# 8. MERGE KDIGO NA BASE
# =========================
# remover IRA antiga, se existir
cols_remove = [
    "IRA", "IRA_48h", "IRA_7dias", "criterio_KDIGO", "KDIGO_estagio",
    "creatinina_basal", "data_creatinina_basal"
]
base = base.drop(columns=[c for c in cols_remove if c in base.columns], errors="ignore")

base_final = base.merge(kdigo, on="id", how="left")

base_final["IRA"] = base_final["IRA"].fillna(0).astype(int)
base_final["IRA_48h"] = base_final["IRA_48h"].fillna(0).astype(int)
base_final["IRA_7dias"] = base_final["IRA_7dias"].fillna(0).astype(int)
base_final["KDIGO_estagio"] = base_final["KDIGO_estagio"].fillna(0).astype(int)

base_final["criterio_KDIGO"] = base_final["criterio_KDIGO"].fillna("Sem creatinina disponível")

# =========================
# 9. AUDITORIA
# =========================
auditoria = []

def add_audit(cond, tipo, detalhe):
    temp = base_final.loc[cond, ["id"]].copy()
    if temp.empty:
        return
    temp["tipo"] = tipo
    temp["detalhe"] = detalhe
    auditoria.append(temp)

add_audit(base_final["data_nasc"].isna(), "Data nascimento", "Data de nascimento ausente ou inválida")
add_audit(base_final["data_alta"].isna(), "Data alta", "Data de alta ausente ou inválida")
add_audit(base_final["LOS"].isna(), "LOS", "LOS ausente ou inválido")
add_audit(base_final["idade_recalculada"] < 18, "Idade", "Idade menor que 18 anos")
add_audit(base_final["idade_recalculada"] > 110, "Idade", "Idade maior que 110 anos")
add_audit(base_final["Altura (cm)"] < 120, "Altura", "Altura menor que 120 cm")
add_audit(base_final["Altura (cm)"] > 220, "Altura", "Altura maior que 220 cm")
add_audit(base_final["Peso (kilograms)"] < 30, "Peso", "Peso menor que 30 kg")
add_audit(base_final["Peso (kilograms)"] > 250, "Peso", "Peso maior que 250 kg")
add_audit(base_final["IMC_final"] < 12, "IMC", "IMC menor que 12")
add_audit(base_final["IMC_final"] > 70, "IMC", "IMC maior que 70")
add_audit(base_final["creatinina_basal"].isna(), "Creatinina", "Sem creatinina disponível para classificação KDIGO")

auditoria_df = pd.concat(auditoria, ignore_index=True) if auditoria else pd.DataFrame(columns=["id", "tipo", "detalhe"])

# =========================
# 10. TABELA RESUMO KDIGO
# =========================
resumo_kdigo = (
    base_final["criterio_KDIGO"]
    .value_counts(dropna=False)
    .reset_index()
)
resumo_kdigo.columns = ["criterio_KDIGO", "n"]
resumo_kdigo["percentual"] = (resumo_kdigo["n"] / base_final.shape[0] * 100).round(1)

# =========================
# 11. SALVAR
# =========================
base_final.to_pickle(OUT / "base_704_final.pkl")
base_final.to_csv(OUT / "base_704_final.csv", index=False, sep=";")
base_final.to_excel(OUT / "base_704_final.xlsx", index=False)

with pd.ExcelWriter(OUT / "auditoria_base_704_final.xlsx") as writer:
    auditoria_df.to_excel(writer, sheet_name="auditoria", index=False)
    resumo_kdigo.to_excel(writer, sheet_name="resumo_KDIGO", index=False)
    kdigo.to_excel(writer, sheet_name="rastreio_creatinina", index=False)

# =========================
# 12. RELATÓRIO FINAL
# =========================
print("\n==============================")
print("BASE FINAL CRIADA")
print("==============================")
print("N final:", base_final.shape[0])
print("Óbitos:", int(base_final["mortalidade"].sum()))
print("Mortalidade (%):", round(base_final["mortalidade"].mean() * 100, 1))
print("IRA total:", int(base_final["IRA"].sum()))
print("IRA total (%):", round(base_final["IRA"].mean() * 100, 1))
print("IRA 48h:", int(base_final["IRA_48h"].sum()))
print("IRA 7 dias:", int(base_final["IRA_7dias"].sum()))

print("\nCritérios KDIGO:")
print(resumo_kdigo)

print("\nAuditoria:")
print("Pendências encontradas:", auditoria_df.shape[0])

print("\nArquivos salvos:")
print("bases/base_704_final.pkl")
print("bases/base_704_final.csv")
print("bases/base_704_final.xlsx")
print("bases/auditoria_base_704_final.xlsx")
print("==============================\n")
