from config import *
from pathlib import Path
import re
import numpy as np
import pandas as pd

# =========================================================
# 32 - CRIAR BASES PSEUDONIMIZADA E DE-IDENTIFICADA
# =========================================================

ROOT = PROJECT_ROOT
BASE_DIR = BASE_OFICIAL
SOURCE = BASE_OFICIAL / "coorte_704_tabular_final_v1.pkl"
OUTPUT_DIR = BASE_DIR / "deidentificacao"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

if not SOURCE.exists():
    raise FileNotFoundError(f"Arquivo não encontrado: {SOURCE}")

print("\n===============================================")
print("32 - CRIAÇÃO DAS BASES DE-IDENTIFICADAS")
print("===============================================")
print(f"Fonte: {SOURCE}")

base = pd.read_pickle(SOURCE).copy()

required = {"id"}
missing = required - set(base.columns)
if missing:
    raise ValueError(f"Colunas obrigatórias ausentes: {sorted(missing)}")

if len(base) != 704:
    raise ValueError(f"Esperadas 704 internações; encontradas {len(base)}")

# ---------------------------------------------------------
# 1. Identificadores de pesquisa
# ---------------------------------------------------------
original_id = base["id"].astype(str).str.strip()

# Ex.: 123456, 2_123456, 3_123456 -> mesmo paciente 123456
canonical_patient_record = original_id.str.replace(r"^\d+_", "", regex=True)

rng = np.random.default_rng(PSEUDONYM_SEED)  # secret seed kept outside the public repository

unique_patients = sorted(canonical_patient_record.unique())
patient_numbers = rng.permutation(np.arange(1, len(unique_patients) + 1))
patient_map = {
    raw: f"P{number:04d}"
    for raw, number in zip(unique_patients, patient_numbers)
}

study_patient_id = canonical_patient_record.map(patient_map)

admission_numbers = rng.permutation(np.arange(1, len(base) + 1))
study_admission_id = pd.Series(
    [f"H{number:04d}" for number in admission_numbers],
    index=base.index,
)

# ---------------------------------------------------------
# 2. Chave de vinculação restrita
# ---------------------------------------------------------
linkage = pd.DataFrame({
    "institutional_record_id": original_id,
    "canonical_patient_record": canonical_patient_record,
    "study_patient_id": study_patient_id,
    "study_admission_id": study_admission_id,
})

if "sv_arquivo_origem" in base.columns:
    linkage["source_filename_original"] = base["sv_arquivo_origem"]

# ---------------------------------------------------------
# 3. Base mestre pseudonimizada e restrita
#    Mantém datas exatas para análises temporais autorizadas.
# ---------------------------------------------------------
master = base.copy()
master.insert(0, "study_patient_id", study_patient_id)
master.insert(1, "study_admission_id", study_admission_id)
master = master.drop(columns=["id", "sv_arquivo_origem"], errors="ignore")

# ---------------------------------------------------------
# 4. Base analítica de-identificada
#    Remove timestamp exato e preserva períodos agregados.
# ---------------------------------------------------------
analytical = master.copy()
timestamp_column = "sv_primeira_datahora_janela"

if timestamp_column in analytical.columns:
    dt = pd.to_datetime(analytical[timestamp_column], errors="coerce")

    analytical["calendar_year"] = dt.dt.year.astype("Int64")
    analytical["calendar_month"] = dt.dt.month.astype("Int64")
    analytical["calendar_quarter"] = dt.dt.to_period("Q").astype("string")

    def classify_pandemic_period(value):
        if pd.isna(value):
            return pd.NA
        if value < pd.Timestamp("2020-03-11"):
            return "pre-pandemic"
        if value <= pd.Timestamp("2023-05-05"):
            return "pandemic period"
        return "post-emergency period"

    analytical["pandemic_period"] = dt.map(classify_pandemic_period)
    analytical = analytical.drop(columns=[timestamp_column])

