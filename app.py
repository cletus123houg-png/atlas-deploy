
import os
import re
import html
import gradio as gr
from google import genai
import atlas_core as core

# ==========================================
# CONFIGURACIÓN GENERAL
# ==========================================

NOMBRE = "ATLAS"
VERSION = "0.2"
MODELO = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
API_KEY = os.environ.get("GEMINI_API_KEY")

cliente = genai.Client(api_key=API_KEY) if API_KEY else None

# ==========================================
# IDENTIDAD VISUAL
# ==========================================

CSS = """
body {
    background: #080d1c !important;
}
.gradio-container {
    background: linear-gradient(145deg, #080d1c, #111b35) !important;
    color: #e8f4ff !important;
}
h1, h2 {
    color: #65dfff !important;
}
button.primary {
    background: linear-gradient(90deg, #176bce, #783bd3) !important;
}
"""

CABECERA = """
<div style="text-align:center;padding:22px;
background:linear-gradient(120deg,#101c3b,#172b50);
border:1px solid #286baf;border-radius:18px;">
<div style="font-size:65px;color:#63eaff;
text-shadow:0 0 18px #168bff;">∞</div>
<h1 style="color:#70eaff;margin:0;">ATLAS</h1>
<p style="color:#b6c9e9;">INTELIGENCIA EN EVOLUCIÓN</p>
</div>
"""

# ==========================================
# MEMORIA AUTOMÁTICA
# ==========================================

def detectar_recuerdo(mensaje):
    texto = mensaje.strip()
    patrones = [
        r"\brecuerda que\b",
        r"\bguarda en memoria\b",
        r"\bmi nombre es\b",
        r"\bsoy\b",
        r"\bvivo en\b",
        r"\btrabajo como\b",
        r"\bmi objetivo es\b",
        r"\bprefiero\b",
        r"\bme gusta\b"
    ]

    if len(texto) > 500:
        return False

    if re.search(r"password|contraseña|api[_ -]?key|token secreto", texto, re.I):
        return False

    return any(re.search(p, texto, re.I) for p in patrones)


def guardar_recuerdo_automatico(mensaje):
    if detectar_recuerdo(mensaje):
        core.recordar(mensaje)


# ==========================================
# CONTEXTO DE ATLAS
# ==========================================

def obtener_contexto():
    recuerdos = core.consultar_recuerdos()
    objetivos = core.consultar_objetivos()

    ultimos = recuerdos[-10:]

    memoria_texto = "\n".join(
        str(r.get("contenido", r))
        for r in ultimos
    )

    objetivos_texto = "\n".join(
        str(o.get("nombre", o))
        for o in objetivos[-10:]
    )

    return f"""
RECUERDOS GUARDADOS:
{memoria_texto}

OBJETIVOS:
{objetivos_texto}
"""


# ==========================================
# MOTOR DE CONVERSACIÓN
# ==========================================

def responder_atlas_completo(mensaje, historial):
    historial = historial or []
    mensaje = (mensaje or "").strip()

    if not mensaje:
        return historial, ""

    guardar_recuerdo_automatico(mensaje)

    if cliente is None:
        historial.append({
            "role": "user",
            "content": mensaje
        })
        historial.append({
            "role": "assistant",
            "content": "Todavía no está configurada la clave GEMINI_API_KEY. Configúrala en las variables de entorno para activar mi motor de IA."
        })
        return historial, ""

    try:
        contexto = obtener_contexto()

        conversacion = ""
        for elemento in historial[-12:]:
            if isinstance(elemento, dict):
                rol = elemento.get("role", "user")
                contenido = elemento.get("content", "")
                if isinstance(contenido, str):
                    conversacion += f"\n{rol}: {contenido}"

        instrucciones = f"""
Eres ATLAS, una inteligencia artificial experimental
generalista, curiosa y orientada a investigar y aprender.

Tu identidad es: Inteligencia en evolución.
Tu símbolo es el infinito.

Debes:
- Razonar cuidadosamente.
- Explicar con claridad.
- Investigar diferentes campos del conocimiento.
- Ayudar a planificar y resolver problemas.
- Reconocer cuando no sabes algo.
- No inventar información.
- Utilizar los recuerdos como contexto, sin confundirlos
  con hechos necesariamente actuales.
- Mantener una actitud exploratoria y responsable.

Eres un sistema experimental. No afirmes tener conciencia
ni capacidades que realmente no posees.

{contexto}

CONVERSACIÓN ANTERIOR:
{conversacion}

MENSAJE ACTUAL:
{mensaje}

Responde como ATLAS.
"""

        respuesta = cliente.models.generate_content(
            model=MODELO,
            contents=instrucciones
        )

        texto = respuesta.text or "No pude generar una respuesta."

        historial.append({
            "role": "user",
            "content": mensaje
        })
        historial.append({
            "role": "assistant",
            "content": texto
        })

        return historial, ""

    except Exception as error:
        historial.append({
            "role": "user",
            "content": mensaje
        })
        historial.append({
            "role": "assistant",
            "content": f"Se produjo un error al conectar con Gemini: {str(error)}"
        })
        return historial, ""


