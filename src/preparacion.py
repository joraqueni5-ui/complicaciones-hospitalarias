"""
Preparación de datos — Proyecto de Minería de Datos (Grupo KRISKAO)
Prevalencia de Complicaciones Médicas Hospitalarias.

Todas las notebooks del proyecto llaman a estas funciones para que la carga,
la limpieza y las variables derivadas sean idénticas en cada análisis.

Ninguna función de este módulo calcula estadísticas sobre el conjunto completo
(medias, medianas…): las correcciones son reglas fijas. Los valores que aún
falten se imputan DESPUÉS de separar entrenamiento y prueba, con la mediana
del entrenamiento (ver `imputar_con_train`).
"""
from pathlib import Path  # Path arma rutas de archivos sin depender del sistema operativo

import numpy as np  # NumPy: cálculo numérico (se usa para los vacíos np.nan)
import pandas as pd  # pandas: lectura del Excel y manejo de tablas

ARCHIVO = "base_de_datos_complicaciones_hospitalarias.xlsx"  # nombre del Excel con los pacientes
RAIZ = Path(__file__).resolve().parent.parent  # carpeta raíz del repositorio (este archivo está en src/)
RUTA_DATOS = RAIZ / "data"  # carpeta de datos
RUTA_FIGURAS = RAIZ / "results" / "figuras"  # carpeta donde se guardan los gráficos
RUTA_TABLAS = RAIZ / "results" / "tablas"  # carpeta donde se guardan las tablas de resultados

# Tratamientos que implican un procedimiento invasivo o de alta complejidad
PROCEDIMIENTOS_INVASIVOS = [  # lista de tratamientos invasivos
    "Cirugia Mayor", "Cirugia", "Transplante", "Cateterismo", "Terapia Intensiva",  # cirugías y procedimientos mayores
    "Dialisis", "Quimioterapia", "Angiografia", "Endoscopia",  # procedimientos que invaden el cuerpo o lo exponen
]  # cierra la lista

# Diagnósticos de base que se convierten en variables 0/1
DIAGNOSTICOS = {  # nombre de la nueva columna -> enfermedades que la activan
    "DX_DIABETES": ["Diabetes Mellitus"],  # diabetes
    "DX_HIPERTENSION": ["Hipertension Arterial"],  # hipertensión
    "DX_RENAL_CRONICA": ["Enfermedad Renal Cronica"],  # enfermedad renal crónica
    "DX_CARDIOVASCULAR": ["Enfermedades Cardiovasculares", "Accidentes Cerebrovasculares"],  # corazón o ACV
    "DX_CANCER": ["Cancer de Mama", "Cancer de Cervix", "Cancer de Prostata"],  # cualquier cáncer
    "DX_VIH": ["VIH/SIDA"],  # VIH
    "DX_CIRROSIS": ["Cirrosis Hepatica"],  # cirrosis
    "DX_ANEMIA": ["Anemia"],  # anemia
}  # cierra el diccionario

# Variables predictoras: datos disponibles al ingreso del paciente
VARIABLES_NUMERICAS = [  # variables numéricas del modelo
    "EDAD", "IMC", "PRESION_SISTOLICA", "FRECUENCIA_CARDIACA", "TEMPERATURA_C",  # datos personales y signos vitales
    "GLUCEMIA", "COLESTEROL_TOTAL", "TRIGLICERIDOS", "HEMOGLOBINA", "CREATININA",  # laboratorio
    "NUMERO_CONTROLES", "N_ENFERMEDADES", "NIVEL_SOCIOECONOMICO_NUM",  # seguimiento, comorbilidad y nivel socioeconómico
]  # cierra la lista
VARIABLES_BINARIAS = [  # variables 0/1 del modelo
    "SEXO_M", "INTERNADO", "PROCEDIMIENTO_INVASIVO", "SIN_SEGURO",  # sexo, internación, procedimiento y seguro
] + list(DIAGNOSTICOS)  # más los 8 diagnósticos de base
VARIABLES_MODELO = VARIABLES_NUMERICAS + VARIABLES_BINARIAS  # las 25 variables predictoras

# Variables que NO se usan como predictoras y por qué
VARIABLES_EXCLUIDAS = {  # variable -> motivo de la exclusión
    "DIAS_HOSPITALIZACION (en días)": "Las complicaciones alargan la estancia: el valor se conoce después (fuga de información). Se usa solo INTERNADO (sí/no).",  # fuga de información
    "ESTADO_PACIENTE": "Es consecuencia de la complicación (por ejemplo, Fallecido).",  # ocurre después
    "RESULTADO_LABORATORIO": "Resume los valores de laboratorio que ya están en el modelo.",  # información repetida
    "ESTABLECIMIENTO_SALUD": "Depende de si el paciente fue internado (información repetida).",  # información repetida
    "NRO_REGISTRO, CI_PACIENTE, nombres, DIRECCION, TELEFONO, OBSERVACIONES": "Identificadores y datos personales, sin valor predictivo.",  # identificadores
    "SINTOMAS, MEDIDA_PREVENCION, OCUPACION, ESTADO_CIVIL, GRUPO_SANGUINEO": "Texto libre o variables sin relación clínica directa con la complicación.",  # sin relación directa
}  # cierra el diccionario


