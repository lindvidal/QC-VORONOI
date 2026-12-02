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
- **Zero vazamento de rede igual** (same-network leakage).

### Estágio 2 — Teste Multi-Rede (`2024–2025`)
- Avaliação única dos modelos Global e Regional congelados (e linha de base espacial `3-NN`) sobre `2024–2025` nas **duas redes** (`CEMADEN` e `Telemetria`) e nas 7 regiões.
- Comparação via teste de McNemar pareado.
- **Nunca** vazar anos de teste na calibração.

### Isolamento Point-Out
- Sempre excluir `target_code` dos vértices de `UNIPLU-HQ` antes de calcular estatísticas de vizinhos.

---

## 4. Limites Físicos e Padrões de Armazenamento

Nunca hardcodear limites físicos; carregar via `qc_voronoi.utils.env.get_settings()`:

| Parâmetro | Valor | Descrição |
|-----------|-------|-----------|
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
Manter sincronizados com mudanças de código:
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

## 6. Melhorias Propostas (Roadmap)

Abaixo, as melhorias listadas por prioridade, impacto estimado e fase relacionada.

### Alta Prioridade

| ID | Melhoria | Fase | Impacto | Justificativa |
|----|----------|------|---------|---------------|
| IMP-001 | Testes unitários para `src/qc_voronoi/` (malha Delaunay, classificação de fatores, regra de maioria) | Todas | Alta | Garantir reprodutibilidade científica e evitar regressões. |
| IMP-002 | Pipeline CI/CD (GitHub Actions) executando testes e lint a cada push | Todas | Alta | Detecção precoce de quebras e padronização de qualidade. |
| IMP-003 | Documentar o algoritmo Delaunay Point-Out com equações e pseudocódigo | 2 | Média | Facilitar revisão por pares e submissão a periódicos Q1. |
| IMP-004 | Adicionar testes de sensibilidade a `(P1, P2, MIT)` | 3 | Alta | Avaliar robustez dos parâmetros ótimos. |
| IMP-005 | Relatório automatizado de métricas de classificação (acurácia, precisão, recall, F1, Kappa) | 2 | Alta | Quantificar performance além da regra de maioria. |

### Média Prioridade

| ID | Melhoria | Fase | Impacto | Justificativa |
|----|----------|------|---------|---------------|
| IMP-006 | Suporte a mais redes além de CEMADEN e Telemetria | 1 | Média | Generalização do algoritmo. |
| IMP-007 | Visualizações interativas de malhas Delaunay (Plotly/Bokeh) | 4 | Média | Exploração espacial dos resultados. |
| IMP-008 | Cache de resultados intermediários para evitar reprocessamento | 1 | Média | Reduzir tempo de execução em iterações. |
| IMP-009 | Logs estruturados com níveis (INFO, DEBUG, WARNING, ERROR) | Todas | Média | Facilitar depuração e auditoria. |
| IMP-010 | Configuração via arquivo YAML/TOML (substituir hardcodes) | Todas | Média | Flexibilidade para diferentes regiões e parâmetros. |

### Baixa Prioridade

| ID | Melhoria | Fase | Impacto | Justificativa |
|----|----------|------|---------|---------------|
| IMP-011 | Dockerfile para reprodução do ambiente | Todas | Baixa | Reprodutibilidade across machines. |
| IMP-012 | Notebooks de exemplo para novos usuários | Todas | Baixa | Onboarding e divulgação. |
| IMP-013 | Suporte a exportação de shapefiles dos resultados espaciais | 2 | Baixa | Integração com GIS. |

---

## 7. Rastreamento de Tarefas (Todo/Dependency Tracking)

Utilizar esquema de dependências para organizar o trabalho:

```sql
-- Exemplo: criar tarefas com dependências
INSERT INTO todos (id, title, description, status) VALUES
  ('testes-unidade', 'Criar testes unitários', 'Testar malha Delaunay e classificação', 'pending'),
  ('ci-cd', 'Configurar CI/CD', 'GitHub Actions com testes e lint', 'pending'),
  ('doc-delaunay', 'Documentar algoritmo Delaunay Point-Out', 'Equações e pseudocódigo', 'pending');

INSERT INTO todo_deps (todo_id, depends_on) VALUES ('ci-cd', 'testes-unidade');

-- Tarefas prontas para iniciar (sem dependências pendentes)
SELECT t.* FROM todos t
WHERE t.status = 'pending'
AND NOT EXISTS (
    SELECT 1 FROM todo_deps td
    JOIN todos dep ON td.depends_on = dep.id
    WHERE td.todo_id = t.id AND dep.status != 'done'
);
```

---

## 8. Monitoramento e Métricas

Acompanhar as seguintes métricas ao longo do projeto:

- **Cobertura de testes** (% do código de `src/qc_voronoi/` coberto).
- **Tempo de execução** por fase (Fase 1–4).
- **Número de regressões** detectadas por CI.
- **Métricas de classificação** (acurácia, precisão, recall, F1, Kappa) na partição de teste `2024–2025`.
- **Tamanho dos artefatos Parquet** sob `data/processed/`.

---

## 9. Conclusão

Este `improvements.md` deve ser revisado e atualizado a cada ciclo de desenvolvimento. As melhorias de alta prioridade (IMP-001 a IMP-005) devem ser implementadas primeiro para garantir qualidade científica, reprodutibilidade e rastreabilidade do projeto QC-VORONOI.

---

*Última atualização: 2026-12-01*