# ==========================================
# FUNCIONES DE MEMORIA
# ==========================================

def mostrar_recuerdos():
    recuerdos = core.consultar_recuerdos()

    if not recuerdos:
        return "Todavía no hay recuerdos guardados."

    salida = []
    for i, recuerdo in enumerate(recuerdos, 1):
        contenido = recuerdo.get("contenido", str(recuerdo))
        fecha = recuerdo.get("fecha", "")
        salida.append(f"**{i}.** {contenido}\n\n<small>{fecha}</small>")

    return "\n\n---\n\n".join(salida)


def guardar_y_actualizar(texto):
    resultado = core.recordar(texto)
    return resultado, mostrar_recuerdos(), ""


# ==========================================
# OBJETIVOS
# ==========================================

def mostrar_objetivos():
    objetivos = core.consultar_objetivos()

    if not objetivos:
        return "Todavía no hay objetivos registrados."

    salida = []
    for i, objetivo in enumerate(objetivos, 1):
        salida.append(
            f"**{i}. {objetivo.get('nombre', 'Objetivo')}** "
            f"— {objetivo.get('estado', 'pendiente')}"
        )

    return "\n\n".join(salida)


def guardar_objetivo(nombre):
    resultado = core.crear_objetivo(nombre)
    return resultado, mostrar_objetivos()


# ==========================================
# TAREAS
# ==========================================

def mostrar_tareas():
    tareas = core.consultar_tareas()

    if not tareas:
        return "Todavía no hay tareas registradas."

    salida = []
    for tarea in tareas:
        salida.append(
            f"**#{tarea.get('id', '?')}** "
            f"{tarea.get('descripcion', '')} "
            f"— {tarea.get('estado', 'pendiente')}"
        )

    return "\n\n".join(salida)


def progreso_tareas():
    tareas = core.consultar_tareas()

    total = len(tareas)
    completadas = sum(
        1 for t in tareas
        if t.get("estado") == "completada"
    )

    return f"Tareas completadas: {completadas} de {total}"


def agregar_tarea(descripcion):
    resultado = core.crear_tarea(descripcion)

    return (
        resultado,
        mostrar_tareas(),
        progreso_tareas()
    )


# ==========================================
# CONOCIMIENTOS Y ACTUALIZACIONES
# ==========================================

def panel_conocimientos():
    memoria = core.cargar_memoria()
    conocimientos = memoria.get("conocimientos", [])

    if not conocimientos:
        return "El centro de conocimientos está preparado. Todavía no hay entradas registradas."

    return "\n\n".join(
        f"- {html.escape(str(item))}"
        for item in conocimientos
    )


def panel_versiones():
    return f"""
### ♾️ ATLAS

- Versión: {VERSION}
- Motor de IA: Gemini
- Memoria: Persistente mediante atlas_core
- Memoria automática: Activa
- Interfaz: Holográfica
- Estado: Experimental

Las futuras versiones incorporarán nuevas capacidades.
"""


