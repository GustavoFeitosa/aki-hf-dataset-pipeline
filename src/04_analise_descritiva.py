from config import *
import pandas as pd
import numpy as np
from scipy.stats import shapiro, mannwhitneyu, chi2_contingency, fisher_exact

print("\n==============================")
print("04 - ANÁLISE DESCRITIVA CLÍNICA")
print("==============================")

base = pd.read_pickle(BASE_OFICIAL_PKL)

OUTPUT_TABELAS.mkdir(parents=True, exist_ok=True)

# =========================
# Funções auxiliares
# =========================
def n_pct(series, value=1):
    n = (series == value).sum()
    pct = n / series.notna().sum() * 100
    return f"{n} ({pct:.1f}%)".replace(".", ",")

def med_iqr(series):
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) == 0:
        return "NA"
    return f"{s.median():.1f} ({s.quantile(0.25):.1f}–{s.quantile(0.75):.1f})".replace(".", ",")

def mean_sd(series):
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) == 0:
        return "NA"
    return f"{s.mean():.1f} ± {s.std():.1f}".replace(".", ",")

def normality(series):
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) < 3:
        return np.nan
    if len(s) > 5000:
        s = s.sample(5000, random_state=42)
    return shapiro(s).pvalue

def describe_num(series):
    p = normality(series)
    if pd.notna(p) and p >= 0.05:
        return mean_sd(series), "média ± DP"
    return med_iqr(series), "mediana (IIQ)"

def find_col(df, terms):
    for c in df.columns:
        cl = c.lower()
        if all(t.lower() in cl for t in terms):
            return c
    return None

# =========================
# Variáveis principais
# =========================
vars_num = {
    "Idade, anos": "idade_recalculada",
    "Altura, cm": "Altura (cm)",
    "Peso, kg": "Peso (kilograms)",
    "IMC, kg/m²": "IMC_final",
    "LOS, dias": "LOS",
    "Creatinina basal, mg/dL": "creatinina_basal",
    "Creatinina pico, mg/dL": "creatinina_pico_ate_7d_ou_alta",
}

vars_cat = {
    "Sexo masculino": ("Sexo", "Masculino"),
    "Sexo feminino": ("Sexo", "Feminino"),
    "Mortalidade intra-hospitalar": ("mortalidade", 1),
    "IRA KDIGO": ("IRA", 1),
    "IRA por aumento ≥0,3 mg/dL em 48h": ("IRA_48h", 1),
    "IRA por aumento ≥1,5x em até 7 dias": ("IRA_7dias", 1),
}

# Tentar localizar comorbidades se existirem
possiveis_comorbidades = {
    "Hipertensão arterial": ["hipertensão"],
    "Diabetes mellitus": ["diabetes"],
    "Fibrilação atrial": ["fibrilação", "atrial"],
    "Insuficiência renal crônica": ["insuficiência", "renal", "crônica"],
    "Doença arterial coronariana": ["doença", "arterial", "coronar"],
}

for nome, termos in possiveis_comorbidades.items():
    col = find_col(base, termos)
    if col:
        vars_cat[nome] = (col, 1)

# =========================
# Table 1 geral
# =========================
rows = []

rows.append(["N total", str(base.shape[0]), ""])

for label, col in vars_num.items():
    if col in base.columns:
        val, metodo = describe_num(base[col])
        rows.append([label, val, metodo])

for label, (col, val) in vars_cat.items():
    if col in base.columns:
        if col == "Sexo":
            s = base[col].astype(str).str.strip().str.lower()
            if val == "Masculino":
                n = s.str.contains("masc").sum()
            else:
                n = s.str.contains("fem").sum()
            pct = n / base.shape[0] * 100
            rows.append([label, f"{n} ({pct:.1f}%)".replace(".", ","), "n (%)"])
        else:
            rows.append([label, n_pct(base[col], val), "n (%)"])

table1 = pd.DataFrame(rows, columns=["Variável", "Valor", "Formato"])

