"""API del sistema inteligente para el monitoreo de equipos industriales (FastAPI).

Archivo generado por la plantilla del Núcleo 4. Cambios documentados respecto de la plantilla:
1. Una alerta en False se registra como el hecho no_alerta_<variable>, igual que en el Núcleo 3
   (una alerta ausente comprobada NO es lo mismo que un dato desconocido).
2. Se agregan las probabilidades de la CNN y la LSTM y la acción principal elegida con el criterio de
   selección del Núcleo 3 (accion_principal y acciones_descartadas). El campo recomendacion se conserva.
"""
from pathlib import Path
import json
import numpy as np
import tensorflow as tf
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from motor import inferencia_adelante, seleccionar_accion

base = Path(__file__).resolve().parent
cnn = tf.keras.models.load_model(base / 'cnn_seleccionada.keras', compile=False)
lstm = tf.keras.models.load_model(base / 'lstm_seleccionada.keras', compile=False)
reglas = json.loads((base / 'reglas_mejoradas.json').read_text(encoding='utf-8'))
VERSION = '1.0.0'
app = FastAPI(title='Sistema inteligente industrial', version=VERSION)


class Solicitud(BaseModel):
    imagen: list
    secuencia: list
    alerta_temperatura: bool
    alerta_vibracion: bool


@app.get('/')
@app.get('/salud')
def salud():
    return {'estado': 'Disponible', 'modelos': 'Cargados', 'sistema_experto': 'Disponible',
            'reglas': len(reglas), 'version': VERSION}


@app.post('/predecir')
def predecir(datos: Solicitud):
    try:
        imagen = np.asarray(datos.imagen, dtype=np.float32)
        secuencia = np.asarray(datos.secuencia, dtype=np.float32)
        for a, forma in [(imagen, (32, 32, 1)), (secuencia, (10, 3))]:
            if a.shape != forma or not np.isfinite(a).all() or (a < 0).any() or (a > 1).any():
                raise ValueError('Dimensiones o valores de entrada incorrectos')
    except (ValueError, TypeError) as e:
        raise HTTPException(status_code=422, detail=str(e))
    pc = float(cnn(imagen[None], training=False).numpy().ravel()[0])
    pl = float(lstm(secuencia[None], training=False).numpy().ravel()[0])
    hechos = {'cnn_posible_anomalia' if pc >= .5 else 'cnn_normal',
              'lstm_posible_anomalia' if pl >= .5 else 'lstm_normal'}
    # Cambio 1: alerta presente -> alerta_<variable>; alerta ausente -> no_alerta_<variable> (Núcleo 3).
    hechos.add('alerta_temperatura' if datos.alerta_temperatura else 'no_alerta_temperatura')
    hechos.add('alerta_vibracion' if datos.alerta_vibracion else 'no_alerta_vibracion')
    conclusiones, historial = inferencia_adelante(hechos, reglas)
    nuevas = sorted(conclusiones - hechos)
    principal, descartadas = seleccionar_accion(historial, reglas)  # Cambio 2
    return {'clasificacion_cnn': 'Posible anomalía' if pc >= .5 else 'Normal',
            'clasificacion_lstm': 'Posible anomalía' if pl >= .5 else 'Normal',
            'probabilidad_cnn': round(pc, 6), 'probabilidad_lstm': round(pl, 6),
            'hechos': sorted(hechos), 'reglas_aplicadas': historial,
            'recomendacion': nuevas or ['Sin regla aplicable: solicitar revisión humana'],
            'accion_principal': principal or {'accion': 'Sin acción principal: solicitar revisión humana'},
            'acciones_descartadas': descartadas,
            'validacion': 'Pendiente de validación técnica', 'version': VERSION}
