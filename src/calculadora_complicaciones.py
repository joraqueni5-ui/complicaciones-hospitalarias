import tkinter as tk  # tkinter: ventanas, botones y campos de texto
from tkinter import ttk, filedialog, messagebox  # pestañas, ventana para elegir archivos y mensajes emergentes

import matplotlib  # matplotlib: gráficos
matplotlib.use("TkAgg")  # usa el motor de gráficos compatible con tkinter
import matplotlib.pyplot as plt  # funciones para crear gráficos
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # permite dibujar un gráfico dentro de la ventana

import pandas as pd  # pandas: lectura del Excel y tablas
import numpy as np  # NumPy: cálculo numérico

import preparacion as prep   # modulo del proyecto: carga y limpieza de datos (misma carpeta)

# ------------------------------------------------------------------
# Metas del proyecto (Informe Fase 1)
# ------------------------------------------------------------------
BASELINE_PREVALENCIA = 55.91   # % historico (5,591 de 10,000 pacientes)
META_PREVALENCIA = 46.0        # % meta propuesta a 12 meses

# Valores que se interpretan como "sin complicacion" dentro de la columna
# de complicaciones a nivel paciente (columna tipo COMPLICACIONES).
VALORES_SIN_COMPLICACION = {  # textos que significan 'sin complicación':
    "ninguna", "ninguno", "no", "sin complicacion", "sin complicaciones",  # variantes en español
    "nan", "none", "n/a", ""  # valores vacíos o nulos
}  # cierra el conjunto

# Palabras que, dentro de una columna tipo "flag" (formato ya resumido),
# se interpretan como "SI tuvo complicacion".
VALORES_CON_FLAG = {"si", "sí", "1", "true", "con complicacion", "yes", "y"}  # textos que significan 'sí tuvo complicación'

dataframe_actual = None  # guarda el ultimo dataframe cargado, para el EDA


# ====================================================================
# Utilidades para detectar columnas automaticamente
# ====================================================================
def encontrar_columna(df, candidatos):  # función: busca una columna por su nombre
    """Busca una columna cuyo nombre (en minusculas) coincida exactamente
    o contenga alguno de los textos candidatos."""
    cols_lower = {c.lower().strip(): c for c in df.columns}  # nombres en minúsculas -> nombre original

    # 1) coincidencia exacta
    for cand in candidatos:  # recorre los nombres candidatos
        if cand in cols_lower:  # si hay coincidencia exacta
            return cols_lower[cand]  # devuelve esa columna

    # 2) coincidencia parcial (contains)
    for col in df.columns:  # recorre todas las columnas
        col_l = str(col).lower()  # nombre de la columna en minúsculas
        for cand in candidatos:  # recorre los nombres candidatos
            if cand in col_l:  # si el candidato está contenido en el nombre
                return col  # devuelve esa columna
    return None  # no se encontró ninguna columna


def calcular_iqr_outliers(serie):  # función: cuenta atípicos con el método IQR
    """Cuenta valores atipicos con el metodo del rango intercuartilico (IQR)."""  # descripción de la función
    serie_num = pd.to_numeric(serie, errors="coerce").dropna()  # convierte a número y quita vacíos
    if serie_num.empty:  # si no hay números
        return 0, None, None  # no hay atípicos ni límites
    q1 = serie_num.quantile(0.25)  # primer cuartil (25 %)
    q3 = serie_num.quantile(0.75)  # tercer cuartil (75 %)
    iqr = q3 - q1  # rango intercuartílico
    lim_inf = q1 - 1.5 * iqr  # límite inferior normal
    lim_sup = q3 + 1.5 * iqr  # límite superior normal
    n_outliers = int(((serie_num < lim_inf) | (serie_num > lim_sup)).sum())  # cuenta los valores fuera de los límites
    return n_outliers, lim_inf, lim_sup  # devuelve la cantidad y los límites


