"""Motor del sistema experto (Núcleo 3) usado por el servicio.

inferencia_adelante: encadenamiento hacia adelante de la plantilla (sin cambios).
seleccionar_accion: AGREGADO para reproducir el criterio de selección del Núcleo 3 cuando varias
recomendaciones incompatibles se activan a la vez: mayor prioridad -> mayor especificidad
(más condiciones) -> orden en la base de reglas. Las reglas NO se modifican.
"""


def inferencia_adelante(hechos_iniciales, reglas):
    conocidos = set(hechos_iniciales)
    historial = []
    cambio = True
    while cambio:
        cambio = False
        for regla in reglas:
            conclusion = regla['conclusion']
            if set(regla['condiciones']).issubset(conocidos) and conclusion not in conocidos:
                conocidos.add(conclusion)
                historial.append({'regla': regla['id'], 'conclusion': conclusion})
                cambio = True
    return conocidos, historial


def es_accion(conclusion):
    """En la base del Núcleo 3, las acciones principales empiezan por recomendar_ o solicitar_."""
    return conclusion.startswith(('recomendar_', 'solicitar_'))


def seleccionar_accion(historial, reglas):
    """Elige UNA acción principal entre las reglas de acción aplicadas (criterio del Núcleo 3)."""
    orden = {r['id']: i for i, r in enumerate(reglas)}
    por_id = {r['id']: r for r in reglas}
    candidatas = [por_id[h['regla']] for h in historial if es_accion(h['conclusion'])]
    if not candidatas:
        return None, []
    candidatas.sort(key=lambda r: (-r.get('prioridad', 0), -len(r['condiciones']), orden[r['id']]))
    elegida, descartadas = candidatas[0], candidatas[1:]
    return ({'regla': elegida['id'], 'accion': elegida['conclusion'], 'prioridad': elegida.get('prioridad')},
            [{'regla': r['id'], 'accion': r['conclusion'], 'prioridad': r.get('prioridad')} for r in descartadas])
