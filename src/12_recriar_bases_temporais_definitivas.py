from config import *
import pandas as pd
import numpy as np

print("\n==============================")
print("12 - RECRIAR BASES TEMPORAIS DEFINITIVAS")
print("==============================")

oficial = pd.read_pickle(BASE_OFICIAL_PKL)
features = pd.read_pickle(BASE_OFICIAL / "coorte_704_features_clinicas_v1.pkl")

oficial["id"] = oficial["id"].astype(str)
features["id"] = features["id"].astype(str)

# =========================
# Variáveis clínicas basais
# =========================
clinicas = [
    "id",
    "idade_recalculada",
    "Sexo",
    "IMC_final",
    "Comorbidades (choice=Hipertensão)",
    "Comorbidades (choice=Diabetes)",
    "Comorbidades (choice=Dislipidemia)",
    "Comorbidades (choice=DPOC)",
    "Comorbidades (choice=Insuficiência renal crônica)",
    "Comorbidades (choice=Doença arterial coronarina)",
    "Comorbidades (choice=Infarto prévio)",
    "Comorbidades (choice=AVC isquêmico prévio)",
    "Comorbidades (choice=Fibrilação atrial)",
    "Tabagismo",
    "Dispositivo cardíaco",
]

clinicas = [c for c in clinicas if c in oficial.columns]

base_clinica = oficial[clinicas].copy()

# =========================
# Laboratórios/sinais de admissão
# =========================
admissao_features = []

for c in features.columns:
    cl = c.lower()

    if "primeiro_48h" in cl:
        admissao_features.append(c)

    if cl.startswith("sv_"):
        if not any(x in cl for x in ["dt_", "data", "hora", "inicio", "fim", "prontuario", "internacao"]):
            admissao_features.append(c)

admissao_features = list(dict.fromkeys(admissao_features))

features_adm = features[["id"] + admissao_features].copy()

# =========================
# Base admissão definitiva
# =========================
desfechos = ["id", "IRA", "IRA_48h", "IRA_7dias", "mortalidade", "LOS"]
desfechos = [c for c in oficial.columns if c in desfechos]

base_adm = oficial[desfechos].merge(base_clinica, on="id", how="left")
base_adm = base_adm.merge(features_adm, on="id", how="left")

# remover duplicatas de IMC/idade se surgirem
base_adm = base_adm.loc[:, ~base_adm.columns.duplicated()]

# =========================
# Base 48h definitiva
# =========================
features_48h = []

for c in features.columns:
    cl = c.lower()

    if any(x in cl for x in ["primeiro_48h", "ultimo_48h", "delta_48h"]):
        features_48h.append(c)

    if cl.startswith("sv_"):
        if not any(x in cl for x in ["dt_", "data", "hora", "inicio", "fim", "prontuario", "internacao"]):
            features_48h.append(c)

features_48h = list(dict.fromkeys(features_48h))

features_48 = features[["id"] + features_48h].copy()

base_48h = oficial[desfechos].merge(base_clinica, on="id", how="left")
base_48h = base_48h.merge(features_48, on="id", how="left")
base_48h = base_48h.loc[:, ~base_48h.columns.duplicated()]

# Para modelo 48h de IRA, excluir quem já teve IRA em 48h
base_48h_modelo_ira = base_48h[base_48h["IRA_48h"] == 0].copy()
base_48h_modelo_ira["desfecho_IRA_7dias_pos48h"] = base_48h_modelo_ira["IRA_7dias"]

# =========================
# Codificar sexo para modelagem
# =========================
for df in [base_adm, base_48h, base_48h_modelo_ira]:
    if "Sexo" in df.columns:
        s = df["Sexo"].astype(str).str.lower()
        df["sexo_masculino"] = s.str.contains("masc").astype(int)

# =========================
# Salvar
# =========================
base_adm.to_pickle(BASE_OFICIAL / "coorte_704_modelo_admissao_v2.pkl")
base_adm.to_csv(BASE_OFICIAL / "coorte_704_modelo_admissao_v2.csv", sep=";", index=False)
base_adm.to_excel(BASE_OFICIAL / "coorte_704_modelo_admissao_v2.xlsx", index=False)

base_48h.to_pickle(BASE_OFICIAL / "coorte_704_modelo_48h_todos_v2.pkl")
base_48h.to_csv(BASE_OFICIAL / "coorte_704_modelo_48h_todos_v2.csv", sep=";", index=False)
base_48h.to_excel(BASE_OFICIAL / "coorte_704_modelo_48h_todos_v2.xlsx", index=False)

base_48h_modelo_ira.to_pickle(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v2.pkl")
base_48h_modelo_ira.to_csv(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v2.csv", sep=";", index=False)
base_48h_modelo_ira.to_excel(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v2.xlsx", index=False)

pd.DataFrame({"variavel": base_adm.columns}).to_excel(
    OUTPUT_TABELAS / "variaveis_modelo_admissao_v2.xlsx",
    index=False
)

pd.DataFrame({"variavel": base_48h_modelo_ira.columns}).to_excel(
    OUTPUT_TABELAS / "variaveis_modelo_48h_IRA7_v2.xlsx",
    index=False
)

print("\nBase admissão v2:")
print("N:", base_adm.shape[0])
print("Colunas:", base_adm.shape[1])
print("IRA:", int(base_adm["IRA"].sum()))
print("Mortalidade:", int(base_adm["mortalidade"].sum()))
print("LOS mediana:", base_adm["LOS"].median())

print("\nBase 48h IRA7 v2:")
print("N:", base_48h_modelo_ira.shape[0])
print("Colunas:", base_48h_modelo_ira.shape[1])
print("IRA 7 dias pós-48h:", int(base_48h_modelo_ira["desfecho_IRA_7dias_pos48h"].sum()))

print("\nArquivos criados:")
print("coorte_704_modelo_admissao_v2.*")
print("coorte_704_modelo_48h_todos_v2.*")
print("coorte_704_modelo_48h_IRA7_v2.*")

print("\n==============================")
print("BASES TEMPORAIS DEFINITIVAS CRIADAS")
print("==============================\n")
