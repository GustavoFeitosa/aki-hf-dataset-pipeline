from config import *
from pathlib import Path
import pandas as pd
import numpy as np
import xlrd

print("\n==============================")
print("15 - EXTRAIR SINAIS VITAIS DOS XLS")
print("==============================")

PASTA_SV = VITAL_SIGNS_XLS_DIR

arquivos = sorted(list(PASTA_SV.glob("*.XLS")) + list(PASTA_SV.glob("*.xls")))

print("Arquivos encontrados:", len(arquivos))

linhas = []

for arq in arquivos:
    try:
        wb = xlrd.open_workbook(str(arq))
        sheet = wb.sheet_by_index(0)

        if sheet.nrows < 2:
            continue

        header = [str(sheet.cell_value(0, c)).strip().lower() for c in range(sheet.ncols)]

        for r in range(1, sheet.nrows):
            row = dict(zip(header, sheet.row_values(r)))
            row["id"] = arq.stem
            row["arquivo"] = arq.name
            linhas.append(row)

    except Exception as e:
        print(f"Erro em {arq.name}: {e}")

sv = pd.DataFrame(linhas)

print("Linhas extraídas:", sv.shape[0])

# =========================
# Limpeza
# =========================
sv["id"] = sv["id"].astype(str).str.strip()

sv["dtregistro"] = pd.to_datetime(
    sv["dtregistro"],
    errors="coerce",
    dayfirst=True
)

variaveis = {
    "fc": "freqcard",
    "fr": "freqresp",
    "temp": "temp",
    "pas": "presis",
    "pad": "predis",
    "pam": "premedia",
    "glicemia": "gliccapilar",
}

for novo, antigo in variaveis.items():
    if antigo in sv.columns:
        sv[novo] = pd.to_numeric(
            sv[antigo].astype(str).str.replace(",", ".", regex=False),
            errors="coerce"
        )

sv = sv.dropna(subset=["dtregistro"])

# =========================
# Extrair primeiro registro e estatísticas 48h
# =========================
sv = sv.sort_values(["id", "dtregistro"])

primeiro = sv.groupby("id").first().reset_index()

features = pd.DataFrame({"id": primeiro["id"]})

features["sv_primeira_datahora"] = primeiro["dtregistro"]

for v in variaveis.keys():
    if v in primeiro.columns:
        features[f"{v}_primeiro"] = primeiro[v]

resumos = []

for id_, g in sv.groupby("id"):
    d = {"id": id_}
    d["sv_n_medidas"] = g.shape[0]

    for v in variaveis.keys():
        if v in g.columns:
            x = pd.to_numeric(g[v], errors="coerce")
            d[f"{v}_media_48h"] = x.mean()
            d[f"{v}_min_48h"] = x.min()
            d[f"{v}_max_48h"] = x.max()
            d[f"{v}_dp_48h"] = x.std()

    resumos.append(d)

resumos = pd.DataFrame(resumos)

features = features.merge(resumos, on="id", how="left")

# arredondar
for c in features.columns:
    if c != "id" and c != "sv_primeira_datahora":
        features[c] = pd.to_numeric(features[c], errors="coerce").round(2)

# =========================
# Merge com bases oficiais
# =========================
base_adm = pd.read_pickle(BASE_OFICIAL / "coorte_704_modelo_admissao_v2.pkl")
base_48h = pd.read_pickle(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v2.pkl")

for df in [base_adm, base_48h]:
    df["id"] = df["id"].astype(str).str.strip()

features["id"] = features["id"].astype(str).str.strip()

base_adm_v3 = base_adm.merge(features, on="id", how="left")
base_48h_v3 = base_48h.merge(features, on="id", how="left")

# =========================
# Salvar
# =========================
features.to_pickle(BASE_OFICIAL / "sinais_vitais_extraidos_v1.pkl")
features.to_csv(BASE_OFICIAL / "sinais_vitais_extraidos_v1.csv", sep=";", index=False)
features.to_excel(BASE_OFICIAL / "sinais_vitais_extraidos_v1.xlsx", index=False)

base_adm_v3.to_pickle(BASE_OFICIAL / "coorte_704_modelo_admissao_v3.pkl")
base_adm_v3.to_csv(BASE_OFICIAL / "coorte_704_modelo_admissao_v3.csv", sep=";", index=False)
base_adm_v3.to_excel(BASE_OFICIAL / "coorte_704_modelo_admissao_v3.xlsx", index=False)

base_48h_v3.to_pickle(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v3.pkl")
base_48h_v3.to_csv(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v3.csv", sep=";", index=False)
base_48h_v3.to_excel(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v3.xlsx", index=False)

# relatório de completude
comp = []
for c in features.columns:
    comp.append([
        c,
        features[c].notna().sum(),
        features[c].isna().sum(),
        round(features[c].notna().mean()*100, 1)
    ])

comp = pd.DataFrame(comp, columns=["variavel", "n_preenchido", "n_ausente", "percentual_preenchido"])
comp.to_excel(OUTPUT_TABELAS / "completude_sinais_vitais_extraidos.xlsx", index=False)

print("\nResumo:")
print("Arquivos XLS processados:", len(arquivos))
print("Internações com sinais vitais extraídos:", features['id'].nunique())
print("Base admissão v3:", base_adm_v3.shape)
print("Base 48h v3:", base_48h_v3.shape)

print("\nCompletude dos primeiros sinais vitais:")
for v in ["fc", "fr", "temp", "pas", "pad", "pam", "glicemia"]:
    col = f"{v}_primeiro"
    if col in features.columns:
        print(col, ":", features[col].notna().sum())

print("\nArquivos criados:")
print(BASE_OFICIAL / "sinais_vitais_extraidos_v1.xlsx")
print(BASE_OFICIAL / "coorte_704_modelo_admissao_v3.xlsx")
print(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v3.xlsx")
print(OUTPUT_TABELAS / "completude_sinais_vitais_extraidos.xlsx")

print("\n==============================")
print("EXTRAÇÃO CONCLUÍDA")
print("==============================\n")
