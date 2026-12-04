# Prevalencia de Complicaciones Médicas Hospitalarias

**Proyecto final de Minería de Datos — Universidad Franz Tamayo, Ingeniería de Sistemas**
Grupo **KRISKAO** · Docente: Ing. Enrique Alejandro Laurel Cossio · La Paz, Bolivia

| Integrante | Rol | Aporte principal | Rama |
|---|---|---|---|
| Alejandro Cesar Acho Huallpa | Estratega | Modelo no supervisado (K-Means) y documento final | `feat/modelo-clustering` |
| Shaden Ahira Cruz Condori | StoryTeller | EDA, visualización (storytelling / Gestalt) y presentación | `feat/eda-visualizacion` |
| Jorge Armando Coquendo Amba | Estratega | Árbol de decisión | `feat/modelo-arbol` |
| Jose Angel Mamani Escarzo | Arquitecto de Software | Estructura del repositorio, preparación de datos y calculadora | `feat/preparacion-datos` |
| Jhonatan Oraqueni Condori | Analista | Regresión logística, evaluación grupal e integración a `main` | `feat/modelo-logistica` |

## Objetivo

Desarrollar un modelo predictivo, con la metodología **CRISP-DM**, que identifique a los pacientes con mayor riesgo de complicaciones médicas hospitalarias (reacción adversa, infección nosocomial, hemorragia, sepsis, embolia o fallo multiorgánico) en establecimientos de salud de Bolivia (2020–2024). Con él se podrá priorizar un programa de prevención que reduzca la prevalencia del **55.91 %** actual al **46 %** en 12 meses.

> Los datos son **simulados con fines académicos**: no corresponden a pacientes reales.

## Estructura del repositorio

```
complicaciones-hospitalarias/
├── data/
│   ├── base_de_datos_complicaciones_hospitalarias.xlsx   10,000 pacientes × 41 variables
│   ├── DICCIONARIO_DEL_DATASET.md                         variables, reglas y calidad
│   └── processed/datos_preparados.csv                     datos listos para modelar (lo genera el notebook 01)
├── notebooks/
│   ├── 01_entendimiento_negocio.ipynb        Fases 1-2: KPI, baseline, calidad y EDA
│   ├── h3_1_regresion_logistica.ipynb        Fase 4: regresión logística
│   ├── h3_2_arbol_de_decision.ipynb          Fase 4: árbol de decisión (GridSearchCV)
│   ├── h3_3_evaluacion_grupal_crisp.ipynb    Fase 5: evaluación de ambos modelos
│   └── h4_1_kmeans_complicaciones.ipynb      Fase 4: K-Means (no supervisado)
├── src/
│   ├── preparacion.py                        Fase 3: carga, limpieza, variables derivadas y guardado de resultados
│   └── calculadora_complicaciones.py         Fase 6: aplicación de escritorio (prevalencia, EDA y riesgo de un paciente)
├── results/
│   ├── figuras/                              todos los gráficos (prefijo = notebook que los genera)
│   └── tablas/                               métricas y tablas en CSV
├── docs/
│   ├── Documento_Final_KRISKAO.pdf / .docx   documento final (estructura oficial, CRISP-DM)
│   ├── Presentacion_Final_KRISKAO.pdf / .pptx
│   ├── avances/                              entregas anteriores (e1, e2, e3)
│   ├── bibliografia/BIBLIOGRAFIA.md          fuentes clínicas y de ciencia de datos
│   └── capturas_prototipo/                   capturas de la calculadora
├── requirements.txt
└── README.md
```

## Cómo ejecutar (reproducibilidad)

Requisitos: Python 3.10 o superior.