# ---------------------------------------------------------
# 5. Auditoria de privacidade
# ---------------------------------------------------------
audit = pd.DataFrame([
    ["Source rows", len(base), "Expected 704"],
    ["Source columns", base.shape[1], "Expected 103"],
    ["Unique institutional IDs", original_id.nunique(), "Original identifiers"],
    ["Unique canonical patients", canonical_patient_record.nunique(), "Repeated admissions linked"],
    ["Unique study patient IDs", study_patient_id.nunique(), "Pseudonymized"],
    ["Unique study admission IDs", study_admission_id.nunique(), "One per hospitalization"],
    ["Direct institutional ID in master", int("id" in master.columns), "Expected 0"],
    ["Source filename in master", int("sv_arquivo_origem" in master.columns), "Expected 0"],
    ["Exact timestamp in master", int(timestamp_column in master.columns), "Retained in restricted master"],
    ["Exact timestamp in analytical", int(timestamp_column in analytical.columns), "Expected 0"],
    ["Calendar year in analytical", int("calendar_year" in analytical.columns), "Expected 1"],
    ["Pandemic period in analytical", int("pandemic_period" in analytical.columns), "Expected 1"],
], columns=["check", "value", "interpretation"])

# ---------------------------------------------------------
# 6. Salvamento
# ---------------------------------------------------------
files = {
    "master_pkl": OUTPUT_DIR / "coorte_704_master_pseudonymized_v2.pkl",
    "master_csv": OUTPUT_DIR / "coorte_704_master_pseudonymized_v2.csv",
    "master_xlsx": OUTPUT_DIR / "coorte_704_master_pseudonymized_v2.xlsx",
    "analytical_pkl": OUTPUT_DIR / "coorte_704_analytical_deidentified_v2.pkl",
    "analytical_csv": OUTPUT_DIR / "coorte_704_analytical_deidentified_v2.csv",
    "analytical_xlsx": OUTPUT_DIR / "coorte_704_analytical_deidentified_v2.xlsx",
    "linkage_csv": OUTPUT_DIR / "RESTRICTED_linkage_key_v2.csv",
    "linkage_xlsx": OUTPUT_DIR / "RESTRICTED_linkage_key_v2.xlsx",
    "audit_csv": OUTPUT_DIR / "privacy_audit_v2.csv",
    "audit_xlsx": OUTPUT_DIR / "privacy_audit_v2.xlsx",
}

master.to_pickle(files["master_pkl"])
master.to_csv(files["master_csv"], index=False)
master.to_excel(files["master_xlsx"], index=False)

analytical.to_pickle(files["analytical_pkl"])
analytical.to_csv(files["analytical_csv"], index=False)
analytical.to_excel(files["analytical_xlsx"], index=False)

linkage.to_csv(files["linkage_csv"], index=False)
linkage.to_excel(files["linkage_xlsx"], index=False)

audit.to_csv(files["audit_csv"], index=False)
audit.to_excel(files["audit_xlsx"], index=False)

# ---------------------------------------------------------
# 7. Verificações finais
# ---------------------------------------------------------
assert len(master) == 704
assert len(analytical) == 704
assert master["study_admission_id"].nunique() == 704
assert analytical["study_admission_id"].nunique() == 704
assert "id" not in master.columns
assert "id" not in analytical.columns
assert "sv_arquivo_origem" not in master.columns
assert "sv_arquivo_origem" not in analytical.columns
assert timestamp_column not in analytical.columns

print("\nBases criadas com sucesso:")
for path in files.values():
    print(path)

print("\nResumo:")
print(f"Internações: {len(base)}")
print(f"Pacientes únicos estimados: {canonical_patient_record.nunique()}")
print(f"Colunas da base mestre: {master.shape[1]}")
print(f"Colunas da base analítica: {analytical.shape[1]}")

print("\nIMPORTANTE:")
print("- A chave RESTRICTED_linkage_key_v2 deve permanecer em local separado e restrito.")
print("- A base mestre preserva timestamp exato e também deve ter acesso restrito.")
print("- A base analítica é a versão indicada para scripts e modelagem.")
print("\n===============================================")
print("PROCESSO CONCLUÍDO")
print("===============================================\n")
