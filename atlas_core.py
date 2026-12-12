
import json
import os
from datetime import datetime

# ==========================================
# CONFIGURACIÓN
# ==========================================

CARPETA_DATOS = os.environ.get("ATLAS_DATA_DIR", "data")
RUTA_MEMORIA = os.path.join(CARPETA_DATOS, "memoria.json")


def fecha_actual():
    return datetime.now().isoformat(timespec="seconds")


# ==========================================
# CARGA Y PROTECCIÓN DE MEMORIA
# ==========================================

def cargar_memoria():
    os.makedirs(CARPETA_DATOS, exist_ok=True)

    if os.path.exists(RUTA_MEMORIA):
        try:
            with open(RUTA_MEMORIA, "r", encoding="utf-8") as archivo:
                memoria = json.load(archivo)

        except (json.JSONDecodeError, OSError) as error:
            raise RuntimeError(
                "No se pudo leer memoria.json. "
                "El archivo original se conserva y no será sobrescrito."
            ) from error

        if not isinstance(memoria, dict):
            raise RuntimeError(
                "La estructura de memoria.json no es válida. "
                "Se conserva el archivo original."
            )

    else:
        memoria = {
            "identidad": "ATLAS",
            "version": "0.2",
            "recuerdos": [],
            "objetivos": [],
            "conocimientos": [],
            "experiencias": [],
            "cola_tareas": [],
            "tareas_core": []
        }

    secciones = [
        "recuerdos",
        "objetivos",
        "conocimientos",
        "experiencias",
        "cola_tareas",
        "tareas_core"
    ]

    for seccion in secciones:
        if seccion not in memoria:
            memoria[seccion] = []

        if not isinstance(memoria[seccion], list):
            raise RuntimeError(
                f"La sección {seccion} de la memoria no es válida. "
                "No se sobrescribirá el archivo."
            )

    # ======================================
    # MIGRACIÓN DE TAREAS ANTIGUAS
    # ======================================

    tareas_antiguas = memoria["cola_tareas"]
    tareas_nuevas = memoria["tareas_core"]

    ids_existentes = [
        tarea.get("id", 0)
        for tarea in tareas_nuevas
        if isinstance(tarea, dict)
        and isinstance(tarea.get("id"), int)
    ]

    siguiente_id = max(ids_existentes, default=0) + 1

    for tarea in tareas_antiguas:
        if isinstance(tarea, dict):
            tarea_migrada = tarea.copy()
        else:
            tarea_migrada = {
                "descripcion": str(tarea),
                "estado": "pendiente",
                "origen": "cola_tareas_antigua"
            }

        if not isinstance(tarea_migrada.get("id"), int):
            tarea_migrada["id"] = siguiente_id
            siguiente_id += 1

        tarea_migrada.setdefault("descripcion", "Tarea antigua")
        tarea_migrada.setdefault("estado", "pendiente")
        tarea_migrada.setdefault("objetivo", "General")

        tareas_nuevas.append(tarea_migrada)

    if tareas_antiguas:
        memoria["cola_tareas"] = []

    return memoria


# ==========================================
# GUARDADO SEGURO
# ==========================================

def guardar_memoria(memoria):
    if not isinstance(memoria, dict):
        raise ValueError("La memoria debe ser un diccionario.")

    os.makedirs(CARPETA_DATOS, exist_ok=True)

    archivo_temporal = RUTA_MEMORIA + ".tmp"

    try:
        with open(archivo_temporal, "w", encoding="utf-8") as archivo:
            json.dump(
                memoria,
                archivo,
                ensure_ascii=False,
                indent=4
            )

            archivo.flush()
            os.fsync(archivo.fileno())

        os.replace(archivo_temporal, RUTA_MEMORIA)

    except Exception:
        if os.path.exists(archivo_temporal):
            os.remove(archivo_temporal)
        raise


# ==========================================
# ESTADO GENERAL
# ==========================================

