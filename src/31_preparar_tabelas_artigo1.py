from pathlib import Path
import pandas as pd
import numpy as np
import sys

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "scripts"))

from config import *

print("\n==============================")
print("31 - TABELAS FINAIS DO ARTIGO 1")
print("==============================")

ARTIGO = ROOT / "manuscritos" / "artigo_1_dataset"
TABELAS = ARTIGO / "tabelas" / "principais"
SUPL = ARTIGO / "tabelas" / "suplementares"

TABELAS.mkdir(parents=True, exist_ok=True)
SUPL.mkdir(parents=True, exist_ok=True)

base = pd.read_pickle(BASE_OFICIAL / "coorte_704_tabular_final_v1.pkl")

# ==========================================================
# TABLE 2
# ==========================================================

grupos = [
    (
        "Demographics and anthropometrics",
        ["idade_recalculada", "Sexo", "IMC_final"],
    ),
    (
        "Clinical outcomes",
        [c for c in ["IRA", "IRA_48h", "IRA_7dias", "mortalidade", "LOS"] if c in base.columns],
    ),
    (
        "Comorbidities",
        [c for c in base.columns if "Comorbidades" in c],
    ),
    (
        "Laboratory biomarkers",
        [
            c
            for c in base.columns
            if any(
                x in c.lower()
                for x in [
                    "creatinina",
                    "ureia",
                    "sodio",
                    "potassio",
                    "hemoglobina",
                    "hematocrito",
                    "leucocitos",
                    "linfocitos",
                    "plaquetas",
                    "ntprobnp",
                ]
            )
        ],
    ),
    (
        "Vital signs",
        [
            c
            for c in base.columns
            if any(
                x in c.lower()
                for x in [
                    "fc_",
                    "fr_",
                    "temp_",
                    "pas_",
                    "pad_",
                    "pam_",
                    "pressao",
                    "choque",
                    "double",
                ]
            )
        ],
    ),
    (
        "Engineered features",
        [
            c
            for c in base.columns
            if any(
                x in c.lower()
                for x in [
                    "razao",
                    "log_",
                    "idade_x",
                    "hiponatremia",
                    "hipercalemia",
                    "hipocalemia",
                    "taquipneia",
                    "anemia",
                    "obesidade",
                    "baixo_peso",
                    "score",
                ]
            )
        ],
    ),
]

rows = []

for nome, cols in grupos:

    cols = [c for c in cols if c in base.columns]

    if len(cols) == 0:
        continue

    completeness = [base[c].notna().mean() * 100 for c in cols]

    rows.append(
        {
            "Variable Group": nome,
            "Number of Variables": len(cols),
            "Median Variable Completeness (%)": round(np.median(completeness), 1),
            "Minimum Completeness (%)": round(np.min(completeness), 1),
            "Maximum Completeness (%)": round(np.max(completeness), 1),
        }
    )

table2 = pd.DataFrame(rows)

# ==========================================================
# TABLE 3
# ==========================================================

# <<< ALTERAR AQUI PARA O PERÍODO EXATO DA SUA COORTE >>>
study_period = "2014–2024"

los = (
    f"{base['LOS'].median():.0f} days"
    if "LOS" in base.columns
    else "-"
)

table3 = pd.DataFrame(
    {
        "Characteristic": [
            "Study period",
            "Eligible hospitalizations",
            "AKI events",
            "In-hospital deaths",
            "Median hospital length of stay",
            "Original variables",
            "Engineered features",
            "Final structured variables",
            "Electronic data sources integrated",
            "Primary outcome",
            "Statistical environment",
        ],
        "Value": [
            study_period,
            base.shape[0],
            int(base["IRA"].sum()),
            int(base["mortalidade"].sum()),
            los,
            75,
            28,
            base.shape[1],
            4,
            "KDIGO-defined AKI",
            "Python 3.13",
        ],
    }
)

# ==========================================================
# SUPPLEMENTARY VARIABLE LIST
# ==========================================================

dic = pd.DataFrame(
    {
        "Variable": base.columns,
        "Completeness (%)": [
            round(base[c].notna().mean() * 100, 1) for c in base.columns
        ],
        "Unique values": [
            base[c].nunique(dropna=True) for c in base.columns
        ],
        "Data type": [
            str(base[c].dtype) for c in base.columns
        ],
    }
)

# ==========================================================
# SAVE
# ==========================================================

with pd.ExcelWriter(
    TABELAS / "Tables_2_and_3_Article1.xlsx"
) as writer:

    table2.to_excel(
        writer,
        sheet_name="Table2_Data_Completeness",
        index=False,
    )

    table3.to_excel(
        writer,
        sheet_name="Table3_Final_Dataset",
        index=False,
    )

    dic.to_excel(
        writer,
        sheet_name="Supplementary_Variable_List",
        index=False,
    )

table2.to_excel(
    TABELAS / "Table2_Data_Completeness.xlsx",
    index=False,
)

table3.to_excel(
    TABELAS / "Table3_Final_Dataset.xlsx",
    index=False,
)

dic.to_excel(
    SUPL / "Supplementary_Table_Variable_List.xlsx",
    index=False,
)

print("\nTable 2")
print(table2)

print("\nTable 3")
print(table3)

print("\nArquivos sobrescritos com sucesso.")

print("\n==============================")
print("VERSÃO DEFINITIVA DAS TABELAS")
print("==============================")