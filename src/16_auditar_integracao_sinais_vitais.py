from config import *
import pandas as pd

print("\n==============================")
print("16 - AUDITORIA DA INTEGRAÇÃO DOS SINAIS VITAIS")
print("==============================")

coorte = pd.read_pickle(BASE_OFICIAL_PKL)
sv = pd.read_pickle(BASE_OFICIAL / "sinais_vitais_extraidos_v1.pkl")
adm_v3 = pd.read_pickle(BASE_OFICIAL / "coorte_704_modelo_admissao_v3.pkl")

for df in [coorte, sv, adm_v3]:
    df["id"] = df["id"].astype(str).str.strip()

ids_coorte = set(coorte["id"])
ids_sv = set(sv["id"])

ids_com_sv = ids_coorte & ids_sv
ids_sem_sv = ids_coorte - ids_sv
ids_sv_fora_coorte = ids_sv - ids_coorte

resumo = pd.DataFrame({
    "Indicador": [
        "Internações na coorte oficial",
        "Internações com sinais vitais extraídos",
        "Internações da coorte com sinais vitais",
        "Internações da coorte sem sinais vitais",
        "Arquivos de sinais vitais fora da coorte",
        "IDs duplicados em sinais vitais"
    ],
    "Valor": [
        len(ids_coorte),
        len(ids_sv),
        len(ids_com_sv),
        len(ids_sem_sv),
        len(ids_sv_fora_coorte),
        int(sv["id"].duplicated().sum())
    ]
})

sem_sv = pd.DataFrame({"id": sorted(ids_sem_sv)})
fora_coorte = pd.DataFrame({"id": sorted(ids_sv_fora_coorte)})

comp_cols = [
    "fc_primeiro",
    "fr_primeiro",
    "temp_primeiro",
    "pas_primeiro",
    "pad_primeiro",
    "pam_primeiro",
    "glicemia_primeiro",
]

completude = []

for c in comp_cols:
    if c in adm_v3.columns:
        completude.append([
            c,
            int(adm_v3[c].notna().sum()),
            int(adm_v3[c].isna().sum()),
            round(adm_v3[c].notna().mean() * 100, 1)
        ])

completude = pd.DataFrame(
    completude,
    columns=["variavel", "n_preenchido", "n_ausente", "percentual_preenchido"]
)

out = OUTPUT_AUDITORIAS / "Auditoria_integracao_sinais_vitais.xlsx"

with pd.ExcelWriter(out) as writer:
    resumo.to_excel(writer, sheet_name="Resumo", index=False)
    sem_sv.to_excel(writer, sheet_name="Coorte_sem_SV", index=False)
    fora_coorte.to_excel(writer, sheet_name="SV_fora_coorte", index=False)
    completude.to_excel(writer, sheet_name="Completude_SV", index=False)

print("\nResumo:")
print(resumo)

print("\nCompletude:")
print(completude)

print("\nArquivo gerado:")
print(out)

print("\n==============================")
print("AUDITORIA CONCLUÍDA")
print("==============================\n")