def estado_atlas():
    memoria = cargar_memoria()

    return {
        "identidad": memoria.get("identidad", "ATLAS"),
        "version": memoria.get("version", "0.2"),
        "recuerdos": len(memoria["recuerdos"]),
        "objetivos": len(memoria["objetivos"]),
        "conocimientos": len(memoria["conocimientos"]),
        "experiencias": len(memoria["experiencias"]),
        "tareas": len(memoria["tareas_core"])
    }


# ==========================================
# MEMORIA
# ==========================================

def recordar(texto):
    if not isinstance(texto, str):
        return "El recuerdo debe ser texto."

    texto = texto.strip()

    if not texto:
        return "No hay ningún recuerdo para guardar."

    memoria = cargar_memoria()

    memoria["recuerdos"].append({
        "contenido": texto,
        "fecha": fecha_actual(),
        "origen": "atlas_core"
    })

    guardar_memoria(memoria)

    return "♾️ Recuerdo guardado correctamente."


def consultar_recuerdos():
    memoria = cargar_memoria()
    return memoria["recuerdos"]


# ==========================================
# OBJETIVOS
# ==========================================

def crear_objetivo(nombre):
    if not isinstance(nombre, str):
        return "El objetivo debe ser texto."

    nombre = nombre.strip()

    if not nombre:
        return "Debes escribir un objetivo."

    memoria = cargar_memoria()

    objetivo = {
        "nombre": nombre,
        "estado": "pendiente",
        "fecha_creacion": fecha_actual()
    }

    memoria["objetivos"].append(objetivo)
    guardar_memoria(memoria)

    return f"♾️ Objetivo registrado: {nombre}"


def consultar_objetivos():
    memoria = cargar_memoria()
    return memoria["objetivos"]


def actualizar_objetivo(numero, nuevo_estado):
    memoria = cargar_memoria()
    objetivos = memoria["objetivos"]

    try:
        numero = int(numero)
    except (ValueError, TypeError):
        return "Número de objetivo inválido."

    if numero < 1 or numero > len(objetivos):
        return "Número de objetivo inválido."

    estados_validos = [
        "pendiente",
        "en_progreso",
        "completado"
    ]

    if nuevo_estado not in estados_validos:
        return "Estado no válido."

    objetivos[numero - 1]["estado"] = nuevo_estado

    guardar_memoria(memoria)

    return "Estado del objetivo actualizado."


# ==========================================
# TAREAS
# ==========================================

def crear_tarea(descripcion, objetivo="General"):
    if not isinstance(descripcion, str):
        return "La tarea debe ser texto."

    descripcion = descripcion.strip()

    if not descripcion:
        return "Debes escribir una tarea."

    memoria = cargar_memoria()
    tareas = memoria["tareas_core"]

    ids = [
        tarea.get("id", 0)
        for tarea in tareas
        if isinstance(tarea, dict)
        and isinstance(tarea.get("id"), int)
    ]

    siguiente_id = max(ids, default=0) + 1

    tarea = {
        "id": siguiente_id,
        "descripcion": descripcion,
        "objetivo": objetivo,
        "estado": "pendiente",
        "fecha_creacion": fecha_actual()
    }

    tareas.append(tarea)
    guardar_memoria(memoria)

    return f"♾️ Tarea registrada: {descripcion}"


def consultar_tareas():
    memoria = cargar_memoria()
    return memoria["tareas_core"]


def actualizar_tarea(id_tarea, nuevo_estado):
    estados_validos = [
        "pendiente",
        "en_progreso",
        "completada"
    ]

    if nuevo_estado not in estados_validos:
        return "Estado no válido."

    try:
        id_tarea = int(id_tarea)
    except (ValueError, TypeError):
        return "Identificador de tarea inválido."

    memoria = cargar_memoria()

    for tarea in memoria["tareas_core"]:
        if tarea.get("id") == id_tarea:
            tarea["estado"] = nuevo_estado
            guardar_memoria(memoria)
            return "♾️ Estado de tarea actualizado."

    return "No se encontró esa tarea."


# ==========================================
# FIN DEL MOTOR ATLAS
# ==========================================