# ====================================================================
# Carga y procesamiento del Excel
# ====================================================================
def cargar_excel():  # función: abre un Excel elegido por el usuario
    ruta = filedialog.askopenfilename(  # ventana para elegir el archivo:
        title="Selecciona la base de datos de pacientes",  # título de la ventana
        filetypes=[("Archivos Excel", "*.xlsx *.xls"), ("Todos los archivos", "*.*")],  # solo archivos Excel (o todos)
    )  # cierra la llamada
    if not ruta:  # si el usuario canceló
        return  # no hace nada

    try:  # intenta leer el archivo
        df = pd.read_excel(ruta)  # lee el Excel
    except Exception as e:  # si ocurre un error al leer
        messagebox.showerror("Error al leer el archivo", f"No se pudo abrir el Excel:\n{e}")  # muestra el error
        return  # sale de la función

    if df.empty:  # si el Excel no tiene filas
        messagebox.showwarning("Archivo vacio", "El archivo cargado no contiene filas.")  # avisa al usuario
        return  # sale de la función

    procesar_dataframe(df, ruta)  # procesa la tabla cargada


def procesar_dataframe(df, ruta):  # función: detecta las columnas y calcula los totales
    global dataframe_actual  # usa la variable global
    dataframe_actual = df  # guarda la tabla para la pestaña EDA

    nombre_archivo = ruta.split("/")[-1].split("\\")[-1]  # nombre del archivo sin la carpeta
    total = len(df)  # total de filas (pacientes)
    con = None  # pacientes con complicación (aún no calculado)
    modo_detectado = ""  # texto que describe lo detectado

    # --- Caso 1: base de datos a nivel de paciente, con columna tipo
    #     COMPLICACIONES (valores: "Ninguna", "Sepsis", "Hemorragia", etc.)
    col_comp = encontrar_columna(df, ["complicaciones", "complicacion"])  # busca la columna COMPLICACIONES
    if col_comp is not None:  # si existe:
        serie = df[col_comp].astype(str).str.strip().str.lower()  # valores en minúsculas y sin espacios
        con = int((~serie.isin(VALORES_SIN_COMPLICACION)).sum())  # cuenta los que NO son 'ninguna'
        modo_detectado = f"Columna por paciente detectada: '{col_comp}'"  # mensaje para el usuario

    # --- Caso 2: archivo ya resumido en dos columnas, p.ej.
    #     'complicacion' (Si/No) y 'numero_pacientes' (conteo)
    if con is None:  # si no se encontró la columna por paciente:
        col_flag = encontrar_columna(df, ["complicacion", "complicaciones", "tiene_complicacion"])  # busca una columna de sí/no
        col_num = encontrar_columna(  # busca una columna con el número de pacientes:
            df, ["numero_pacientes", "numero de pacientes", "n_pacientes",  # posibles nombres
                 "numero_de_pacientes", "cantidad_pacientes", "cantidad", "total_pacientes"]  # más nombres posibles
        )  # cierra la llamada
        if col_flag is not None and col_num is not None:  # si existen ambas columnas:
            total = int(pd.to_numeric(df[col_num], errors="coerce").fillna(0).sum())  # total = suma de la columna de conteo
            flags = df[col_flag].astype(str).str.strip().str.lower()  # valores sí/no en minúsculas
            mask_con = flags.isin(VALORES_CON_FLAG)  # filas que dicen 'sí'
            con = int(pd.to_numeric(df.loc[mask_con, col_num], errors="coerce").fillna(0).sum())  # suma de pacientes con complicación
            modo_detectado = f"Formato resumido detectado: '{col_flag}' + '{col_num}'"  # mensaje para el usuario

    if con is None:  # si no se pudo detectar nada:
        # No se pudo detectar automaticamente: se deja el total y se pide
        # completar manualmente el numero de pacientes con complicacion.
        entry_total.delete(0, tk.END)  # borra el campo del total
        entry_total.insert(0, str(total))  # escribe el total de filas
        label_archivo.config(  # actualiza el mensaje del archivo:
            text=f"Archivo: {nombre_archivo} ({total} filas). "  # nombre y número de filas
                 f"No se detecto una columna de complicaciones: completa 'Con complicacion' manualmente."  # pide completar el dato a mano
        )  # cierra la llamada
        messagebox.showwarning(  # muestra un aviso:
            "Columnas no reconocidas",  # título del aviso
            "Se cargaron los datos, pero no se encontro una columna de complicaciones "  # texto del aviso (línea 1)
            "reconocible automaticamente.\nSe cargo el total de pacientes; completa el "  # texto del aviso (línea 2)
            "campo 'Total de pacientes con complicaciones' manualmente y presiona Calcular."  # texto del aviso (línea 3)
        )  # cierra la llamada
        actualizar_eda(df)  # igual actualiza la pestaña EDA
        return  # sale de la función

    entry_con.delete(0, tk.END)  # borra el campo de pacientes con complicación
    entry_con.insert(0, str(con))  # escribe el valor calculado
    entry_total.delete(0, tk.END)  # borra el campo del total
    entry_total.insert(0, str(total))  # escribe el total
    label_archivo.config(text=f"Archivo cargado: {nombre_archivo}  |  {modo_detectado}")  # muestra el archivo cargado y lo detectado

    calcular()  # calcula la prevalencia
    actualizar_eda(df)  # actualiza la pestaña EDA
    notebook.select(tab_calculadora)  # muestra la pestaña de la calculadora


