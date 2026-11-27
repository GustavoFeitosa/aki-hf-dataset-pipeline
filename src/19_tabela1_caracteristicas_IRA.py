from config import *
import pandas as pd
import numpy as np
from scipy.stats import shapiro, mannwhitneyu, ttest_ind, chi2_contingency, fisher_exact

print("\n==============================")
print("19 - TABELA 1: CARACTERÍSTICAS POR IRA")
print("==============================")

base = pd.read_pickle(BASE_OFICIAL / "coorte_704_analise_clinica_v1.pkl")

OUT = OUTPUT_TABELAS
OUT.mkdir(parents=True, exist_ok=True)

# =========================
# Funções
# =========================
def fmt_num(s):
    s = pd.to_numeric(s, errors="coerce").dropna()
    if len(s) == 0:
        return "NA"
    if len(s) >= 3:
        try:
            p_norm = shapiro(s.sample(min(len(s), 5000), random_state=42)).pvalue
        except:
            p_norm = 0
    else:
        p_norm = 0

    if p_norm >= 0.05:
        return f"{s.mean():.1f} ± {s.std():.1f}".replace(".", ",")
    else:
        return f"{s.median():.1f} ({s.quantile(0.25):.1f}–{s.quantile(0.75):.1f})".replace(".", ",")

def p_num(s0, s1):
    s0 = pd.to_numeric(s0, errors="coerce").dropna()
    s1 = pd.to_numeric(s1, errors="coerce").dropna()
    if len(s0) < 3 or len(s1) < 3:
        return np.nan

    try:
        p0 = shapiro(s0.sample(min(len(s0), 5000), random_state=42)).pvalue
        p1 = shapiro(s1.sample(min(len(s1), 5000), random_state=42)).pvalue
    except:
        p0 = p1 = 0

    if p0 >= 0.05 and p1 >= 0.05:
        return ttest_ind(s0, s1, equal_var=False).pvalue
    else:
        return mannwhitneyu(s0, s1, alternative="two-sided").pvalue

def fmt_cat(s, value=1):
    s = s.dropna()
    if len(s) == 0:
        return "NA"
    n = (s == value).sum()
    pct = n / len(s) * 100
    return f"{n} ({pct:.1f}%)".replace(".", ",")

def p_cat(series, group, value=1):
    temp = pd.DataFrame({"x": series, "g": group}).dropna()
    if temp.empty:
        return np.nan

    tab = pd.crosstab(temp["x"] == value, temp["g"])
    try:
        if tab.shape == (2,2):
            if (tab.values < 5).any():
                return fisher_exact(tab)[1]
            else:
                return chi2_contingency(tab)[1]
        else:
            return chi2_contingency(tab)[1]
    except:
        return np.nan

def format_p(p):
    if pd.isna(p):
        return ""
    if p < 0.001:
        return "<0,001"
    return f"{p:.3f}".replace(".", ",")

# =========================
# Variáveis da Tabela 1
# =========================
num_vars = {
    "Idade, anos": "idade_recalculada",
    "IMC, kg/m²": "IMC_final",
    "Creatinina, mg/dL": "creatinina_primeiro_48h",
    "Ureia, mg/dL": "ureia_primeiro_48h",
    "Sódio, mEq/L": "sodio_primeiro_48h",
    "Potássio, mEq/L": "potassio_primeiro_48h",
    "Hemoglobina, g/dL": "hemoglobina_primeiro_48h",
    "Leucócitos": "leucocitos_primeiro_48h",
    "Plaquetas": "plaquetas_primeiro_48h",
    "NT-proBNP": "ntprobnp_primeiro_48h",
    "Frequência cardíaca, bpm": "fc_primeiro",
    "Frequência respiratória, irpm": "fr_primeiro",
    "Temperatura, °C": "temp_primeiro",
    "PAS, mmHg": "pas_primeiro",
    "PAD, mmHg": "pad_primeiro",
    "PAM, mmHg": "pam_primeiro",
    "LOS, dias": "LOS",
}