```bash
git clone https://github.com/joraqueni5-ui/complicaciones-hospitalarias.git
cd complicaciones-hospitalarias
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

**1. Ejecutar los notebooks en orden** (desde la carpeta `notebooks/`):

```bash
cd notebooks
jupyter notebook
```

| Orden | Notebook | Genera en `results/` |
|---|---|---|
| 1 | `01_entendimiento_negocio.ipynb` | `figuras/01_*.png`, `tablas/01_*.csv`, `data/processed/datos_preparados.csv` |
| 2 | `h3_1_regresion_logistica.ipynb` | `figuras/h3_1_*.png`, `tablas/h3_1_*.csv` |
| 3 | `h3_2_arbol_de_decision.ipynb` | `figuras/h3_2_*.png`, `tablas/h3_2_*.csv` |
| 4 | `h3_3_evaluacion_grupal_crisp.ipynb` | `figuras/h3_3_*.png`, `tablas/h3_3_*.csv` |
| 5 | `h4_1_kmeans_complicaciones.ipynb` | `figuras/h4_1_*.png`, `tablas/h4_1_*.csv` |

O todo de una vez, sin abrir Jupyter:

```bash
cd notebooks
jupyter nbconvert --to notebook --execute --inplace 01_entendimiento_negocio.ipynb h3_1_regresion_logistica.ipynb h3_2_arbol_de_decision.ipynb h3_3_evaluacion_grupal_crisp.ipynb h4_1_kmeans_complicaciones.ipynb
```

Las semillas son fijas (partición 777, K-Means 42), así que los resultados son siempre los mismos.

**2. Abrir la calculadora** (necesita Tkinter, que viene con Python en Windows):

```bash
python src/calculadora_complicaciones.py
```

## Trazabilidad: de dónde sale cada resultado del documento y la presentación

| Resultado | Valor | Archivo que lo genera |
|---|---|---|
| Prevalencia de complicaciones (baseline) | 55.91 % (5,591 / 10,000) | `01_entendimiento_negocio.ipynb` → `results/figuras/01_01_*.png` |
| Prevalencia internados / ambulatorios | 90.18 % / 48.11 % | `01_…` → `results/figuras/01_04_*.png` |
| Fallecidos con complicación | 98.5 % (590 de 599) | `01_…` → `results/figuras/01_05_*.png` |
| Meta | 46 % (≈ 991 casos evitados) | `01_…` → `results/figuras/01_06_*.png` |
| Regresión logística (TEST) | AUC 0.781 · recall 0.655 · especificidad 0.756 | `h3_1_…`, `h3_3_…` → `results/tablas/h3_3_resultados.csv` |
| Odds ratios | internado 6.84 · renal 5.54 · invasivo 3.65 | `h3_1_…` → `results/tablas/h3_1_tabla_logit.csv` |
| Árbol de decisión (TEST) | AUC 0.742 · recall 0.591 · especificidad 0.790 | `h3_2_…` → `results/tablas/h3_2_resultados.csv` |
| 20 % de mayor riesgo | 92.2 % con complicación | `h3_1_…` (sección "Utilidad práctica") |
| K-Means | K = 4 · silueta 0.272 · hiperglucemia 78.40 % | `h4_1_…` → `results/tablas/h4_1_perfil.csv` |

**Criterios de éxito técnico:** ROC-AUC ≥ 0.70, recall ≥ 0.65 y especificidad ≥ 0.65 en el conjunto de prueba, siempre comparados con el modelo tonto. La regresión logística cumple los tres.

## Flujo de trabajo Git (Git Flow)

- `main`: versión final y estable (solo recibe merges desde `develop`).
- `develop`: rama de integración del equipo.
- `feat/<funcionalidad>`: una rama por integrante y tarea, integrada a `develop` mediante **Pull Request**.

```
main ───────────────────────────────────────●  v1.0-entrega-final
  └─ develop ──●────●────●────●────●─────────┘
               │    │    │    │    └─ feat/modelo-clustering (Alejandro)
               │    │    │    └─ feat/modelo-arbol (Jorge)
               │    │    └─ feat/modelo-logistica (Jhonatan)
               │    └─ feat/eda-visualizacion (Shaden)
               └─ feat/preparacion-datos (Jose Angel)  ← va primero: crea la estructura