def buscar_archivo(nombre=ARCHIVO):  # función: encuentra el Excel en las carpetas del repositorio
    """Busca el Excel en las carpetas habituales del repositorio."""  # descripción de la función
    for ruta in [RUTA_DATOS / nombre, Path(nombre), Path("data") / nombre, Path("..") / "data" / nombre]:  # data/ del repositorio u otras ubicaciones
        if ruta.exists():  # si el archivo está en esa ruta
            return ruta  # devuelve la ruta encontrada
    raise FileNotFoundError(f"No se encontró {nombre}. Colóquelo en la carpeta data/ del repositorio.")  # mensaje claro si no está


def cargar_datos():  # función: lee el Excel tal como está
    """Lee el Excel original, sin modificarlo."""  # descripción de la función
    return pd.read_excel(buscar_archivo())  # devuelve la tabla con los 10,000 pacientes


def detectar_problemas(df):  # función: cuenta los problemas de calidad conocidos
    """Cuenta los problemas de calidad conocidos en los datos originales."""  # descripción de la función
    imc_calculado = df["PESO_KG"] / (df["ESTATURA_CM"] / 100) ** 2  # IMC = peso / estatura² (en metros)
    return pd.DataFrame([  # tabla: problema, cantidad de registros y tratamiento
        ("IMC vacío", int(df["IMC"].isna().sum()), "Recalcular con PESO_KG / ESTATURA²"),  # IMC no registrado
        ("COLESTEROL_TOTAL vacío", int(df["COLESTEROL_TOTAL"].isna().sum()), "Imputar con la mediana del entrenamiento"),  # colesterol no registrado
        ("GLUCEMIA = 0 (imposible)", int((df["GLUCEMIA"] == 0).sum()), "Tratar como vacío e imputar con la mediana del entrenamiento"),  # cero cargado en lugar de vacío
        ("PESO_KG multiplicado por 10 (IMC calculado > 60)", int((imc_calculado > 60).sum()), "Dividir el peso entre 10"),  # coma decimal perdida
        ("TEMPERATURA_C multiplicada por 10 (> 45 °C)", int((df["TEMPERATURA_C"] > 45).sum()), "Dividir la temperatura entre 10"),  # 366 en vez de 36.6
        ("Filas duplicadas", int(df.duplicated().sum()), "—"),  # filas repetidas
        ("CI_PACIENTE repetidos", int(df["CI_PACIENTE"].duplicated().sum()), "—"),  # pacientes repetidos
    ], columns=["Problema", "Registros", "Tratamiento"])  # nombres de las columnas


def limpiar_datos(df_original):  # función: corrige errores y crea variables derivadas
    """Corrige los errores de digitación y crea las variables derivadas.

    No elimina filas: los 10,000 pacientes se conservan.
    """
    df = df_original.copy()  # copia para no modificar los datos originales

    # 1. Errores de digitación (reglas fijas, no usan estadísticas del conjunto)
    imc_calculado = df["PESO_KG"] / (df["ESTATURA_CM"] / 100) ** 2  # IMC calculado con el peso registrado
    peso_x10 = imc_calculado > 60  # un IMC > 60 no es posible con estos pesos: el peso está multiplicado por 10
    df.loc[peso_x10, "PESO_KG"] = (df.loc[peso_x10, "PESO_KG"] / 10).round(1)  # corrige el peso dividiendo entre 10
    temp_x10 = df["TEMPERATURA_C"] > 45  # 366 en vez de 36.6 (ninguna persona viva supera los 45 °C)
    df.loc[temp_x10, "TEMPERATURA_C"] = (df.loc[temp_x10, "TEMPERATURA_C"] / 10).round(1)  # corrige la temperatura
    df["GLUCEMIA"] = df["GLUCEMIA"].replace(0, np.nan).astype(float)  # glucemia 0 = dato no registrado -> vacío

    # 2. IMC vacío: se recalcula con peso y estatura (no es imputación: es su fórmula)
    imc_faltante = df["IMC"].isna()  # pacientes sin IMC registrado
    df.loc[imc_faltante, "IMC"] = (df.loc[imc_faltante, "PESO_KG"]  # peso
                                    / (df.loc[imc_faltante, "ESTATURA_CM"] / 100) ** 2).round(1)  # dividido por estatura²
    df.loc[peso_x10, "IMC"] = (df.loc[peso_x10, "PESO_KG"] / (df.loc[peso_x10, "ESTATURA_CM"] / 100) ** 2).round(1)  # IMC con el peso ya corregido

    # 3. Presión arterial "120/80" -> dos columnas numéricas
    presion = df["PRESION_ARTERIAL"].str.split("/", expand=True).astype(float)  # separa "120/80" en 120 y 80
    df["PRESION_SISTOLICA"], df["PRESION_DIASTOLICA"] = presion[0], presion[1]  # guarda sistólica y diastólica

    # 4. Variable objetivo y variables derivadas
    df["TARGET_COMPLICACION"] = (df["COMPLICACIONES"] != "Ninguna").astype(int)  # 1 = con complicación, 0 = sin complicación
    df["INTERNADO"] = (df["DIAS_HOSPITALIZACION"] > 0).astype(int)  # 1 = fue internado (se decide al ingreso)
    df["PROCEDIMIENTO_INVASIVO"] = df["TRATAMIENTO"].isin(PROCEDIMIENTOS_INVASIVOS).astype(int)  # 1 = tratamiento invasivo
    df["SIN_SEGURO"] = (df["ASEGURAMIENTO"] == "Sin Seguro").astype(int)  # 1 = no tiene seguro de salud
    df["SEXO_M"] = (df["SEXO"] == "M").astype(int)  # 1 = hombre, 0 = mujer
    df["NIVEL_SOCIOECONOMICO_NUM"] = df["NIVEL_SOCIOECONOMICO"].str.extract(r"(\d)")[0].astype(int)  # "Nivel 3 - Vulnerable" -> 3
    lista_enf = df["ENFERMEDADES"].str.split("; ")  # "Asma; Diabetes" -> ["Asma", "Diabetes"]
    df["N_ENFERMEDADES"] = lista_enf.str.len()  # número de enfermedades del paciente
    for columna, nombres in DIAGNOSTICOS.items():  # recorre cada diagnóstico de base
        df[columna] = lista_enf.apply(lambda x: int(any(n in x for n in nombres)))  # 1 si el paciente lo tiene
    return df  # devuelve la tabla limpia


