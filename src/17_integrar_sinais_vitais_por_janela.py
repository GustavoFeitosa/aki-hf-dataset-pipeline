from config import *
from pathlib import Path
import pandas as pd
import numpy as np
import xlrd

print("\n==============================")
print("17 - INTEGRAR SINAIS VITAIS POR JANELA TEMPORAL")
print("==============================")

PASTA_SV = VITAL_SIGNS_XLS_DIR

arquivos = sorted(list(PASTA_SV.glob("*.XLS")) + list(PASTA_SV.glob("*.xls")))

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
            row["arquivo"] = arq.name
            linhas.append(row)

    except Exception as e:
        print(f"Erro em {arq.name}: {e}")

sv = pd.DataFrame(linhas)

sv["pac_reg"] = pd.to_numeric(sv["pac_reg"], errors="coerce").astype("Int64").astype(str)
sv["dtregistro"] = pd.to_datetime(sv["dtregistro"], errors="coerce", dayfirst=True)

mapa = {
    "fc": "freqcard",
    "fr": "freqresp",
    "temp": "temp",
    "pas": "presis",
    "pad": "predis",
    "pam": "premedia",
    "glicemia": "gliccapilar",
}

for novo, antigo in mapa.items():
    if antigo in sv.columns:
        sv[novo] = pd.to_numeric(
            sv[antigo].astype(str).str.replace(",", ".", regex=False),
            errors="coerce"
        )

sv = sv.dropna(subset=["pac_reg", "dtregistro"]).copy()

coorte = pd.read_pickle(BASE_OFICIAL_PKL)

coorte["id"] = coorte["id"].astype(str).str.strip()
coorte["prontuario"] = coorte["id"].astype(str).str.split("_").str[-1]

coorte["data_adm_ref"] = pd.to_datetime(coorte["data_adm_recalculada"], errors="coerce")
coorte["data_alta_ref"] = pd.to_datetime(coorte["data_alta"], errors="coerce")

resultados = []
auditoria = []

for _, row in coorte.iterrows():

    id_ = row["id"]
    pront = str(row["prontuario"])
    data_adm = row["data_adm_ref"]
    data_alta = row["data_alta_ref"]

    if pd.isna(data_adm) or pd.isna(data_alta):
        auditoria.append({
            "id": id_,
            "prontuario": pront,
            "status": "sem_data_adm_ou_alta",
            "n_registros_janela": 0
        })
        continue

    inicio = data_adm - pd.Timedelta(days=1)
    fim = data_alta.normalize() + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)

    temp = sv[
        (sv["pac_reg"] == pront)
        & (sv["dtregistro"] >= inicio)
        & (sv["dtregistro"] <= fim)
    ].copy()

    if temp.empty:
        auditoria.append({
            "id": id_,
            "prontuario": pront,
            "status": "sem_sinais_vitais_na_janela",
            "n_registros_janela": 0
        })
        continue

    temp = temp.sort_values("dtregistro")

    primeiro = temp.iloc[0]

    # Janela 48h a partir do primeiro sinal vital encontrado
    inicio_48h = primeiro["dtregistro"]
    fim_48h = inicio_48h + pd.Timedelta(hours=48)

    temp48 = temp[
        (temp["dtregistro"] >= inicio_48h)
        & (temp["dtregistro"] <= fim_48h)
    ].copy()

    d = {
        "id": id_,
        "prontuario": pront,
        "sv_primeira_datahora_janela": primeiro["dtregistro"],
        "sv_n_medidas_janela": temp.shape[0],
        "sv_n_medidas_48h_real": temp48.shape[0],
        "sv_arquivo_origem": primeiro.get("arquivo", "")
    }

    for v in mapa.keys():
        if v in temp.columns:
            d[f"{v}_primeiro"] = primeiro[v]
            d[f"{v}_media_48h_real"] = temp48[v].mean()
            d[f"{v}_min_48h_real"] = temp48[v].min()
            d[f"{v}_max_48h_real"] = temp48[v].max()
            d[f"{v}_dp_48h_real"] = temp48[v].std()

    resultados.append(d)

    auditoria.append({
        "id": id_,
        "prontuario": pront,
        "status": "integrado",
        "n_registros_janela": temp.shape[0],
        "primeiro_registro": primeiro["dtregistro"],
        "arquivo_origem": primeiro.get("arquivo", "")
    })