# ====================================================================
# Calculo de la metrica (misma logica del codigo original)
# ====================================================================
def calcular():  # función: calcula la prevalencia con los campos
    texto_con = entry_con.get().strip()  # texto del campo 'con complicación'
    texto_total = entry_total.get().strip()  # texto del campo 'total'

    if not texto_con or not texto_total:  # si falta algún campo
        messagebox.showerror("Error", "Debes llenar los dos campos.")  # muestra un error
        return  # sale de la función
    try:  # intenta convertir a número
        con_complicacion = int(float(texto_con))  # pacientes con complicación
        total_pacientes = int(float(texto_total))  # total de pacientes
    except ValueError:  # si no son números
        messagebox.showerror("Error", "Los campos deben ser numeros enteros.")  # muestra un error
        return  # sale de la función
    if total_pacientes <= 0:  # si el total es 0 o negativo
        messagebox.showerror("Error", "El total de pacientes debe ser mayor a 0.")  # muestra un error
        return  # sale de la función
    if con_complicacion > total_pacientes:  # si hay más complicados que pacientes
        messagebox.showerror("Error", "Los pacientes con complicacion no pueden ser mas que el total.")  # muestra un error
        return  # sale de la función

    sin_complicacion = total_pacientes - con_complicacion  # pacientes sin complicación
    prevalencia = (con_complicacion / total_pacientes) * 100  # fórmula de la prevalencia (%)
    brecha_meta = prevalencia - META_PREVALENCIA  # diferencia con la meta (puntos porcentuales)
    pacientes_a_reducir = max(0, round((prevalencia - META_PREVALENCIA) / 100 * total_pacientes))  # pacientes que habría que reducir para llegar a la meta

    resultado_label.config(  # muestra el resultado en la ventana:
        text=(  # texto del resultado:
            f"Total de pacientes: {total_pacientes}\n"  # total de pacientes
            f"Con complicacion: {con_complicacion}\n"  # con complicación
            f"Sin complicacion: {sin_complicacion}\n"  # sin complicación
            f"Prevalencia: {prevalencia:.2f}%\n"  # prevalencia
            f"Meta del proyecto: {META_PREVALENCIA:.2f}%  "  # meta del proyecto
            f"({'por encima' if brecha_meta > 0 else 'por debajo'} de la meta por "  # si está por encima o por debajo
            f"{abs(brecha_meta):.2f} puntos, ~{pacientes_a_reducir} pacientes a reducir)"  # brecha y pacientes a reducir
        )  # cierra el texto
    )  # cierra la llamada

    dibujar_graficas(con_complicacion, sin_complicacion, total_pacientes, prevalencia)  # dibuja los gráficos


