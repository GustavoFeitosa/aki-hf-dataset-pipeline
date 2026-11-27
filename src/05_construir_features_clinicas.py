from config import *
import pandas as pd
import numpy as np

print("\n==============================")
print("05 - CONSTRUÇÃO DE FEATURES CLÍNICAS")
print("==============================")

base = pd.read_pickle(BASE_OFICIAL_PKL)
lab48h = pd.read_csv(LAB48H, sep=";")
sv48h = pd.read_csv(SV48H, sep=";")

for df in [base, lab48h, sv48h]:
    df.columns = df.columns.astype(str).str.strip()
    df["id"] = df["id"].astype(str).str.strip()

def clean_num(s):
    return pd.to_numeric(
        s.astype(str).str.replace(",", ".", regex=False),
        errors="coerce"
    )

def find_col(cols, terms, exclude=None):
    exclude = exclude or []
    for c in cols:
        cl = str(c).lower()
        if all(t.lower() in cl for t in terms) and not any(e.lower() in cl for e in exclude):
            return c
    return None

# =========================
# LABORATÓRIOS 48H
# =========================
lab48h["exame"] = lab48h["exame"].astype(str).str.lower().str.strip()
lab48h["valor"] = clean_num(lab48h["valor"])
lab48h["data_hora"] = pd.to_datetime(lab48h["data_hora"], errors="coerce")
lab48h = lab48h.dropna(subset=["valor", "data_hora"])

lab_terms = {
    "creatinina": (["creatin"], ["kinase", "ck"]),
    "ureia": (["ureia"], []),
    "sodio": (["sódio"], []),
    "potassio": (["potássio"], []),
    "hemoglobina": (["hemoglobina"], []),
    "hematocrito": (["hematócrito"], []),
    "leucocitos": (["contagem", "global"], []),
    "linfocitos": (["linf"], []),
    "plaquetas": (["plaquet"], []),
    "ntprobnp": (["nt"], []),
}

features_lab = pd.DataFrame({"id": base["id"].astype(str)})

for nome, (terms, exclude) in lab_terms.items():
    exames_validos = []
    for exame in lab48h["exame"].dropna().unique():
        if all(t.lower() in exame for t in terms) and not any(e.lower() in exame for e in exclude):
            exames_validos.append(exame)

    temp = lab48h[lab48h["exame"].isin(exames_validos)].copy()

    if temp.empty:
        print(f"Aviso: exame não encontrado para {nome}")
        continue

    temp = temp.sort_values(["id", "data_hora"])

    agg = temp.groupby("id").agg(
        primeiro=("valor", "first"),
        ultimo=("valor", "last"),
        minimo=("valor", "min"),
        maximo=("valor", "max"),
        media=("valor", "mean"),
        n=("valor", "count")
    ).reset_index()

    agg = agg.rename(columns={
        "primeiro": f"{nome}_primeiro_48h",
        "ultimo": f"{nome}_ultimo_48h",
        "minimo": f"{nome}_min_48h",
        "maximo": f"{nome}_max_48h",
        "media": f"{nome}_media_48h",
        "n": f"{nome}_n_48h",
    })

    agg[f"{nome}_delta_48h"] = agg[f"{nome}_ultimo_48h"] - agg[f"{nome}_primeiro_48h"]

    features_lab = features_lab.merge(agg, on="id", how="left")

# =========================
# SINAIS VITAIS 48H
# =========================
sv = sv48h.copy()

admin_terms = [
    "dt_", "data", "hora", "inicio", "fim", "timestamp",
    "usuario", "user", "observ", "obs", "registro"
]

clinical_cols = []

for c in sv.columns:
    if c == "id":
        continue

    cl = c.lower()

    if any(term in cl for term in admin_terms):
        continue

    x = clean_num(sv[c])

    if x.notna().sum() >= 30 and x.nunique(dropna=True) > 2:
        clinical_cols.append(c)
        sv[c] = x

features_sv = sv[["id"] + clinical_cols].copy()

features_sv = features_sv.rename(columns={
    c: f"sv_{c}" for c in clinical_cols
})

print("\nColunas de sinais vitais utilizadas:")
for c in clinical_cols:
    print("-", c)

# =========================
# BASE FINAL DE FEATURES
# =========================
features = base.copy()
features = features.merge(features_lab, on="id", how="left")
features = features.merge(features_sv, on="id", how="left")

# =========================
# VARIÁVEIS DERIVADAS
# =========================
if "creatinina_delta_48h" in features.columns:
    features["creatinina_aumento_48h"] = (features["creatinina_delta_48h"] > 0).astype(int)

if "idade_recalculada" in features.columns:
    features["idade_70mais"] = (features["idade_recalculada"] >= 70).astype(int)
    features["idade_80mais"] = (features["idade_recalculada"] >= 80).astype(int)

if "IMC_final" in features.columns:
    features["obesidade_imc"] = (features["IMC_final"] >= 30).astype(int)

# =========================
# COMPLETUDE
# =========================
novas_features = [
    c for c in features.columns
    if c not in base.columns
]

completude = []

for c in novas_features:
    completude.append([
        c,
        int(features[c].notna().sum()),
        int(features[c].isna().sum()),
        round(features[c].notna().mean() * 100, 1)
    ])

completude_df = pd.DataFrame(
    completude,
    columns=["variavel", "n_preenchido", "n_ausente", "percentual_preenchido"]
).sort_values("percentual_preenchido", ascending=True)

# =========================
# SALVAR
# =========================
features_path_pkl = BASE_OFICIAL / "coorte_704_features_clinicas_v1.pkl"
features_path_csv = BASE_OFICIAL / "coorte_704_features_clinicas_v1.csv"
features_path_xlsx = BASE_OFICIAL / "coorte_704_features_clinicas_v1.xlsx"

features.to_pickle(features_path_pkl)
features.to_csv(features_path_csv, index=False, sep=";")
features.to_excel(features_path_xlsx, index=False)

completude_df.to_excel(
    OUTPUT_TABELAS / "completude_features_clinicas.xlsx",
    index=False
)

print("\nArquivos gerados:")
print(features_path_pkl)
print(features_path_csv)
print(features_path_xlsx)
print(OUTPUT_TABELAS / "completude_features_clinicas.xlsx")

print("\nResumo:")
print("N:", features.shape[0])
print("Colunas totais:", features.shape[1])
print("Novas features criadas:", len(novas_features))
print("Features laboratoriais:", len([c for c in novas_features if "_48h" in c]))
print("Features sinais vitais:", len([c for c in novas_features if c.startswith("sv_")]))

print("\n==============================")
print("FEATURES CLÍNICAS CONSTRUÍDAS")
print("==============================\n")