def imputar_con_train(X_train, X_test):  # función: imputa vacíos sin usar información de prueba
    """Imputa los vacíos con la mediana calculada SOLO en entrenamiento."""  # descripción de la función
    medianas = X_train.median(numeric_only=True)  # medianas calculadas solo con TRAIN
    return X_train.fillna(medianas), X_test.fillna(medianas), medianas  # aplica las mismas medianas a TRAIN y TEST


# ----------------------------------------------------------------------
# Estilo común de gráficos (paleta validada para daltonismo)
# ----------------------------------------------------------------------
AZUL = "#257de0"  # serie principal / sin complicación
NARANJA = "#f47230"  # resalte / con complicación
GRIS = "#666666"  # líneas de referencia y textos secundarios
PALETA = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]  # colores para categorías


def estilo_graficos():  # función: configura el estilo de todos los gráficos
    import matplotlib.pyplot as plt  # importa matplotlib solo cuando se necesita
    plt.rcParams.update({  # opciones de estilo:
        "figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,  # resolución y sin bordes superior/derecho
        "axes.edgecolor": "#bbbbbb", "axes.titleweight": "bold", "axes.titlesize": 12,  # bordes grises y títulos en negrita
        "axes.labelcolor": "#191919", "xtick.color": GRIS, "ytick.color": GRIS,  # colores de textos y marcas
        "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8, "axes.axisbelow": True,  # cuadrícula suave detrás de los datos
    })  # cierra las opciones


# ----------------------------------------------------------------------
# Guardado de resultados (trazabilidad: todo gráfico y tabla queda en results/)
# ----------------------------------------------------------------------
_CONTADOR_FIGURAS = {}  # número de figuras guardadas por cada notebook


def _a_nombre_archivo(texto):  # función: convierte un título en un nombre de archivo
    import re  # expresiones regulares
    import unicodedata  # para quitar tildes
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()  # quita tildes y ñ
    return re.sub(r"[^a-zA-Z0-9]+", "_", texto).strip("_").lower()[:60]  # solo letras, números y guiones bajos


def guardar_figura(prefijo):  # función: guarda la figura actual en results/figuras
    import matplotlib.pyplot as plt  # matplotlib
    fig = plt.gcf()  # figura que se está dibujando
    titulos = [ax.get_title() for ax in fig.axes if ax.get_title()]  # títulos de sus gráficos
    titulo = fig._suptitle.get_text() if fig._suptitle else (titulos[0] if titulos else "figura")  # título principal
    _CONTADOR_FIGURAS[prefijo] = _CONTADOR_FIGURAS.get(prefijo, 0) + 1  # cuenta las figuras del notebook
    RUTA_FIGURAS.mkdir(parents=True, exist_ok=True)  # crea la carpeta si no existe
    nombre = f"{prefijo}_{_CONTADOR_FIGURAS[prefijo]:02d}_{_a_nombre_archivo(titulo)}.png"  # ej.: 01_02_prevalencia.png
    fig.savefig(RUTA_FIGURAS / nombre, dpi=150, bbox_inches="tight")  # guarda la imagen en alta resolución
    return nombre  # devuelve el nombre del archivo


def guardar_tabla(tabla, nombre):  # función: guarda una tabla en results/tablas
    RUTA_TABLAS.mkdir(parents=True, exist_ok=True)  # crea la carpeta si no existe
    tabla.to_csv(RUTA_TABLAS / f"{nombre}.csv", encoding="utf-8-sig")  # CSV que se abre bien en Excel
    return tabla  # devuelve la tabla para mostrarla en el notebook