def dibujar_graficas(con_complicacion, sin_complicacion, total_pacientes, prevalencia):  # función: dibuja los gráficos de la calculadora
    for widget in frame_graficas.winfo_children():  # recorre los gráficos anteriores
        widget.destroy()  # los elimina

    etiquetas = ["Con complicacion", "Sin complicacion"]  # etiquetas de las dos categorías
    valores = [con_complicacion, sin_complicacion]  # valores de las dos categorías

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 4.2))  # figura con 2 gráficos

    # grafica de pastel
    ax1.pie(  # gráfico de pastel:
        valores,  # valores
        labels=etiquetas,  # etiquetas
        autopct="%1.2f%%",  # porcentajes con 2 decimales
        colors=["#E74C3C", "#2ECC71"],  # rojo y verde
        startangle=90,  # empieza arriba
        explode=(0.05, 0),  # separa un poco la porción de complicaciones
        textprops={"fontsize": 9},  # tamaño de letra
    )  # cierra la llamada
    ax1.set_title("Prevalencia de complicaciones", fontsize=10, fontweight="bold")  # título del pastel

    # grafica de barras
    barras = ax2.bar(  # gráfico de barras:
        etiquetas,  # etiquetas
        valores,  # valores
        color=["#3498DB", "#95A5A6"],  # colores de las barras
        edgecolor="black",  # borde negro
        linewidth=1.2,  # grosor del borde
        width=0.5,  # ancho de las barras
    )  # cierra la llamada
    for barra in barras:  # recorre cada barra
        alto = barra.get_height()  # alto de la barra
        x = barra.get_x()  # posición horizontal
        ancho = barra.get_width()  # ancho de la barra
        if alto > 0:  # si la barra tiene altura
            paso = alto / 6  # divide la barra en 6 tramos
            for nivel in range(1, 6):  # recorre 5 niveles
                y = nivel * paso  # altura del nivel
                ax2.plot([x + 0.06, x + ancho - 0.06], [y, y], color="white", linewidth=1, alpha=0.6)  # dibuja una línea blanca decorativa
        ax2.text(barra.get_x() + ancho / 2, alto + total_pacientes * 0.01,  # escribe el valor sobre la barra
                  f"{int(alto)}", ha="center", va="bottom", fontsize=9, fontweight="bold")  # formato del texto

    # lineas de referencia: baseline y meta del proyecto (en numero de pacientes)
    linea_baseline = BASELINE_PREVALENCIA / 100 * total_pacientes  # baseline expresado en número de pacientes
    linea_meta = META_PREVALENCIA / 100 * total_pacientes  # meta expresada en número de pacientes
    ax2.axhline(linea_baseline, color="#8E44AD", linestyle="--", linewidth=1.2,  # línea del baseline histórico
                label=f"Baseline hist. ({BASELINE_PREVALENCIA:.2f}%)")  # etiqueta del baseline
    ax2.axhline(linea_meta, color="#F39C12", linestyle="--", linewidth=1.2,  # línea de la meta
                label=f"Meta ({META_PREVALENCIA:.0f}%)")  # etiqueta de la meta
    ax2.legend(fontsize=7, loc="upper right")  # leyenda

    ax2.set_title("Con vs sin complicacion", fontsize=10, fontweight="bold")  # título de las barras
    ax2.set_ylabel("Numero de pacientes")  # nombre del eje Y

    fig.tight_layout()  # ajusta los márgenes

    canvas = FigureCanvasTkAgg(fig, master=frame_graficas)  # pone la figura dentro de la ventana
    canvas.draw()  # dibuja la figura
    canvas.get_tk_widget().pack()  # la muestra
    plt.close(fig)  # libera la memoria de la figura