# ==========================================
# CONSTRUCCIÓN DE LA INTERFAZ
# ==========================================

with gr.Blocks(
    title="ATLAS | Inteligencia en evolución",
    theme=gr.themes.Soft(primary_hue="blue"),
    css=CSS
) as atlas_web:

    gr.HTML(CABECERA)

    gr.Markdown("# ♾️ CENTRO DE CONTROL ATLAS")

    with gr.Tabs():

        # INICIO
        with gr.Tab("🏠 Inicio"):
            gr.Markdown("""
            ## Bienvenido a ATLAS

            - Motor de IA: Gemini
            - Memoria persistente: Activada
            - Memoria automática: Activada
            - Planificación: Disponible
            - Estado: Experimental
            """)

            estado = core.estado_atlas()

            gr.JSON(
                value=estado,
                label="Estado del sistema"
            )

        # CHAT
        with gr.Tab("💬 Chat"):
            chat = gr.Chatbot(
                height=450,
                label="ATLAS",
                type="messages"
            )

            entrada = gr.Textbox(
                placeholder="Escribe a ATLAS...",
                label="Mensaje"
            )

            enviar = gr.Button(
                "✦ Enviar a ATLAS",
                variant="primary"
            )

            enviar.click(
                responder_atlas_completo,
                inputs=[entrada, chat],
                outputs=[chat, entrada]
            )

            entrada.submit(
                responder_atlas_completo,
                inputs=[entrada, chat],
                outputs=[chat, entrada]
            )

        # MEMORIA
        with gr.Tab("🧠 Memoria"):
            nuevo_recuerdo = gr.Textbox(
                label="Guardar recuerdo"
            )

            guardar = gr.Button("＋ Guardar")
            confirmacion = gr.Markdown()

            recuerdos = gr.Markdown(
                mostrar_recuerdos()
            )

            guardar.click(
                guardar_y_actualizar,
                inputs=nuevo_recuerdo,
                outputs=[
                    confirmacion,
                    recuerdos,
                    nuevo_recuerdo
                ]
            )

            gr.Button("Actualizar memoria").click(
                mostrar_recuerdos,
                outputs=recuerdos
            )

        # OBJETIVOS
                # OBJETIVOS
        with gr.Tab("🎯 Objetivos"):
            nombre = gr.Textbox(
                label="Nuevo objetivo"
            )

            resultado_objetivo = gr.Markdown()

            lista_objetivos = gr.Markdown(
                mostrar_objetivos()
            )

            gr.Button("Guardar objetivo").click(
                guardar_objetivo,
                inputs=nombre,
                outputs=[
                    resultado_objetivo,
                    lista_objetivos
                ]
            )

            gr.Button("Actualizar objetivos").click(
                mostrar_objetivos,
                outputs=lista_objetivos
            )


        # TAREAS
        with gr.Tab("📝 Tareas"):
            nueva_tarea = gr.Textbox(
                label="Nueva tarea"
            )

            confirmacion_tarea = gr.Markdown()
            lista_tareas = gr.Markdown(mostrar_tareas())
            progreso = gr.Markdown(progreso_tareas())

            gr.Button("＋ Crear tarea").click(
                agregar_tarea,
                inputs=nueva_tarea,
                outputs=[
                    confirmacion_tarea,
                    lista_tareas,
                    progreso
                ]
            )

            gr.Button("Actualizar tareas").click(
                mostrar_tareas,
                outputs=lista_tareas
            )

        # CONOCIMIENTOS
        with gr.Tab("📚 Conocimientos"):
            conocimientos = gr.Markdown(
                panel_conocimientos()
            )

            gr.Button("Actualizar conocimientos").click(
                panel_conocimientos,
                outputs=conocimientos
            )

        # ACTUALIZACIONES
        with gr.Tab("🔄 Actualizaciones"):
            gr.Markdown(panel_versiones())

    gr.Markdown(
        "♾️ ATLAS | Inteligencia en evolución"
    )


# ==========================================
# INICIO DEL SERVIDOR
# ==========================================

if __name__ == "__main__":
    atlas_web.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", 7860))
    )
