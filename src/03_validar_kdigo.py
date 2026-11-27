from config import *

import pandas as pd
import numpy as np
from pathlib import Path

print("\n==============================")
print("AUDITORIA CIENTÍFICA DA BASE FINAL")
print("==============================")

ROOT = Path(".")
BASES = ROOT / "bases"
OUT = ROOT / "outputs" / "auditorias"
OUT.mkdir(parents=True, exist_ok=True)

base = pd.read_pickle(BASES / "base_704_final.pkl")

# =========================
# 1. RESUMO GERAL
# =========================
resumo = {
    "N total": base.shape[0],
    "Óbitos n": int(base["mortalidade"].sum()),
    "Óbitos %": round(base["mortalidade"].mean() * 100, 1),
    "IRA total n": int(base["IRA"].sum()),
    "IRA total %": round(base["IRA"].mean() * 100, 1),
    "IRA 48h n": int(base["IRA_48h"].sum()),
    "IRA 48h %": round(base["IRA_48h"].mean() * 100, 1),
    "IRA 7 dias n": int(base["IRA_7dias"].sum()),
    "IRA 7 dias %": round(base["IRA_7dias"].mean() * 100, 1),
    "LOS mediana": base["LOS"].median(),
    "LOS Q1": base["LOS"].quantile(0.25),
    "LOS Q3": base["LOS"].quantile(0.75),
}

resumo_df = pd.DataFrame(
    [{"Indicador": k, "Valor": v} for k, v in resumo.items()]
)

# =========================
# 2. RESUMO KDIGO
# =========================
resumo_kdigo = (
    base["criterio_KDIGO"]
    .value_counts(dropna=False)
    .reset_index()
)
resumo_kdigo.columns = ["criterio_KDIGO", "n"]
resumo_kdigo["percentual"] = (
    resumo_kdigo["n"] / base.shape[0] * 100
).round(1)

resumo_estagio = (
    base["KDIGO_estagio"]
    .value_counts(dropna=False)
    .sort_index()
    .reset_index()
)
resumo_estagio.columns = ["KDIGO_estagio", "n"]
resumo_estagio["percentual"] = (
    resumo_estagio["n"] / base.shape[0] * 100
).round(1)

# =========================
# 3. RASTREIO COMPLETO DE CREATININA
# =========================
cols_creat = [
    "id",
    "n_creatininas",
    "creatinina_basal",
    "data_creatinina_basal",
    "fonte_creatinina_basal",
    "creatinina_pico_ate_7d_ou_alta",
    "data_creatinina_pico",
    "delta_creatinina_abs_max",
    "delta_creatinina_rel_max",
    "IRA_48h",
    "IRA_7dias",
    "IRA",
    "criterio_KDIGO",
    "KDIGO_estagio",
    "data_primeiro_criterio_IRA",
    "tempo_ate_IRA_horas",
]

rastreamento = base[[c for c in cols_creat if c in base.columns]].copy()

# =========================
# 4. OUTLIERS E PENDÊNCIAS
# =========================
auditorias = []

def add_audit(cond, tipo, detalhe):
    temp = base.loc[cond, ["id"]].copy()
    if temp.empty:
        return
    temp["tipo"] = tipo
    temp["detalhe"] = detalhe
    auditorias.append(temp)

add_audit(base["data_nasc"].isna(), "Data nascimento", "Ausente ou inválida")
add_audit(base["data_alta"].isna(), "Data alta", "Ausente ou inválida")
add_audit(base["LOS"].isna(), "LOS", "Ausente ou inválido")
add_audit(base["LOS"] < 0, "LOS", "LOS negativo")
add_audit(base["idade_recalculada"] < 18, "Idade", "Menor que 18 anos")
add_audit(base["idade_recalculada"] > 110, "Idade", "Maior que 110 anos")
add_audit(base["Altura (cm)"] < 120, "Altura", "Menor que 120 cm")
add_audit(base["Altura (cm)"] > 220, "Altura", "Maior que 220 cm")
add_audit(base["Peso (kilograms)"] < 30, "Peso", "Menor que 30 kg")
add_audit(base["Peso (kilograms)"] > 250, "Peso", "Maior que 250 kg")
add_audit(base["IMC_final"] < 12, "IMC", "Menor que 12")
add_audit(base["IMC_final"] > 70, "IMC", "Maior que 70")
add_audit(base["creatinina_basal"].isna(), "Creatinina", "Sem creatinina disponível")

auditoria_df = (
    pd.concat(auditorias, ignore_index=True)
    if auditorias
    else pd.DataFrame(columns=["id", "tipo", "detalhe"])
)

# =========================
# 5. COMPARAÇÃO CONCEITUAL: ALGORITMO ANTIGO VS NOVO
# =========================
# O algoritmo antigo equivalia, aproximadamente, a:
# aumento absoluto >=0,3 OU relativo >=1,5 em até 7 dias.
# Como a base final só guarda os critérios novos, essa aba documenta
# a diferença metodológica.
comparacao_metodologica = pd.DataFrame({
    "Algoritmo": [
        "Algoritmo antigo",
        "Algoritmo final KDIGO"
    ],
    "Definição": [
        "Aumento absoluto ≥0,3 mg/dL OU aumento ≥1,5x, ambos avaliados em até 7 dias",
        "Aumento absoluto ≥0,3 mg/dL em até 48h OU aumento ≥1,5x em até 7 dias, censurado pela alta"
    ],
    "IRA_n": [
        "249 na versão anterior",
        int(base["IRA"].sum())
    ],
    "IRA_percentual": [
        "35,4%",
        f"{base['IRA'].mean()*100:.1f}%".replace(".", ",")
    ]
})

# =========================
# 6. BASE APENAS COM IRA
# =========================
casos_ira = rastreamento[rastreamento["IRA"] == 1].copy()

# =========================
# 7. SALVAR AUDITORIA
# =========================
output = OUT / "Auditoria_Cientifica_Base_704_Final.xlsx"

with pd.ExcelWriter(output) as writer:
    resumo_df.to_excel(writer, sheet_name="Resumo_geral", index=False)
    resumo_kdigo.to_excel(writer, sheet_name="Resumo_KDIGO", index=False)
    resumo_estagio.to_excel(writer, sheet_name="Estagios_KDIGO", index=False)
    rastreamento.to_excel(writer, sheet_name="Rastreamento_creatinina", index=False)
    casos_ira.to_excel(writer, sheet_name="Casos_IRA", index=False)
    auditoria_df.to_excel(writer, sheet_name="Pendencias_outliers", index=False)
    comparacao_metodologica.to_excel(writer, sheet_name="Comparacao_algoritmos", index=False)

print("\n==============================")
print("AUDITORIA FINALIZADA")
print("==============================")
print("Arquivo gerado:")
print(output)
print("\nResumo:")
print(resumo_df)
print("\nCritérios KDIGO:")
print(resumo_kdigo)
print("\nPendências/outliers:", auditoria_df.shape[0])
print("==============================\n")
