# Dataset de complicaciones hospitalarias — diccionario y reglas de generación

**Archivo:** `base_de_datos_complicaciones_hospitalarias.xlsx` (hoja *Base de Datos Medica*)
**Tamaño:** 10,000 pacientes × 41 variables (las mismas columnas del dataset original del proyecto)
**Naturaleza:** datos **simulados** con fines académicos (no corresponden a pacientes reales), construidos con reglas clínicas coherentes que se describen en este documento.

## 1. Datos de identificación y administrativos

Variables sin uso analítico: `NRO_REGISTRO`, `CI_PACIENTE`, `NOMBRE`, `APELLIDO1`, `APELLIDO2`, `SEXO`, `FECHA_NACIMIENTO`, `DEPARTAMENTO`, `CAPITAL_DEPTO`, `DIRECCION`, `TELEFONO`, `ASEGURAMIENTO`, `FECHA_REGISTRO`, `GRUPO_SANGUINEO` y `OBSERVACIONES`. Se usan solo para identificar el registro (y algunas, como sexo, departamento y seguro, como variables del modelo).

## 2. Reglas de coherencia

| Variable | Regla |
|---|---|
| `EDAD` | Edad a la **fecha de atención** (`FECHA_REGISTRO`), calculada con `FECHA_NACIMIENTO` |
| `NIVEL_EDUCATIVO`, `OCUPACION`, `ESTADO_CIVIL` | Acordes a la edad: menores de 18 son estudiantes y solteros; jubilados desde los 60 años; licenciatura desde los 22, maestría desde los 25, doctorado desde los 28. Los adultos mayores tienen menos escolaridad |
| `NIVEL_SOCIOECONOMICO` | Asociado al nivel educativo |
| `ENFERMEDADES` | De 1 a 4 diagnósticos, más numerosos con la edad. Solo mujeres de 15–45 años con embarazo, cesárea o parto; cáncer de próstata solo en hombres de 45 o más; cáncer de cérvix o de mama solo en mujeres; enfermedades crónicas (diabetes, hipertensión, renal, cardiovascular) más frecuentes con la edad; dengue y malaria sobre todo en tierras bajas (Santa Cruz, Beni, Pando); Chagas en valles y llanos; desnutrición, diarreas e infecciones respiratorias más frecuentes en niños |
| `ESTATURA_CM`, `PESO_KG`, `IMC` | Estatura según edad y sexo; el IMC se genera según edad y diagnóstico (obesidad, desnutrición); el peso se calcula con ese IMC y la estatura, de modo que **IMC = peso / estatura²** |
| `PRESION_ARTERIAL` | La sistólica sube con la edad y con la hipertensión; la diastólica es siempre al menos 20 mmHg menor que la sistólica |
| `GLUCEMIA` | Alrededor de 93 mg/dL; alrededor de 178 mg/dL en pacientes con diabetes |
| `COLESTEROL_TOTAL`, `TRIGLICERIDOS` | Suben con la edad, la obesidad, la diabetes y el diagnóstico correspondiente |
| `HEMOGLOBINA` | Depende de sexo y edad, es **más alta en departamentos de altura** (La Paz, Oruro, Potosí) y más baja con anemia, enfermedad renal, cáncer, desnutrición o embarazo |
| `CREATININA` | Mayor en hombres que en mujeres; elevada en enfermedad renal crónica |
| `TEMPERATURA_C`, `FRECUENCIA_CARDIACA` | Fiebre en enfermedades infecciosas; frecuencia cardiaca más alta en niños y con fiebre |
| `SINTOMAS` | Relacionados con los diagnósticos (por ejemplo, diabetes → sed excesiva y orina frecuente) |
| `TRATAMIENTO` | Según el diagnóstico más grave (enfermedad renal → diálisis; cáncer → quimioterapia o radioterapia; apendicitis → cirugía) |
| `ESTABLECIMIENTO_SALUD` | Coherente con la atención: los pacientes internados van a hospitales, los embarazos a maternidad y los niños al hospital pediátrico |
| `MEDIDA_PREVENCION` | Papanicolaou y mamografía solo en mujeres, examen de próstata solo en hombres de 45 o más, control prenatal solo en embarazadas |
| `RESULTADO_LABORATORIO` | Normal, anormal o crítico según los valores de laboratorio |