cat_vars = {
    "Sexo masculino": ("sexo_masculino", 1),
    "Hipertensão": ("Comorbidades (choice=Hipertensão)", 1),
    "Diabetes": ("Comorbidades (choice=Diabetes)", 1),
    "Dislipidemia": ("Comorbidades (choice=Dislipidemia)", 1),
    "DPOC": ("Comorbidades (choice=DPOC)", 1),
    "Insuficiência renal crônica": ("Comorbidades (choice=Insuficiência renal crônica)", 1),
    "Doença arterial coronariana": ("Comorbidades (choice=Doença arterial coronarina)", 1),
    "Infarto prévio": ("Comorbidades (choice=Infarto prévio)", 1),
    "AVC isquêmico prévio": ("Comorbidades (choice=AVC isquêmico prévio)", 1),
    "Fibrilação atrial": ("Comorbidades (choice=Fibrilação atrial)", 1),
    "Tabagismo": ("Tabagismo", 1),
    "Mortalidade intra-hospitalar": ("mortalidade", 1),
}

# =========================
# Construir tabela
# =========================
g0 = base[base["IRA"] == 0]
g1 = base[base["IRA"] == 1]

rows = []

rows.append({
    "Variável": "N",
    "Total": str(base.shape[0]),
    "Sem IRA": str(g0.shape[0]),
    "Com IRA": str(g1.shape[0]),
    "p-valor": ""
})

for label, col in num_vars.items():
    if col not in base.columns:
        continue
    p = p_num(g0[col], g1[col])
    rows.append({
        "Variável": label,
        "Total": fmt_num(base[col]),
        "Sem IRA": fmt_num(g0[col]),
        "Com IRA": fmt_num(g1[col]),
        "p-valor": format_p(p)
    })

for label, (col, val) in cat_vars.items():
    if col not in base.columns:
        continue
    p = p_cat(base[col], base["IRA"], val)
    rows.append({
        "Variável": label,
        "Total": fmt_cat(base[col], val),
        "Sem IRA": fmt_cat(g0[col], val),
        "Com IRA": fmt_cat(g1[col], val),
        "p-valor": format_p(p)
    })

tabela1 = pd.DataFrame(rows)

# Critérios KDIGO
def criterio_kdigo(row):
    if row["IRA_48h"] == 0 and row["IRA_7dias"] == 0:
        return "Sem IRA"
    elif row["IRA_48h"] == 1 and row["IRA_7dias"] == 0:
        return "Apenas aumento ≥0,3 mg/dL em 48h"
    elif row["IRA_48h"] == 0 and row["IRA_7dias"] == 1:
        return "Apenas aumento ≥1,5x em até 7 dias"
    else:
        return "Ambos os critérios"

base["criterio_KDIGO_tabela"] = base.apply(criterio_kdigo, axis=1)

kdigo = base["criterio_KDIGO_tabela"].value_counts().reset_index()
kdigo.columns = ["Critério KDIGO", "n"]
kdigo["%"] = (kdigo["n"] / base.shape[0] * 100).round(1)

# Desfechos
desfechos = pd.DataFrame({
    "Desfecho": [
        "IRA total",
        "IRA 48h",
        "IRA 7 dias",
        "Mortalidade intra-hospitalar",
        "LOS mediana (IIQ)"
    ],
    "Resultado": [
        fmt_cat(base["IRA"], 1),
        fmt_cat(base["IRA_48h"], 1),
        fmt_cat(base["IRA_7dias"], 1),
        fmt_cat(base["mortalidade"], 1),
        fmt_num(base["LOS"])
    ]
})

# Salvar
out = OUT / "Tabela1_Caracteristicas_Basais_IRA.xlsx"

with pd.ExcelWriter(out) as writer:
    tabela1.to_excel(writer, sheet_name="Tabela1_IRA", index=False)
    kdigo.to_excel(writer, sheet_name="Distribuicao_KDIGO", index=False)
    desfechos.to_excel(writer, sheet_name="Desfechos", index=False)

print("\nArquivo gerado:")
print(out)

print("\nTabela 1:")
print(tabela1)

print("\n==============================")
print("TABELA 1 CONCLUÍDA")
print("==============================\n")