```

### Paso 0 — Ramas (ya creadas)

En el repositorio ya existen `main`, `develop` y una rama por integrante: `feat/preparacion-datos`, `feat/eda-visualizacion`, `feat/modelo-logistica`, `feat/modelo-arbol` y `feat/modelo-clustering`. Los 4 compañeros ya son colaboradores.

### Paso 1 — Cada integrante, en su propia computadora y con su propia cuenta

Cada persona configura su identidad **una sola vez**, para que sus commits queden a su nombre:

```bash
git config --global user.name  "Nombre Apellido"
git config --global user.email "correo-de-su-cuenta@github"
```

Luego trabaja siempre así (ejemplo con la rama de Shaden):

```bash
git fetch origin
git checkout feat/eda-visualizacion
git pull origin develop
# ... copiar/editar sus archivos ...
git add notebooks/01_entendimiento_negocio.ipynb results/figuras/01_* results/tablas/01_*
git commit -m "feat(eda): KPI de prevalencia, calidad de datos y gráficos con storytelling"
git push -u origin feat/eda-visualizacion
```

Después, en GitHub: **Compare & pull request → base: `develop` ← compare: `feat/eda-visualizacion`**, escribir qué se hizo y pedir la revisión de un compañero. El compañero revisa y hace **Merge**.

### Qué sube cada integrante (en este orden)

| Orden | Integrante | Rama | Archivos | Mensaje de commit sugerido |
|---|---|---|---|---|
| 1 | Jose Angel Mamani Escarzo | `feat/preparacion-datos` | Retira las carpetas de los avances anteriores (`Codigo/`, `Data/`, `Documentacion/`, `Downloads/`, `H4 HOSPITALES/`, `Presentaciones/`, `h3_3_Evalucacion1_grupal_proyecto_crisp/`, `proyectoKRISKAO/`, `proyectoMedi/`) y sube `README.md`, `.gitignore`, `requirements.txt`, `data/` (Excel y diccionario), `src/`, `docs/capturas_prototipo/` | `feat(datos): estructura del repositorio, módulo de preparación y calculadora` |
| 2 | Shaden Ahira Cruz Condori | `feat/eda-visualizacion` | `notebooks/01_entendimiento_negocio.ipynb`, `results/figuras/01_*`, `results/tablas/01_*`, `data/processed/`, `docs/Presentacion_Final_KRISKAO.pptx` y `.pdf` | `feat(eda): KPI de prevalencia, calidad, gráficos y presentación` |
| 3 | Jhonatan Oraqueni Condori | `feat/modelo-logistica` | `notebooks/h3_1_regresion_logistica.ipynb`, `notebooks/h3_3_evaluacion_grupal_crisp.ipynb`, `results/figuras/h3_1_*` y `h3_3_*`, `results/tablas/h3_1_*` y `h3_3_*` | `feat(modelo): regresión logística y evaluación grupal` |
| 4 | Jorge Armando Coquendo Amba | `feat/modelo-arbol` | `notebooks/h3_2_arbol_de_decision.ipynb`, `results/figuras/h3_2_*`, `results/tablas/h3_2_*` | `feat(modelo): árbol de decisión con GridSearchCV y regla de parsimonia` |
| 5 | Alejandro Cesar Acho Huallpa | `feat/modelo-clustering` | `notebooks/h4_1_kmeans_complicaciones.ipynb`, `results/figuras/h4_1_*`, `results/tablas/h4_1_*`, `docs/Documento_Final_KRISKAO.docx` y `.pdf`, `docs/avances/`, `docs/bibliografia/` | `feat(clustering): K-Means con 4 perfiles y documento final` |

> Es mejor que cada integrante haga **varios commits pequeños** (por ejemplo, uno por sección del notebook) en lugar de uno solo: así el historial muestra el trabajo real de cada uno. Si alguien corrige un error después, lo hace en su misma rama y abre otro Pull Request hacia `develop`.

### Paso 2 — Publicar la versión final (Jhonatan)

1. Verificar en `develop` que los notebooks se ejecutan sin errores (comando de "todo de una vez" de arriba).
2. En GitHub: **Pull request → base: `main` ← compare: `develop`** → título "Entrega final" → **Merge**.
3. Etiquetar la versión:

```bash
git checkout main
git pull origin main
git tag -a v1.0-entrega-final -m "Entrega final del proyecto de Minería de Datos"
git push origin v1.0-entrega-final
```

Para comprobar que las ramas y los aportes quedaron registrados:

```bash
git log --all --graph --oneline --decorate
git shortlog -sn --all
```

## Licencia y uso

Proyecto académico. El modelo muestra **asociaciones, no causas**, y no reemplaza el criterio clínico.
