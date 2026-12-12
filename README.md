# Servicio del sistema inteligente para el monitoreo de equipos industriales

Prototipo académico del caso integrador (Núcleos 2, 3 y 4) del curso *Desarrollo y Gestión de Sistemas de IA* del Politécnico Internacional.
Autora: Heidy Geraldine Murillo Rocha.

## Propósito
Servicio web que recibe una **imagen simulada** de un componente y una **secuencia simulada** de sensores de un equipo industrial,
las clasifica con una **CNN** y una **LSTM** («Normal» o «Posible anomalía») y convierte esas clasificaciones, junto con dos alertas
simuladas (temperatura y vibración), en **hechos** para el **sistema experto** del Núcleo 3. Devuelve las conclusiones, las reglas
aplicadas y una recomendación explicable. Está pensado para que un técnico de mantenimiento consulte una orientación;
**no es un diagnóstico** y toda recomendación requiere validación técnica humana.

## Estructura de archivos
- `main.py`: API con FastAPI. Carga los modelos y las reglas, valida la entrada, ejecuta la CNN y la LSTM (umbral 0,5), construye los hechos y llama al motor.
- `motor.py`: encadenamiento hacia adelante del sistema experto y selección de la acción principal (prioridad → especificidad → orden), como en el Núcleo 3.
- `cnn_seleccionada.keras` y `lstm_seleccionada.keras`: CNN inicial (32×32×1, 23.265 parámetros) y LSTM ajustada (10×3, 5.153 parámetros) seleccionadas por validación en el Núcleo 2.
- `reglas_mejoradas.json`: base de 17 reglas SI–ENTONCES del Núcleo 3, sin modificar (el nombre se conserva por compatibilidad con el video).
- `requirements.txt` y `.python-version`: bibliotecas y versión de Python que instala la plataforma, iguales a las de Colab.
- `solicitud_prueba.json`: solicitud de ejemplo usada en las pruebas.
- `evidencias/`: cuadernos que re-ejecutan los núcleos 2 y 3 y exportan los modelos, las métricas y las reglas (procedencia).

## Rutas del servicio
| Ruta | Método | Descripción |
|---|---|---|
| `/salud` (y `/`) | GET | Informa si el servicio está disponible y si los modelos y las reglas están cargados. |
| `/predecir` | POST | Recibe la imagen, la secuencia y las alertas; devuelve clasificaciones, hechos, reglas aplicadas y recomendación. |

## Formato de la solicitud y de la respuesta
Solicitud (JSON):
- `imagen`: lista anidada de **32 × 32 × 1** valores entre 0 y 1.
- `secuencia`: lista anidada de **10 × 3** valores entre 0 y 1 (10 pasos, 3 variables).
- `alerta_temperatura` y `alerta_vibracion`: `true` o `false` (simuladas e independientes).

Respuesta (HTTP 200): `clasificacion_cnn`, `clasificacion_lstm`, `probabilidad_cnn`, `probabilidad_lstm`, `hechos`, `reglas_aplicadas`,
`recomendacion` (todas las conclusiones nuevas), `accion_principal`, `acciones_descartadas`, `validacion` y `version`.
Si la imagen o la secuencia tienen dimensiones o valores incorrectos, responde **HTTP 422** con el detalle del error y sin recomendación.

Ejemplo real de respuesta (prueba local en Colab con `solicitud_prueba.json`):
```json
{
  "clasificacion_cnn": "Posible anomalía",
  "clasificacion_lstm": "Posible anomalía",
  "probabilidad_cnn": 0.993286,
  "probabilidad_lstm": 0.999137,
  "hechos": [
    "alerta_temperatura",
    "alerta_vibracion",
    "cnn_posible_anomalia",
    "lstm_posible_anomalia"
  ],
  "reglas_aplicadas": [
    {
      "regla": "R1",
      "conclusion": "evidencia_termica"
    },
    {
      "regla": "R2",
      "conclusion": "evidencia_mecanica"
    },
    {
      "regla": "R3",
      "conclusion": "sensores_confirman_riesgo"
    },
    {
      "regla": "R6",
      "conclusion": "modelos_coinciden_anomalia"
    },
    {
      "regla": "R13",
      "conclusion": "recomendar_inspeccion_prioritaria"
    },
    {
      "regla": "R14",
      "conclusion": "recomendar_inspeccion_programada"
    }
  ],
  "recomendacion": [
    "evidencia_mecanica",
    "evidencia_termica",
    "modelos_coinciden_anomalia",
    "recomendar_inspeccion_prioritaria",
    "recomendar_inspeccion_programada",
    "sensores_confirman_riesgo"
  ],
  "accion_principal": {
    "regla": "R13",
    "accion": "recomendar_inspeccion_prioritaria",
    "prioridad": 5
  },
  "acciones_descartadas": [
    {
      "regla": "R14",
      "accion": "recomendar_inspeccion_programada",
      "prioridad": 3
    }
  ],
  "validacion": "Pendiente de validación técnica",
  "version": "1.0.0"
}
```

## Versiones
Python 3.13.18 · TensorFlow 2.21.0 (`tensorflow-cpu` en el servicio) · FastAPI y Uvicorn (últimas versiones al desplegar).

## Despliegue (Render, instancia gratuita)
1. Crear un *Web Service* en Render vinculado a este repositorio (rama `main`, *Root Directory* vacío, entorno Python 3).
2. *Build Command*: `pip install -r requirements.txt`
3. *Start Command*: `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. *Health Check Path*: `/salud`
Prueba local: `pip install -r requirements.txt` y luego `uvicorn main:app --reload`; abrir `http://127.0.0.1:8000/docs`.

## Limitaciones
- Modelos entrenados con **datos sintéticos** muy simples (métricas de 1,0 que no garantizan el desempeño con equipos reales).
- La imagen y la secuencia provienen de conjuntos **independientes**; combinarlas en una consulta es un escenario ilustrativo.
- Las recomendaciones son orientativas y requieren **validación técnica humana**.
- El servicio no tiene autenticación ni registro persistente; la instancia gratuita se **suspende por inactividad** y la primera consulta puede tardar.
- Las alertas solo admiten verdadero o falso (el servicio no recibe datos desconocidos), por lo que las reglas R9 a R12 del Núcleo 3 no se activan aquí.
