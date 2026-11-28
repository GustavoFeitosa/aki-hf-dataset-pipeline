# AKI-HF integrated clinical dataset: construction pipeline

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24613933.svg)](https://doi.org/10.5281/zenodo.24613933)

Code used to build, quality-check and de-identify the integrated tabular dataset described in:

> Feitosa GF, Schettini FAM, Ritt LEF, Sperandio Nascimento EG. *An integrated clinical dataset of hospitalizations for heart failure for acute kidney injury research* (submitted to Health and Technology).

The pipeline links a prospective heart-failure registry (REDCap) with laboratory results and nursing vital-sign records, classifies acute kidney injury (AKI) by the KDIGO serum-creatinine criteria, engineers clinical features, and produces a de-identified analytical dataset of 704 hospitalizations.

**No data are included in this repository.** Raw institutional exports and all derived datasets contain health information and are not public. The de-identified analytical dataset may be requested from the corresponding author (see *Data access*).

## Requirements

Python ≥ 3.10 and the packages in `requirements.txt`:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

```bash
cp src/config_example.py src/config.py
```

Edit `src/config.py` to point to the local raw exports and set a private `PSEUDONYM_SEED`. `config.py` is git-ignored and must not be committed.

Expected raw inputs (institution-specific formats; column names are documented in the scripts):

| Variable | Content |
|---|---|
| `REDCAP` | Registry export: demographics, comorbidities, admission data |
| `OBITOS` | In-hospital death and discharge dates |
| `LAB_TOTAL` | All laboratory results during the hospitalization (long format) |
| `LAB48H` | Laboratory results in the first 48 h |
| `SV48H` | Summary of nursing vital signs |
| `VITAL_SIGNS_XLS_DIR` | One nursing-record export per hospitalization |

## Pipeline

Run from `src/` in the order below.

| Step | Script | Purpose |
|---|---|---|
| 1 | `01_construir_coorte.py` | Links registry, outcomes, laboratory and vital-sign sources; keeps hospitalizations present in all sources (no outcome classification at this step) |
| — | *manual review* | Record-level review of the linked base, saved as `bases/base_704_v2.xlsx` (inconsistent records flagged and resolved) |
| 2 | `02_processar_base_oficial.py` | Dates, length of stay, age; KDIGO AKI classification (baseline = first in-hospital creatinine; ≥0.3 mg/dL within 48 h or ≥1.5× baseline within 7 days); stage; official cohort file |
| 3 | `03_validar_kdigo.py` | Independent re-check of the KDIGO classification |
| 4 | `04_analise_descritiva.py` | Descriptive statistics of the cohort |
| 5 | `05_construir_features_clinicas.py` | Laboratory and vital-sign summaries in the first 48 h (first, last, min, max, mean, n, delta) |
| 6 | `12_recriar_bases_temporais_definitivas.py` | Admission and 48 h analytic bases |
| 7 | `15_extrair_sinais_vitais_xls.py` | Parses per-hospitalization nursing exports |
| 8 | `16_auditar_integracao_sinais_vitais.py` | Audit of vital-sign linkage coverage |
| 9 | `17_integrar_sinais_vitais_por_janela.py` | Vital signs from 24 h before admission to discharge; 48 h window from the first record (first, 48 h mean, min, max, SD) |
| 10 | `18_congelar_dataset_clinico.py` | Freezes the clinical dataset |
| 11 | `19_tabela1_caracteristicas_IRA.py` | Table 1 by AKI status (Shapiro–Wilk → mean ± SD or median [IQR]; Welch t / Mann–Whitney; χ² / Fisher) |
| 12 | `26_features_derivadas_clinicas.py` | Derived clinical features |
| 13 | `27_features_hemodinamicas.py` | Hemodynamic features |
| 14 | `28_features_laboratoriais.py` | Laboratory-derived features |
| 15 | `30_congelar_dataset_tabular_final.py` | Final tabular dataset and data dictionary |
| 16 | `31_preparar_tabelas_artigo1.py` | Completeness and descriptive tables for the manuscript |
| 17 | `32_criar_bases_deidentificadas.py` | Pseudonymized master file, de-identified analytical file, restricted linkage key and privacy audit |

Note: script numbers follow the original development history; gaps correspond to modelling scripts that are outside the scope of the dataset article.

## De-identification

Step 17 replaces source identifiers with random study IDs (`P####` per patient, `H####` per hospitalization) using a private seed, removes direct identifiers, file names and timestamps that allow re-identification, and writes a privacy audit. The linkage key is stored separately with restricted access and is never shared.

## Data access

The de-identified analytical dataset may be made available by the corresponding author upon reasonable request, for scientifically justified research purposes, subject to approval by the institutional Research Ethics Committee (CAAE 00387418.5.0000.5520) and to a data use agreement.

Contact: Gustavo Freitas Feitosa — gustavo.feitosa@aln.senaicimatec.edu.br

## License

Code released under the MIT License (see `LICENSE`).

## Citation

If you use this code, please cite the article above and the archived release:

> Feitosa GF. *AKI-HF integrated clinical dataset: construction pipeline* (v1.0.0). Zenodo; 2026. https://doi.org/10.5281/zenodo.24613933
