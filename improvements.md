# QC-VORONOI — Improvements & Roadmap

Este documento reúne os **problemas identificados**, **melhorias propostas** e o **plano de ação** para o projeto **QC-VORONOI** — algoritmo não supervisionado de Controle de Qualidade espacial baseado em Triangulação de Delaunay Point-Out, aplicado a redes de pluviômetros subdiários brasileiras (CEMADEN e Telemetria).

---

## 1. Visão Geral do Projeto

O **QC-VORONOI** avalia um algoritmo de controle de qualidade espacial automatizado e não supervisionado (**Delaunay Point-Out Triangulation**) sobre redes brasileiras de pluviômetros, comparando:

- **`UNIPLU-HQ`** (`data/raw/UNIPLU-HQ/*.zip`): referência espacial (malha de Delaunay) e verdade de base binária (`gauge_code, year` = HQ se presente em `UNIPLU-HQ`, LQ caso contrário).
- **`UNIPLU-RAW`** (`data/raw/UNIPLU-RAW/*.zip`): séries-alvo (contém gauges HQ e LQ) avaliadas contra `UNIPLU-HQ`.

**Período:** `MIN_YEAR = 2014` em diante.
**Redes alvo:** `CEMADEN` e `Telemetria`.

---

## 2. Hierarquia de Execução (4 Fases)

Os notebooks em `notebooks/` e os módulos em `src/qc_voronoi/` seguem estritamente quatro fases cronológicas:

| Fase | Código | Descrição |
|------|--------|-----------|
| **Fase 1** | `1.x` | **Data Engineering:** ingestão `UNIPLU-HQ` / `UNIPLU-RAW` (`year >= 2014`, `network in [CEMADEN, Telemetria]`), construção da verdade de base `(gauge_code, year)`, discretização de eventos de chuva por MIT (`30`, `360`, `1439` min), contagem de dias válidos, persistência em Parquet (Snappy) sob `data/processed/`. |
| **Fase 2** | `2.x` | **Spatial QC:** construção de malhas Delaunay Point-Out a partir de `UNIPLU-HQ`, cálculo de médias de vizinhos circunvizinhos, classificação de estações-ano `UNIPLU-RAW` pelos 4 fatores de qualidade e regra híbrida de maioria (`>= 3` fatores HQ). |
| **Fase 3** | `3.x` | **Parameter Optimization:** tuning de `(P1, P2, MIT)` estritamente na partição de calibração (`2014–2023`) via validação cruzada temporal. |
| **Fase 4** | `4.x` | **Publication Analytics & Held-Out Validation:** avaliação dos parâmetros congelados na partição de teste temporal (`2024–2025`), estratificação por `network`, testes Bootstrap/McNemar/Permutação, exportação de figuras Q1/Elsevier para `outputs/figures/manuscript/`. |

---

## 3. Protocolo de Higiene Temporal (Dois Estágios)

### Estágio 1 — Calibração Cross-Network (`2014–2023`)
- Calibração `(P1, P2, MIT)` global e regional nas 7 áreas homogêneas de precipitação brasileira (`areas_homogeneas.shp`: `North`, `Northeast coast`, `Semiarid`, `Central`, `Southeast`, `Southeast coast`, `South`; fallback Global quando `n < MIN_REGIONAL_SAMPLES = 30`).
- Malha espacial de referência: **`UNIPLU-HQ (CEMADEN)`**.
- Alvo avaliado: **`UNIPLU-RAW (Telemetria)`**.
- Ablation com 6 propriedades (`yearly_rainfall`, `rainfall_events`, `mean_rainfall_intensity`, `mean_rainfall_depth`, `mean_rainfall_duration`, `mean_dry_time`; desempate → LQ).
- Zero same-network leakage.

### Estágio 2 — Teste Multi-Rede (`2024–2025`)
- Avaliação única dos modelos Global e Regional congelados (e linha de base espacial `3-NN`) sobre `2024–2025` nas **duas redes** (`CEMADEN` e `Telemetria`) e nas 7 regiões.
- Comparação via teste McNemar pareado.
- Nunca vazar anos de teste na calibração.