# ====================================================================
# Pestaña de Analisis Exploratorio de Datos (EDA)
# ====================================================================
def actualizar_eda(df):  # función: actualiza la pestaña EDA
    for widget in frame_eda_texto.winfo_children():  # recorre los textos anteriores
        widget.destroy()  # los elimina
    for widget in frame_eda_grafico.winfo_children():  # recorre los gráficos anteriores
        widget.destroy()  # los elimina

    texto = tk.Text(frame_eda_texto, height=14, wrap="word", font=("Consolas", 9))  # cuadro de texto para el resumen
    texto.pack(fill="both", expand=True, padx=5, pady=5)  # lo ubica en la ventana

    filas, columnas = df.shape  # filas y columnas del Excel
    texto.insert("end", f"Filas x Columnas: {filas} x {columnas}\n\n")  # escribe el tamaño

    # --- Valores faltantes ---
    nulos = df.isnull().sum()  # vacíos por columna
    nulos = nulos[nulos > 0]  # solo las columnas con vacíos
    texto.insert("end", "Valores faltantes por columna:\n")  # título de la sección
    if nulos.empty:  # si no hay vacíos
        texto.insert("end", "  (no se detectaron valores faltantes)\n")  # lo indica
    else:  # si hay vacíos:
        for col, n in nulos.items():  # recorre cada columna con vacíos
            pct = n / filas * 100  # porcentaje de vacíos
            texto.insert("end", f"  - {col}: {n} ({pct:.2f}%)\n")  # escribe la columna, cantidad y porcentaje
    texto.insert("end", "\n")  # línea en blanco

    # --- Valores atipicos (IQR) en columnas numericas clave ---
    texto.insert("end", "Valores atipicos (metodo IQR) en columnas numericas:\n")  # título de la sección de atípicos
    columnas_numericas = df.select_dtypes(include=[np.number]).columns.tolist()  # columnas numéricas
    if not columnas_numericas:  # si no hay columnas numéricas
        texto.insert("end", "  (no se encontraron columnas numericas)\n")  # lo indica
    else:  # si hay columnas numéricas:
        for col in columnas_numericas:  # recorre cada una
            n_out, lim_inf, lim_sup = calcular_iqr_outliers(df[col])  # cuenta sus atípicos
            if n_out > 0:  # si tiene atípicos
                texto.insert("end", f"  - {col}: {n_out} atipicos (limites ~[{lim_inf:.1f}, {lim_sup:.1f}])\n")  # escribe la cantidad y los límites
    texto.insert("end", "\n")  # línea en blanco

    # --- Distribucion por tipo de complicacion (si existe la columna) ---
    col_comp = encontrar_columna(df, ["complicaciones", "complicacion"])  # busca la columna COMPLICACIONES
    conteo_tipo = None  # conteo por tipo (aún vacío)
    if col_comp is not None:  # si existe la columna:
        conteo_tipo = df[col_comp].astype(str).str.strip().value_counts()  # cuenta pacientes por tipo
        texto.insert("end", f"Distribucion por tipo ('{col_comp}'):\n")  # título de la sección
        for tipo, n in conteo_tipo.items():  # recorre cada tipo
            texto.insert("end", f"  - {tipo}: {n} ({n / filas * 100:.2f}%)\n")  # escribe cantidad y porcentaje

    texto.config(state="disabled")  # bloquea el texto para que no se edite

    # --- Grafico: distribucion por tipo de complicacion ---
    if conteo_tipo is not None and len(conteo_tipo) > 0:  # si hay conteo por tipo:
        fig, ax = plt.subplots(figsize=(8.5, 4.2))  # figura del gráfico
        conteo_tipo_ordenado = conteo_tipo.sort_values(ascending=True)  # ordena de menor a mayor
        ax.barh(conteo_tipo_ordenado.index.astype(str), conteo_tipo_ordenado.values,  # barras horizontales
                color="#3498DB", edgecolor="black")  # color y borde
        ax.set_title("Casos por tipo de complicacion", fontsize=10, fontweight="bold")  # título
        ax.set_xlabel("Numero de pacientes")  # nombre del eje X
        fig.tight_layout()  # ajusta los márgenes

        canvas = FigureCanvasTkAgg(fig, master=frame_eda_grafico)  # pone la figura dentro de la ventana
        canvas.draw()  # dibuja la figura
        canvas.get_tk_widget().pack()  # la muestra
        plt.close(fig)  # libera la memoria de la figura


# ====================================================================
# Modelo de riesgo (regresion logistica de la notebook h3_1)
# ====================================================================
MODELO = None  # (resultado statsmodels, umbral, medianas)