features_sv = pd.DataFrame(resultados)
auditoria_df = pd.DataFrame(auditoria)

for c in features_sv.columns:
    if c not in ["id", "prontuario", "sv_primeira_datahora_janela", "sv_arquivo_origem"]:
        features_sv[c] = pd.to_numeric(features_sv[c], errors="coerce").round(2)

# Carregar bases temporais definitivas v2
base_adm = pd.read_pickle(BASE_OFICIAL / "coorte_704_modelo_admissao_v2.pkl")
base_48h = pd.read_pickle(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v2.pkl")

for df in [base_adm, base_48h, features_sv]:
    df["id"] = df["id"].astype(str).str.strip()

base_adm_v4 = base_adm.merge(features_sv.drop(columns=["prontuario"], errors="ignore"), on="id", how="left")
base_48h_v4 = base_48h.merge(features_sv.drop(columns=["prontuario"], errors="ignore"), on="id", how="left")

features_sv.to_pickle(BASE_OFICIAL / "sinais_vitais_por_janela_v1.pkl")
features_sv.to_csv(BASE_OFICIAL / "sinais_vitais_por_janela_v1.csv", sep=";", index=False)
features_sv.to_excel(BASE_OFICIAL / "sinais_vitais_por_janela_v1.xlsx", index=False)

base_adm_v4.to_pickle(BASE_OFICIAL / "coorte_704_modelo_admissao_v4.pkl")
base_adm_v4.to_csv(BASE_OFICIAL / "coorte_704_modelo_admissao_v4.csv", sep=";", index=False)
base_adm_v4.to_excel(BASE_OFICIAL / "coorte_704_modelo_admissao_v4.xlsx", index=False)

base_48h_v4.to_pickle(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v4.pkl")
base_48h_v4.to_csv(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v4.csv", sep=";", index=False)
base_48h_v4.to_excel(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v4.xlsx", index=False)

comp = []
for c in features_sv.columns:
    comp.append([
        c,
        int(features_sv[c].notna().sum()),
        int(features_sv[c].isna().sum()),
        round(features_sv[c].notna().mean() * 100, 1)
    ])

comp_df = pd.DataFrame(
    comp,
    columns=["variavel", "n_preenchido", "n_ausente", "percentual_preenchido"]
)

out_auditoria = OUTPUT_AUDITORIAS / "Auditoria_SV_por_janela_temporal.xlsx"

with pd.ExcelWriter(out_auditoria) as writer:
    auditoria_df.to_excel(writer, sheet_name="auditoria", index=False)
    comp_df.to_excel(writer, sheet_name="completude", index=False)

print("\nResumo:")
print("Arquivos XLS processados:", len(arquivos))
print("Registros SV lidos:", sv.shape[0])
print("Internações integradas:", (auditoria_df["status"] == "integrado").sum())
print("Internações sem SV na janela:", (auditoria_df["status"] == "sem_sinais_vitais_na_janela").sum())

print("\nBase admissão v4:", base_adm_v4.shape)
print("Base 48h v4:", base_48h_v4.shape)

print("\nCompletude dos primeiros sinais vitais na coorte:")
for v in ["fc", "fr", "temp", "pas", "pad", "pam", "glicemia"]:
    col = f"{v}_primeiro"
    if col in base_adm_v4.columns:
        print(col, ":", int(base_adm_v4[col].notna().sum()), "/", base_adm_v4.shape[0])

print("\nArquivos criados:")
print(BASE_OFICIAL / "sinais_vitais_por_janela_v1.xlsx")
print(BASE_OFICIAL / "coorte_704_modelo_admissao_v4.xlsx")
print(BASE_OFICIAL / "coorte_704_modelo_48h_IRA7_v4.xlsx")
print(out_auditoria)

print("\n==============================")
print("INTEGRAÇÃO POR JANELA CONCLUÍDA")
print("==============================\n")