### Isolamento Point-Out
- Sempre excluir `target_code` dos vértices de `UNIPLU-HQ` antes de calcular estatísticas de vizinhos.

---

## 4. Limites Físicos e Padrões de Armazenamento

Nunca hardcodear limites físicos; carregar via `qc_voronoi.utils.env.get_settings()`:

| Parâmetro | Valor | Descrição |
|-----------|-------|-------------|
| `PHYSICAL_LIMIT_MM` | `0.2` mm | Limite físico de precipitação |
| `MIN_YEAR` | `2014` | Ano mínimo de dados |
| `TARGET_NETWORKS` | `CEMADEN`, `Telemetria` | Redes alvo |

Todos os artefatos tabulares processados devem ser persistidos como **Apache Parquet** (`.parquet`, compressão Snappy) sob `data/processed/`.

---

## 5. Protocolos Operacionais Essenciais

### Ambiente (Bootstrap dos Notebooks)
Todo notebook em `notebooks/` deve abrir com a célula canônica `Environment_Bootstrap` (definida em `.agents/AGENTS.md`):

```python
from qc_voronoi.utils.env import setup_environment
setup_environment()
```

### Visualização Científica (Q1 / Elsevier)
- Larguras de coluna: **90 / 140 / 190 mm**.
- Fonte Arial/Helvetica, **7.5–9.5 pt**.
- `pdf.fonttype = 42`.
- Sem títulos globais em-plot (`plt.suptitle()` / título único em `ax.set_title()`).
- Paleta Okabe-Ito (`CB_PALETTE`, segura para daltônicos).
- Exportação tripla via `qc_voronoi.visualization.plots`: `.tiff` 600 DPI LZW + vetor `.pdf` + `.png` 300 DPI.

### Revisão Bibliográfica (Anti-Alucinação)
- Nunca citar DOIs ou papers de memória; verificar via **Crossref/OpenAlex** e registrar em `docs/references/master_literature_review.txt` (35 papers Q1 verificados).

### Documentação Sincronizada
Manter sincronizados com mudanças:
- `docs/planning/methodological_guide.md`
- `docs/article_overview.html`
- `docs/manuscript/figures/methodology_workflow.drawio`
- `docs/summary/*_summary.txt`

### Git e Telemetria
- Seguir `.agents/rules/git_workflow.md` com commits sequenciais de 4 dígitos verbose (`v0001 - <resumo>`).
- Atualizar `docs/telemetry/`.

### Dependências
- Atualizar `requirements.txt` e `README.md` juntos ao adicionar pacotes.

---

## 6. Melhorias Propostas (Roadmap Estruturado)

Este roadmap reforça a metodologia através de 5 dimensões críticas de validação, com 23 melhorias específicas (M-001 a M-023) organizadas por fase e prioridade.

### 1. Validação Espacial e Geográfica

| ID | Melhoria | Fase | Impacto | Justificativa |
|----|----------|------|---------|---------------|
| M-001 | Validação topológica de malhas Delaunay (condições de Delaunay vazio, não-degeneração) | 1 | Alta | Garantir integridade geométrica da malha de referência |
| M-002 | Detecção de pontos outliers geográficos | 1 | Alta | Evitar distorções na triangulação por estações anômalas |
| M-003 | Métrica de densidade de malha por região | 2 | Média | Identificar regiões com baixa cobertura espacial |
| M-004 | Validação cruzada espacial (leave-one-out) | 3 | Alta | Avaliar robustez do algoritmo a remoção de estações |

### 2. Robustez do Algoritmo de Classificação

| ID | Melhoria | Fase | Impacto | Justificativa |
|----|----------|------|---------|---------------|
| M-005 | Análise de confiança por fator de qualidade | 2 | Alta | Quantificar incerteza nas classificações HQ/LQ |
| M-006 | Regra de decisão adaptativa por região | 2 | Alta | Ajustar sensibilidade conforme características regionais |
| M-007 | Detecção de viés sistemático por rede | 4 | Alta | Identificar vieses entre CEMADEN e Telemetria |
| M-008 | Métrica de estabilidade temporal | 4 | Média | Avaliar consistência das classificações ao longo do tempo |

