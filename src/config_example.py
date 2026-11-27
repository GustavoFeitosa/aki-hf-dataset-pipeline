"""Configuration template.

Copy this file to ``config.py`` and edit the paths below. ``config.py`` is
listed in .gitignore and must never be committed, because it holds local
paths and the secret pseudonymization seed.
"""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Raw institutional exports (not distributed)
DADOS_BRUTOS = PROJECT_ROOT / "data_raw"
REDCAP = DADOS_BRUTOS / "registry_export.xlsx"          # REDCap clinical registry export
OBITOS = DADOS_BRUTOS / "outcomes_death_los.xlsx"        # in-hospital death and length of stay
LAB_TOTAL = DADOS_BRUTOS / "lab_all_results.csv"         # all laboratory results during hospitalization
LAB48H = DADOS_BRUTOS / "lab_first_48h.csv"              # laboratory results in the first 48 h
SV48H = DADOS_BRUTOS / "vitals_first_48h.csv"            # nursing vital-sign summary
VITAL_SIGNS_XLS_DIR = DADOS_BRUTOS / "vital_signs_xls"   # one nursing-record export per hospitalization

# Secret seed for study-ID permutation (script 32). Keep it private.
PSEUDONYM_SEED = 0  # replace with a private integer

# Working folders
BASES = PROJECT_ROOT / "bases"
BASE_OFICIAL = BASES / "oficial"
BASE_HISTORICO = BASES / "historico"
BASE_AUDITORIAS = BASES / "auditorias"
OUTPUTS = PROJECT_ROOT / "outputs"
OUTPUT_TABELAS = OUTPUTS / "tabelas"
OUTPUT_FIGURAS = OUTPUTS / "figuras"
OUTPUT_AUDITORIAS = OUTPUTS / "auditorias"
OUTPUT_MODELOS = OUTPUTS / "modelos"
OUTPUT_LOGS = OUTPUTS / "logs"
MANUSCRITOS = PROJECT_ROOT / "manuscritos"
DOCUMENTACAO = PROJECT_ROOT / "documentacao"

BASE_OFICIAL_PKL = BASE_OFICIAL / "coorte_704_oficial_v1.pkl"
BASE_OFICIAL_XLSX = BASE_OFICIAL / "coorte_704_oficial_v1.xlsx"
BASE_OFICIAL_CSV = BASE_OFICIAL / "coorte_704_oficial_v1.csv"

for pasta in [BASE_OFICIAL, BASE_HISTORICO, BASE_AUDITORIAS, OUTPUT_TABELAS, OUTPUT_FIGURAS,
              OUTPUT_AUDITORIAS, OUTPUT_MODELOS, OUTPUT_LOGS, MANUSCRITOS, DOCUMENTACAO]:
    pasta.mkdir(parents=True, exist_ok=True)
