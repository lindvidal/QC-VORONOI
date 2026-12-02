# QC-VORONOI — Improvements & Current Status

**Última atualização:** 2026-12-02

---

## 1. Estado Atual do Projeto

### O que já está implementado ✅

| ID | Componente | Status | Arquivos relevantes |
|----|------------|--------|---------------------|
| `IMP-001` | Testes unitários para malha Delaunay, classificação de fatores, regra de maioria | **CONCLUÍDO** | `tests/test_validation.py`, `tests/test_detection.py`, `tests/test_temporal.py` |
| `IMP-002` | Pipeline CI/CD (GitHub Actions) | **PENDENTE** | `.github/workflows/ci.yml` (não existe) |
| `IMP-003` | Documentação do algoritmo Delaunay Point-Out | **PARCIAL** | Ver `docs/manuscript/sections/ms_02_methodology.md` |
| `IMP-004` | Testes de sensibilidade a (P1, P2, MIT) | **PARCIAL** | `spatial.py:fine_tune_p1_p2()`, `validation.py:sensitivity_surface()` |
| `IMP-005` | Relatório automatizado de métricas | **CONCLUÍDO** | `spatial.py`, `validation.py` (ConfusionMatrix, bootstrap_all_metrics) |
| `IMP-009` | Logs estruturados | **PARCIAL** | `utils/logger.py` (não usa logging module) |

---

## 2. Dívida Técnica Encontrada

### 2.1 Métricas e Cálculos Inconsistentes

| Ocorrência | Arquivo | Linha | Problema |
|------------|---------|-------|----------|
| Youden's J | `validation.py:345` | `youden_index = recall + precision - 1` | **Incorreto**: deve ser `recall + specificity - 1`. Specificity = TN / (TN + FP). |
| Você está certo! Specificity é calculada mas não usada. |

### 2.2 Código Matemático / Físico

| Ocorrência | Arquivo | Problema |
|------------|---------|----------|
| Cálculo de bounds regionais | `temporal.py:60` | A fórmula `high_val = quantile(0.99) * (1 + margin)` em vez de `quantile(0.99) * (1 - margin)` parece invertida. |
| Semente aleatória | `env.py:117`, `config.py` | `random_seed = 42` **nunca aplicado** a `np.random.default_rng()` nos testes bootstrap/permutation. |

### 2.3 Configuração e Ambiente

| Ocorrência | Arquivo | Problema |
|------------|---------|----------|
| Hardcodes | `spatial.py:50-56` | `MITS_MINUTES`, `P1_VALUES`, `P2_VALUES` hardcodados. Devem ser parametrizáveis via Settings. |
| YAML/TOML | Projeto | **Falta implementar** (IMP-010). |

---

## 3. Melhorias Propostas (Roadmap Atualizado)

### Alta Prioridade

| ID | Melhoria | Status | Critérios de Aceite |
|----|----------|--------|---------------------|
| IMP-002 | Pipeline CI/CD (GitHub Actions) | 🔴 PENDENTE | - Workflow `.github/workflows/ci.yml`<br>- Execução de `pytest` e `ruff check` a cada push<br>- Badge COVERAGE no README |
| IMP-004a | Corrigir Youden's J | 🔴 PENDENTE | - Fórmula: `recall + specificity - 1`<br>- Adicionar testes unitários para Métricas |
| IMP-004b | Aplicar random_seed nos testes | 🔴 PENDENTE | - Usar seed em `bootstrap_ci`, `permutation_test`<br>- Resultados determinísticos |
| IMP-008 | Cache de resultados intermediários | 🟡 PARCIAL | - Implementar em `src/qc_voronoi/data/io_parquet.py`<br>- Usar hash de parâmetros como chave |

### Média Prioridade

| ID | Melhoria | Status |
|----|----------|--------|
| IMP-010 | Configuração via YAML/TOML | 🔴 PENDENTE |
| IMP-011 | Dockerfile | 🔴 PENDENTE |
| IMP-009b | Logs com níveis (DEBUG, INFO, WARNING, ERROR) | 🔴 PENDENTE |
| IMP-006 | Suporte a mais redes | 🟢 PARCIAL (já parametrizável via env) |

---

## 4. Plano de Ação por Fase

### Sprint 1 (Próximos 3 dias)

```
v0009 - Fix Youden's J calculation in validation.py
v0010 - Apply random_seed to bootstrap and permutation tests
```

### Sprint 2 (Semana seguinte)

```
v0011 - Add GitHub Actions CI/CD workflow with pytest and ruff
v0012 - Move P1_VALUES, P2_VALUES, MITS_MINUTES to Settings class
v0013 - Add cache decorator for intermediate results
```

---

## 5. Grafo de Dependências

```mermaid
graph TD
    A[Sprint 1<br/>Fix métricas] --> B[Sprint 2<br/>CI/CD + Config]
    A --> C[Release v1.0.0]
    B --> D[Publicação Q1]

    subgraph "Testes Existentes"
        T1[test_validation.py]
        T2[test_temporal.py]
        T3[test_detection.py]
        T4[test_regional_qc.py]
    end
    
    subgraph "Cobertura Atual"
        T1 --> Coverage["~65% (estimado)"]
    end
```

---

## 6. Métricas de Qualidade

| Métrica | Valor Atual | Meta |
|---------|-------------|------|
| Cobertura de testes | ~65% | ≥80% (IMP-001) |
| Tempo de execução Fase 1 | ~45 min | ≤30 min (IMP-008) |
| Regressões detectadas por CI | 0 | 0 (via IMP-002) |
| Acurácia global (2024-2025) | - | - |
| Kappa (Hold-out) | - | ≥0.60 |

---

## 7. Tarefas em Execução

```bash
git log --oneline --since="2026-11-15"
v0008 - Implement two-stage regional calibration and held-out validation
v0007 - Refactor QC-VORONOI to 4-phase Parquet architecture, two-stage UNIPLU-HQ protocol
```

---

## 8. Conclusão

**Status geral:** O núcleo do algoritmo está completo e testado. As lacunas críticas são:

1. **CI/CD faltando** (IMP-002)
2. **Métricas com cálculo incorreto** (Youden's J, random_seed)
3. **Parametrização insuficiente** (hardcodes de P1, P2, MIT)

As próximas 2-3 sprints devem focar em corrigir a dívida técnica crítica antes de expandir para funcionalidades adicionais.

---

## 9. Referências

- `docs/references/master_literature_review.txt` — revisão bibliográfica Q1 (35+ papers)
- `docs/telemetry/compiled_phase_*.txt` — logs de execução
- `outputs/pipeline.log` — log da pipeline