### 3. Validação Estatística e Comparativa

| ID | Melhoria | Fase | Impacto | Justificativa |
|----|----------|------|---------|---------------|
| M-009 | Testes estatísticos (McNemar, Cochran's Q, permutação) | 3 | Alta | Validação rigorosa de diferenças entre modelos |
| M-010 | Curva ROC e AUC por fator | 3 | Alta | Métricas de desempenho por fator de qualidade |
| M-011 | Análise de erro condicional por tipo de evento | 4 | Alta | Diagnosticar erros em eventos de chuva vs seca |
| M-012 | Bootstrap para intervalos de confiança | 4 | Média | Quantificar incerteza nas métricas de avaliação |

### 4. Melhorias Técnicas e Reprodutibilidade

| ID | Melhoria | Fase | Impacto | Justificativa |
|----|----------|------|---------|---------------|
| M-013 | Testes unitários (cobertura ≥ 80%) | 1 | Alta | Garantir reprodutibilidade e evitar regressões |
| M-014 | Pipeline CI/CD com GitHub Actions | 4 | Alta | Automatizar testes e lint em cada push |
| M-015 | Documentação com equações matemáticas | 2 | Média | Facilitar revisão por pares e submissão a Q1 |
| M-016 | Testes de sensibilidade a parâmetros | 3 | Alta | Avaliar robustez dos parâmetros ótimos |
| M-017 | Relatório automatizado de métricas | 4 | Média | Consolidar resultados para publicação |
| M-018 | Cache de resultados intermediários | 1 | Média | Reduzir tempo de execução em iterações |
| M-019 | Configuração via YAML/TOML | 1 | Média | Flexibilidade para diferentes regiões e parâmetros |
| M-020 | Docker para reprodutibilidade | 4 | Baixa | Reprodução consistente across machines |

### 5. Análise de Erros e Diagnóstico

| ID | Melhoria | Fase | Impacto | Justificativa |
|----|----------|------|---------|---------------|
| M-021 | Sistema de diagnóstico de erros | 2 | Alta | Facilitar identificação de problemas no pipeline |
| M-022 | Relatório de erros por região | 4 | Média | Diagnosticar padrões regionais de erro |
| M-023 | Visualização de malhas com cores de qualidade | 4 | Média | Interpretação intuitiva dos resultados |

---

## 7. Priorização por Fase

| Fase | Melhorias Prioritárias |
|------|------------------------|
| **Fase 1** | M-001, M-002, M-013, M-019 |
| **Fase 2** | M-003, M-005, M-006, M-010, M-011, M-021 |
| **Fase 3** | M-004, M-009, M-012, M-016 |
| **Fase 4** | M-007, M-008, M-014, M-017, M-018, M-022, M-023 |

---

## 8. Métricas de Sucesso

- **Cobertura de testes:** ≥ 80% em `src/qc_voronoi/`
- **Acurácia na partição de teste (2024-2025):** ≥ 85% (HQ) / ≥ 90% (LQ)
- **Kappa de Cohen:** ≥ 0.70
- **Tempo de execução total:** ≤ 2 horas
- **Reprodutibilidade:** 0 diferenças em resultados

---

## 9. Arquivos a Modificar

1. `improvements.md` - Atualizar com o novo roadmap estruturado
2. `src/qc_voronoi/` - Adicionar testes unitários
3. `notebooks/` - Atualizar notebooks com novas métricas
4. `docs/` - Atualizar documentação metodológica
5. `.github/workflows/` - Criar pipeline CI/CD
6. `requirements.txt` - Adicionar dependências (pytest, mypy, ruff, bootstrap)

---

## 10. Conclusão

Este `improvements.md` deve ser revisado e atualizado a cada ciclo de desenvolvimento. As melhorias estruturadas por dimensão (Validação Espacial, Robustez de Classificação, Validação Estatística, Reprodutibilidade Técnica, e Análise de Erros) fornecem um framework abrangente para fortalecer a metodologia do QC-VORONOI.

---

*Última atualização: 2026-12-01*