Los umbrales clínicos (glucemia 100 y 126 mg/dL, IMC 25 y 30, colesterol 200 y 240 mg/dL, creatinina, hemoglobina y presión 140/90 mmHg) son los de `H4 HOSPITALES/BIBLIOGRAFIA.md`.

## 3. Variable objetivo: `COMPLICACIONES`

La probabilidad de que un paciente tenga alguna complicación aumenta con:

- la edad (sobre todo después de los 40 años) y ser lactante;
- glucemia ≥ 180 mg/dL, creatinina > 1.5 mg/dL, anemia (ajustada por altitud), IMC ≥ 35 o < 18.5;
- estar internado y recibir un procedimiento invasivo (cirugía, diálisis, quimioterapia, cateterismo, terapia intensiva…);
- el número de enfermedades crónicas, el cáncer, el VIH y la cirrosis;
- no tener seguro y un nivel socioeconómico bajo (barreras de acceso).

Disminuye con el número de controles preventivos. Además se suma un componente **aleatorio**: ningún modelo puede acertar todos los casos, como pasa con datos reales.

El **tipo** de complicación depende del perfil del paciente: infección nosocomial en internados, sepsis con infecciones o VIH, hemorragia con cirugía o cirrosis, embolia con cáncer, cirugía u obesidad, reacción adversa con quimioterapia o polifarmacia, y fallo multiorgánico con enfermedad renal, cirrosis o terapia intensiva.

**Resultado:** prevalencia de complicaciones del **55.91 %** (5,591 de 10,000 pacientes).

## 4. Variables que NO deben usarse como predictoras

| Variable | Motivo |
|---|---|
| `DIAS_HOSPITALIZACION` (el número de días) | Las complicaciones **alargan** la estancia: el valor se conoce después de la complicación (fuga de información). Sí puede usarse "internado sí/no" (`DIAS_HOSPITALIZACION > 0`), que se decide al ingreso |
| `ESTADO_PACIENTE` | Es una consecuencia de la complicación (por ejemplo, fallecido) |
| `NRO_REGISTRO`, `CI_PACIENTE`, nombres, `DIRECCION`, `TELEFONO`, `OBSERVACIONES` | Son identificadores sin valor predictivo, y además son datos personales |

## 5. Problemas de calidad presentes (para la fase de preparación)

| Problema | Registros | Tratamiento sugerido |
|---|---|---|
| `IMC` vacío | 82 | Recalcular con peso y estatura |
| `COLESTEROL_TOTAL` vacío | 57 | Imputar con la mediana del entrenamiento |
| `PESO_KG` multiplicado por 10 (coma decimal mal digitada) | 15 | Detectar con el IMC o con el rango y dividir entre 10 |
| `TEMPERATURA_C` multiplicada por 10 (366 en vez de 36.6) | 12 | Dividir entre 10 |
| `GLUCEMIA` = 0 (cero en lugar de vacío) | 10 | Tratar como faltante |

## 6. Verificación de la señal (validación cruzada de 5 pliegues, ROC-AUC)

| Modelo | Variables | ROC-AUC |
|---|---|---|
| Regresión logística | Todas las clínicas y administrativas válidas | 0.77 |
| Árbol de decisión (profundidad 5) | Ídem | 0.75 |
| Random Forest | Ídem | 0.77 |
| Árbol de decisión (profundidad 4) | Solo EDAD, GLUCEMIA, SEXO y DEPARTAMENTO | 0.66 |
| Modelo tonto | — | 0.50 |

Comprobaciones de coherencia (todas en 0): hombres con embarazo, papanicolaou o control prenatal; mujeres con cáncer de próstata; embarazos antes de los 15 o después de los 45 años; osteoporosis antes de los 45; diastólica ≥ sistólica; IMC > 70; menores de 12 que no son estudiantes; jubilados menores de 60; menores de 18 casados o viudos.
