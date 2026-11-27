from config import *
import pandas as pd
import numpy as np
import statsmodels.api as sm
from scipy.stats import spearmanr

print("\n==============================")
print("26 - FEATURES CLÍNICAS DERIVADAS")
print("==============================")

base = pd.read_pickle(BASE_OFICIAL / "coorte_704_analise_clinica_v1.pkl")
df = base.copy()

def num(c):
    if c in df.columns:
        return pd.to_numeric(df[c], errors="coerce")
    return pd.Series(np.nan, index=df.index)

def binaria(cond):
    return pd.Series(np.where(cond, 1, 0), index=df.index).astype(float)

# =========================
# Features hemodinâmicas
# =========================
df["pressao_pulso_primeira"] = num("pas_primeiro") - num("pad_primeiro")
df["indice_choque_primeiro"] = num("fc_primeiro") / num("pas_primeiro")

# =========================
# Features laboratoriais
# =========================
df["razao_ureia_creatinina"] = num("ureia_primeiro_48h") / num("creatinina_primeiro_48h")
df["razao_ntprobnp_creatinina"] = num("ntprobnp_primeiro_48h") / num("creatinina_primeiro_48h")

# =========================
# Marcadores clínicos binários
# =========================
df["hiponatremia"] = binaria(num("sodio_primeiro_48h") < 135)
df["hipercalemia"] = binaria(num("potassio_primeiro_48h") > 5.0)
df["hipocalemia"] = binaria(num("potassio_primeiro_48h") < 3.5)
df["taquipneia"] = binaria(num("fr_primeiro") >= 22)
df["pas_baixa_100"] = binaria(num("pas_primeiro") < 100)
df["indice_choque_elevado"] = binaria(df["indice_choque_primeiro"] > 0.7)

# Anemia por sexo
sexo = df["Sexo"].astype(str).str.lower() if "Sexo" in df.columns else pd.Series("", index=df.index)
hb = num("hemoglobina_primeiro_48h")

df["anemia"] = np.nan
df.loc[sexo.str.contains("masc", na=False), "anemia"] = (hb < 13).astype(float)
df.loc[sexo.str.contains("fem", na=False), "anemia"] = (hb < 12).astype(float)

# =========================
# Lista de features criadas
# =========================
features = [
    "pressao_pulso_primeira",
    "indice_choque_primeiro",
    "razao_ureia_creatinina",
    "razao_ntprobnp_creatinina",
    "hiponatremia",
    "hipercalemia",
    "hipocalemia",
    "taquipneia",
    "pas_baixa_100",
    "indice_choque_elevado",
    "anemia",
]

# =========================
# Relatório de completude
# =========================
relatorio = []

for c in features:
    s = pd.to_numeric(df[c], errors="coerce")
    relatorio.append({
        "variavel": c,
        "n_preenchido": int(s.notna().sum()),
        "n_ausente": int(s.isna().sum()),
        "percentual_preenchido": round(s.notna().mean()*100, 1),
        "media": round(s.mean(), 3),
        "mediana": round(s.median(), 3),
        "min": round(s.min(), 3),
        "max": round(s.max(), 3),
    })

relatorio = pd.DataFrame(relatorio)

# =========================
# Associação exploratória
# =========================
assoc = []

for c in features:
    temp = df[[c, "IRA", "mortalidade", "LOS"]].copy()
    temp[c] = pd.to_numeric(temp[c], errors="coerce")

    for desfecho in ["IRA", "mortalidade"]:
        dados = temp[[c, desfecho]].dropna()

        if dados.shape[0] >= 30 and dados[c].nunique() > 1:
            try:
                X = sm.add_constant(dados[c])
                y = dados[desfecho].astype(int)

                modelo = sm.Logit(y, X).fit(disp=False)

                beta = modelo.params[c]
                ic = modelo.conf_int().loc[c]

                assoc.append({
                    "variavel": c,
                    "desfecho": desfecho,
                    "N": dados.shape[0],
                    "OR": round(np.exp(beta), 3),
                    "IC95_inf": round(np.exp(ic[0]), 3),
                    "IC95_sup": round(np.exp(ic[1]), 3),
                    "p": round(modelo.pvalues[c], 4)
                })

            except Exception as e:
                assoc.append({
                    "variavel": c,
                    "desfecho": desfecho,
                    "erro": str(e)
                })

    dados_los = temp[[c, "LOS"]].dropna()

    if dados_los.shape[0] >= 30 and dados_los[c].nunique() > 1:
        rho, p = spearmanr(dados_los[c], dados_los["LOS"])
        assoc.append({
            "variavel": c,
            "desfecho": "LOS",
            "N": dados_los.shape[0],
            "Spearman_rho": round(rho, 3),
            "p": round(p, 4)
        })

assoc = pd.DataFrame(assoc)

# =========================
# Salvar dataset enriquecido
# =========================
df.to_pickle(BASE_OFICIAL / "coorte_704_analise_clinica_features_v1.pkl")
df.to_csv(BASE_OFICIAL / "coorte_704_analise_clinica_features_v1.csv", sep=";", index=False)
df.to_excel(BASE_OFICIAL / "coorte_704_analise_clinica_features_v1.xlsx", index=False)

out = OUTPUT_TABELAS / "Revisao_Metodologica_Features_Derivadas.xlsx"

with pd.ExcelWriter(out) as writer:
    relatorio.to_excel(writer, sheet_name="Completude_features", index=False)
    assoc.to_excel(writer, sheet_name="Associacao_exploratoria", index=False)

print("\nDataset enriquecido:")
print(df.shape)

print("\nArquivo gerado:")
print(out)

print("\nFeatures criadas:")
for f in features:
    print("-", f)

print("\nAssociações exploratórias com p < 0,10:")
if not assoc.empty and "p" in assoc.columns:
    print(assoc[pd.to_numeric(assoc["p"], errors="coerce") < 0.10])
else:
    print("Nenhuma associação calculada.")

print("\n==============================")
print("FEATURES DERIVADAS CONCLUÍDAS")
print("==============================")