ETIQUETAS_NUMERICAS = {  # variables numéricas del formulario y su etiqueta:
    "EDAD": "Edad (anios)", "IMC": "IMC (kg/m2)", "PRESION_SISTOLICA": "Presion sistolica (mmHg)",  # edad, IMC y presión
    "FRECUENCIA_CARDIACA": "Frecuencia cardiaca (lpm)", "TEMPERATURA_C": "Temperatura (C)",  # frecuencia cardiaca y temperatura
    "GLUCEMIA": "Glucemia (mg/dL)", "COLESTEROL_TOTAL": "Colesterol total (mg/dL)",  # glucemia y colesterol
    "TRIGLICERIDOS": "Trigliceridos (mg/dL)", "HEMOGLOBINA": "Hemoglobina (g/dL)",  # triglicéridos y hemoglobina
    "CREATININA": "Creatinina (mg/dL)", "NUMERO_CONTROLES": "Numero de controles",  # creatinina y controles
    "N_ENFERMEDADES": "Numero de enfermedades", "NIVEL_SOCIOECONOMICO_NUM": "Nivel socioeconomico (1-7)",  # enfermedades y nivel socioeconómico
}  # cierra el diccionario
ETIQUETAS_BINARIAS = {  # variables sí/no del formulario y su etiqueta:
    "SEXO_M": "Sexo masculino", "INTERNADO": "Sera internado", "PROCEDIMIENTO_INVASIVO": "Procedimiento invasivo",  # sexo, internación y procedimiento
    "SIN_SEGURO": "Sin seguro de salud", "DX_DIABETES": "Diabetes", "DX_HIPERTENSION": "Hipertension",  # seguro, diabetes e hipertensión
    "DX_RENAL_CRONICA": "Enfermedad renal cronica", "DX_CARDIOVASCULAR": "Enf. cardiovascular / ACV",  # enfermedad renal y cardiovascular
    "DX_CANCER": "Cancer", "DX_VIH": "VIH/SIDA", "DX_CIRROSIS": "Cirrosis hepatica", "DX_ANEMIA": "Anemia",  # cáncer, VIH, cirrosis y anemia
}  # cierra el diccionario


def entrenar_modelo():  # función: entrena el modelo de riesgo
    """Entrena la regresion logistica con la misma particion de la notebook (80/20, semilla 777)."""  # descripción de la función
    import statsmodels.api as sm  # regresión logística con statsmodels
    from sklearn.model_selection import train_test_split  # partición entrenamiento/prueba
    from sklearn.metrics import roc_curve  # curva ROC (para el umbral)
    df = prep.limpiar_datos(prep.cargar_datos())  # carga y limpia los datos del proyecto
    X, y = df[prep.VARIABLES_MODELO], df["TARGET_COMPLICACION"]  # variables predictoras y objetivo
    X_train, X_test, y_train, _ = train_test_split(X, y, test_size=0.20, random_state=777, stratify=y)  # misma partición que la notebook (80/20, semilla 777)
    X_train, _, medianas = prep.imputar_con_train(X_train, X_test)  # imputa vacíos con la mediana de TRAIN
    modelo = sm.Logit(y_train.astype(int), sm.add_constant(X_train.astype(float), has_constant="add")).fit(disp=0)  # entrena la regresión logística
    prob = modelo.predict(sm.add_constant(X_train.astype(float), has_constant="add"))  # probabilidades en TRAIN
    fpr, tpr, umbrales = roc_curve(y_train, prob)  # curva ROC en TRAIN
    umbral = float(umbrales[np.argmax(tpr - fpr)])  # umbral de Youden
    return modelo, umbral, medianas  # devuelve modelo, umbral y medianas


def predecir_riesgo(paciente):  # función: calcula el riesgo de un paciente
    """paciente: dict con las variables del modelo. Devuelve (probabilidad, umbral)."""  # descripción de la función
    global MODELO  # usa la variable global del modelo
    if MODELO is None:  # si el modelo aún no se entrenó
        MODELO = entrenar_modelo()  # lo entrena una sola vez
    modelo, umbral, medianas = MODELO  # recupera modelo, umbral y medianas
    fila = pd.DataFrame([{v: paciente.get(v, medianas.get(v, 0)) for v in prep.VARIABLES_MODELO}]).astype(float)  # fila con los datos del paciente (mediana si falta alguno)
    fila.insert(0, "const", 1.0)  # agrega la constante del modelo
    return float(modelo.predict(fila)[0]), umbral  # devuelve la probabilidad y el umbral