# =========================
# Table 2 desfechos
# =========================
desfechos = pd.DataFrame([
    ["IRA KDIGO", n_pct(base["IRA"], 1)],
    ["IRA 48h", n_pct(base["IRA_48h"], 1)],
    ["IRA 7 dias", n_pct(base["IRA_7dias"], 1)],
    ["Mortalidade intra-hospitalar", n_pct(base["mortalidade"], 1)],
    ["LOS, dias", med_iqr(base["LOS"])],
], columns=["Desfecho", "Resultado"])

# =========================
# Resumo critérios KDIGO
# =========================
kdigo = base["criterio_KDIGO"].value_counts().reset_index()
kdigo.columns = ["Critério KDIGO", "n"]
kdigo["%"] = (kdigo["n"] / base.shape[0] * 100).round(1)

estagios = base["KDIGO_estagio"].value_counts().sort_index().reset_index()
estagios.columns = ["Estágio KDIGO", "n"]
estagios["%"] = (estagios["n"] / base.shape[0] * 100).round(1)

# =========================
# Completude
# =========================
comp = []
for col in base.columns:
    comp.append([
        col,
        base[col].notna().sum(),
        base[col].isna().sum(),
        round(base[col].notna().mean() * 100, 1)
    ])

completude = pd.DataFrame(
    comp,
    columns=["Variável", "n preenchido", "n ausente", "% preenchido"]
).sort_values("% preenchido")

# =========================
# Comparação IRA vs sem IRA
# =========================
comp_ira_rows = []

for label, col in vars_num.items():
    if col not in base.columns:
        continue

    g0 = pd.to_numeric(base.loc[base["IRA"] == 0, col], errors="coerce").dropna()
    g1 = pd.to_numeric(base.loc[base["IRA"] == 1, col], errors="coerce").dropna()

    if len(g0) > 2 and len(g1) > 2:
        stat, p = mannwhitneyu(g0, g1, alternative="two-sided")
        comp_ira_rows.append([
            label,
            med_iqr(g0),
            med_iqr(g1),
            round(p, 5)
        ])

for label, (col, val) in vars_cat.items():
    if col not in base.columns or col == "Sexo":
        continue

    tab = pd.crosstab(base[col] == val, base["IRA"])
    try:
        if tab.shape == (2, 2):
            _, p = fisher_exact(tab)
        else:
            _, p, _, _ = chi2_contingency(tab)
    except Exception:
        p = np.nan

    comp_ira_rows.append([
        label,
        n_pct(base.loc[base["IRA"] == 0, col], val),
        n_pct(base.loc[base["IRA"] == 1, col], val),
        round(p, 5) if pd.notna(p) else np.nan
    ])

comparacao_ira = pd.DataFrame(
    comp_ira_rows,
    columns=["Variável", "Sem IRA", "Com IRA", "p-valor"]
)

# =========================
# Teste de normalidade
# =========================
normalidade_rows = []

for label, col in vars_num.items():
    if col in base.columns:
        normalidade_rows.append([
            label,
            base[col].notna().sum(),
            round(normality(base[col]), 5) if pd.notna(normality(base[col])) else np.nan
        ])

normalidade = pd.DataFrame(
    normalidade_rows,
    columns=["Variável", "n", "Shapiro-Wilk p"]
)

# =========================
# Salvar
# =========================
out_xlsx = OUTPUT_TABELAS / "EDA_clinica_descritiva.xlsx"

with pd.ExcelWriter(out_xlsx) as writer:
    table1.to_excel(writer, sheet_name="Table1_geral", index=False)
    desfechos.to_excel(writer, sheet_name="Table2_desfechos", index=False)
    kdigo.to_excel(writer, sheet_name="Criterios_KDIGO", index=False)
    estagios.to_excel(writer, sheet_name="Estagios_KDIGO", index=False)
    comparacao_ira.to_excel(writer, sheet_name="Comparacao_IRA", index=False)
    normalidade.to_excel(writer, sheet_name="Normalidade", index=False)
    completude.to_excel(writer, sheet_name="Completude", index=False)

print("\nArquivo gerado:")
print(out_xlsx)

print("\nResumo:")
print(table1)

print("\nDesfechos:")
print(desfechos)

print("\n==============================")
print("ANÁLISE DESCRITIVA CONCLUÍDA")
print("==============================\n")