def calcular_riesgo():  # función: botón 'Calcular riesgo'
    try:  # intenta leer los números
        paciente = {v: float(entradas_num[v].get().replace(",", ".")) for v in ETIQUETAS_NUMERICAS}  # lee cada campo numérico (acepta coma decimal)
    except ValueError:  # si algún valor no es número
        messagebox.showerror("Error", "Revisa los valores numericos del paciente.")  # muestra un error
        return  # sale de la función
    paciente.update({v: float(variables_bin[v].get()) for v in ETIQUETAS_BINARIAS})  # agrega las casillas sí/no
    try:  # intenta calcular el riesgo
        prob, umbral = predecir_riesgo(paciente)  # probabilidad y umbral
    except FileNotFoundError as e:  # si no se encuentra el Excel
        messagebox.showerror("Datos no encontrados", str(e))  # muestra el error
        return  # sale de la función
    alto = prob >= umbral  # ¿supera el umbral?
    resultado_riesgo.config(  # muestra el resultado:
        text=(f"Probabilidad estimada de complicacion: {prob:.1%}\n"  # probabilidad estimada
              f"Umbral del modelo: {umbral:.1%}  ->  "  # umbral del modelo
              f"{'RIESGO ALTO: priorizar en el programa de prevencion' if alto else 'Riesgo bajo: seguimiento habitual'}"),  # recomendación según el riesgo
        fg="#C0392B" if alto else "#1E8449",  # rojo si es alto, verde si es bajo
    )  # cierra la llamada


if __name__ == "__main__":  # la ventana solo se abre al ejecutar este archivo directamente
    # ====================================================================
    # Interfaz grafica
    # ====================================================================
    ventana = tk.Tk()  # ventana principal
    ventana.title("Prevalencia de Complicaciones - Proyecto DM")  # título de la ventana
    ventana.geometry("780x780")  # tamaño de la ventana

    titulo = tk.Label(ventana, text="Calculo de Prevalencia de Complicaciones",  # título dentro de la ventana
                       font=("Arial", 14, "bold"))  # fuente del título
    titulo.pack(pady=10)  # lo ubica con margen

    notebook = ttk.Notebook(ventana)  # contenedor de pestañas
    notebook.pack(fill="both", expand=True, padx=10, pady=5)  # lo ubica ocupando la ventana

    tab_calculadora = tk.Frame(notebook)  # pestaña de la calculadora
    tab_eda = tk.Frame(notebook)  # pestaña del EDA
    notebook.add(tab_calculadora, text="Calculadora")  # agrega la pestaña de la calculadora
    notebook.add(tab_eda, text="Analisis Exploratorio (EDA)")  # agrega la pestaña del EDA
    tab_riesgo = tk.Frame(notebook)  # pestaña del riesgo de un paciente
    notebook.add(tab_riesgo, text="Riesgo de un paciente")  # agrega la pestaña de riesgo

    # ---------------- Pestaña 1: Calculadora ----------------
    frame_carga = tk.Frame(tab_calculadora)  # contenedor del botón de carga
    frame_carga.pack(pady=8)  # lo ubica

    boton_cargar = tk.Button(  # botón para cargar el Excel:
        frame_carga, text="Cargar Excel de pacientes", command=cargar_excel,  # texto y acción
        bg="#2ECC71", fg="white", font=("Arial", 11, "bold"), width=25,  # colores, fuente y ancho
    )  # cierra la llamada
    boton_cargar.pack()  # lo muestra

    label_archivo = tk.Label(tab_calculadora, text="Ningun archivo cargado (puedes tambien llenar los campos a mano)",  # texto con el archivo cargado
                              font=("Arial", 9), fg="#555555", wraplength=700, justify="center")  # fuente y formato
    label_archivo.pack(pady=(0, 8))  # lo ubica

    frame_con = tk.Frame(tab_calculadora)  # fila del campo 'con complicación'
    frame_con.pack(pady=5)  # la ubica
    tk.Label(frame_con, text="Total de pacientes con complicaciones:", width=32, anchor="w").pack(side="left")  # etiqueta del campo
    entry_con = tk.Entry(frame_con, width=15)  # campo de texto
    entry_con.pack(side="left")  # lo ubica

    frame_total = tk.Frame(tab_calculadora)  # fila del campo 'total'
    frame_total.pack(pady=5)  # la ubica
    tk.Label(frame_total, text="Total de pacientes:", width=32, anchor="w").pack(side="left")  # etiqueta del campo
    entry_total = tk.Entry(frame_total, width=15)  # campo de texto
    entry_total.pack(side="left")  # lo ubica

    boton = tk.Button(tab_calculadora, text="Calcular", command=calcular,  # botón 'Calcular'
                       bg="#3498DB", fg="white", font=("Arial", 11, "bold"), width=15)  # colores, fuente y ancho
    boton.pack(pady=10)  # lo ubica

    resultado_label = tk.Label(tab_calculadora, text="", font=("Arial", 11), justify="left")  # texto del resultado
    resultado_label.pack(pady=5)  # lo ubica

    frame_graficas = tk.Frame(tab_calculadora)  # contenedor de los gráficos
    frame_graficas.pack(pady=10)  # lo ubica

    # ---------------- Pestaña 2: EDA ----------------
    frame_eda_texto = tk.Frame(tab_eda)  # contenedor del texto del EDA
    frame_eda_texto.pack(fill="both", expand=False, padx=5, pady=5)  # lo ubica

    frame_eda_grafico = tk.Frame(tab_eda)  # contenedor del gráfico del EDA
    frame_eda_grafico.pack(fill="both", expand=True, padx=5, pady=5)  # lo ubica

    tk.Label(frame_eda_texto, text="Carga un Excel en la pestaña 'Calculadora' para ver aqui el resumen del dataset.",  # mensaje inicial del EDA
              font=("Arial", 9), fg="#555555").pack()  # fuente y color

    # ---------------- Pestaña 3: Riesgo de un paciente ----------------
    tk.Label(tab_riesgo, text="Ingresa los datos del paciente al momento del ingreso.\n"  # instrucciones de la pestaña de riesgo
             "El modelo (regresion logistica, AUC 0.78) se entrena con la base del proyecto al presionar el boton.",  # explica el modelo
             font=("Arial", 9), fg="#555555", justify="center").pack(pady=6)  # fuente y ubicación
    frame_form = tk.Frame(tab_riesgo)  # contenedor del formulario
    frame_form.pack(pady=4)  # lo ubica
    VALORES_INICIALES = {"EDAD": 65, "IMC": 25.0, "PRESION_SISTOLICA": 130, "FRECUENCIA_CARDIACA": 78,  # valores iniciales del formulario:
                         "TEMPERATURA_C": 36.8, "GLUCEMIA": 95, "COLESTEROL_TOTAL": 180, "TRIGLICERIDOS": 120,  # (continúa)
                         "HEMOGLOBINA": 14.0, "CREATININA": 0.9, "NUMERO_CONTROLES": 2, "N_ENFERMEDADES": 2,  # (continúa)
                         "NIVEL_SOCIOECONOMICO_NUM": 4}  # cierra el diccionario
    entradas_num, variables_bin = {}, {}  # campos numéricos y casillas creadas
    for i, (var, etiqueta) in enumerate(ETIQUETAS_NUMERICAS.items()):  # un campo por cada variable numérica
        tk.Label(frame_form, text=etiqueta + ":", anchor="w", width=26).grid(row=i, column=0, sticky="w", pady=1)  # etiqueta del campo
        e = tk.Entry(frame_form, width=10)  # campo de texto
        e.insert(0, str(VALORES_INICIALES[var]))  # valor inicial
        e.grid(row=i, column=1, padx=(0, 25), pady=1)  # ubicación en la grilla
        entradas_num[var] = e  # lo guarda para leerlo después
    for i, (var, etiqueta) in enumerate(ETIQUETAS_BINARIAS.items()):  # una casilla por cada variable sí/no
        variables_bin[var] = tk.IntVar(value=0)  # valor de la casilla (0 = no)
        tk.Checkbutton(frame_form, text=etiqueta, variable=variables_bin[var], anchor="w", width=26).grid(  # casilla con su etiqueta
            row=i, column=2, sticky="w")  # ubicación en la grilla
    tk.Button(tab_riesgo, text="Calcular riesgo", command=calcular_riesgo,  # botón 'Calcular riesgo'
              bg="#E67E22", fg="white", font=("Arial", 11, "bold"), width=18).pack(pady=10)  # colores, fuente y ubicación
    resultado_riesgo = tk.Label(tab_riesgo, text="", font=("Arial", 11, "bold"), justify="center")  # texto del resultado de riesgo
    resultado_riesgo.pack(pady=5)  # lo ubica

    ventana.mainloop()  # mantiene la ventana abierta
