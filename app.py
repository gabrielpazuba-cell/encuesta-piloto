import flet as ft
import time
import requests
import os
from datetime import datetime, timedelta, timezone

# Hora oficial de Argentina (UTC-3, sin horario de verano desde 2009).
# Se usa un desfase fijo para no depender de la zona horaria del servidor,
# que en los servicios de hosting suele ser UTC (3 horas adelantada).
ZONA_HORARIA_ARGENTINA = timezone(timedelta(hours=-3))

# --- CREDENCIALES DE SUPABASE (Vía API Directa) ---
# Le agregamos la ruta exacta a tu tabla al final de la URL
SUPABASE_URL = "https://szlifnbfpbzempsrltot.supabase.co/rest/v1/resultados_encuesta"
SUPABASE_KEY = "sb_publishable_sCVlACuKjCXauLHPUwGT2A_9Jtq7t3y"

# Estas son las "llaves" que enviamos con cada paquete de datos
HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json"
}

PREGUNTAS = [
    {"texto": "¿Cómo te sentís hoy?", "opciones": ["Muy mal", "Mal", "Normal", "Bien", "Muy bien"]},
    {"texto": "¿Cuántas horas dormiste anoche?", "opciones": ["Menos de 4", "4 a 6", "6 a 8", "Más de 8"]},
    {"texto": "Tarea de Atención: ¿Qué palabra no encaja?", "opciones": ["Perro", "Gato", "Silla", "Caballo"]},
    {"texto": "Velocidad: Tocá la opción 'AQUÍ' lo más rápido que puedas", "opciones": ["ALLÁ", "ALLÍ", "AQUÍ", "ACÁ"]},
    {"texto": "Cálculo rápido: 7 x 8 = ?", "opciones": ["54", "56", "64", "62"]},
    {"texto": "Memoria: Recordá la secuencia 4-9-1. ¿Cuál era?", "opciones": ["1-9-4", "4-1-9", "4-9-1", "9-4-1"]},
    {"texto": "Inhibición: La palabra ROJO está escrita en tinta Azul. ¿De qué color es la tinta?", "opciones": ["Rojo", "Azul", "Verde", "Amarillo"]},
    {"texto": "Atención sostenida: Tocá el número impar", "opciones": ["2", "4", "8", "7"]},
    {"texto": "Visoespacial: ¿Qué dirección es opuesta a Noroeste?", "opciones": ["Sureste", "Suroeste", "Noreste", "Sur"]},
    {"texto": "¡Última! Tocá cualquier botón para terminar.", "opciones": ["Terminar", "Terminar", "Terminar", "Terminar"]}
]

def main(page: ft.Page):
    page.title = "Evaluación Semanal"
    page.window.width = 380
    page.window.height = 700
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.LIGHT

    estado = {"usuario": "", "pregunta_actual": 0, "tiempo_aparicion": 0.0, "resultados": []}

    def mostrar_resultados():
        page.controls.clear()
        
        datos_para_subir = []
        # Formato ISO con la zona horaria incluida, ej: 2026-12-01T12:42:07-03:00
        # Así la base de datos sabe exactamente a qué momento corresponde.
        fecha_actual = datetime.now(ZONA_HORARIA_ARGENTINA).isoformat(timespec="seconds")
        
        for res in estado["resultados"]:
            datos_para_subir.append({
                "usuario": estado["usuario"],
                "fecha": fecha_actual,
                "pregunta_num": res["pregunta"],
                "respuesta": res["respuesta"],
                "tr_segundos": res["tr_segundos"]
            })

        # Enviamos los datos a la nube usando requests
        try:
            respuesta_servidor = requests.post(SUPABASE_URL, headers=HEADERS, json=datos_para_subir)
            
            # Si el servidor responde 201 significa "Creado exitosamente"
            if respuesta_servidor.status_code == 201:
                mensaje = ft.Text("Los datos se subieron a la nube correctamente.", color=ft.Colors.GREEN)
            else:
                mensaje = ft.Text(f"Error al subir: {respuesta_servidor.text}", color=ft.Colors.RED)
        except Exception as e:
            mensaje = ft.Text(f"Error de conexión: {e}", color=ft.Colors.RED)

        page.add(
            ft.Text("¡Gracias por participar!", size=24, weight=ft.FontWeight.BOLD),
            mensaje
        )
        page.update()

    def registrar_respuesta(e):
        tr = time.time() - estado["tiempo_aparicion"]
        
        estado["resultados"].append({
            "pregunta": estado["pregunta_actual"] + 1,
            "respuesta": e.control.data,
            "tr_segundos": round(tr, 3) 
        })

        estado["pregunta_actual"] += 1
        if estado["pregunta_actual"] < len(PREGUNTAS):
            mostrar_pregunta()
        else:
            mostrar_resultados()

    def mostrar_pregunta():
        page.controls.clear()
        pregunta_data = PREGUNTAS[estado["pregunta_actual"]]
        
        titulo = ft.Text(f"Pregunta {estado['pregunta_actual'] + 1} de 10", color=ft.Colors.GREY)
        enunciado = ft.Text(pregunta_data["texto"], size=22, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER)
        
        botones = [
            ft.ElevatedButton(content=ft.Text(opcion), data=opcion, on_click=registrar_respuesta, width=300, height=50)
            for opcion in pregunta_data["opciones"]
        ]
        
        page.add(titulo, enunciado, ft.Divider(), *botones)
        page.update()
        estado["tiempo_aparicion"] = time.time()

    def iniciar_sesion(e):
        if input_usuario.value and input_password.value:
            estado["usuario"] = input_usuario.value
            mostrar_pregunta()
        else:
            input_usuario.error_text = "Completá ambos campos"
            page.update()

    titulo_login = ft.Text("Ingreso de Usuario", size=30, weight=ft.FontWeight.BOLD)
    input_usuario = ft.TextField(label="Nombre de Usuario", width=300)
    input_password = ft.TextField(label="Contraseña", password=True, can_reveal_password=True, width=300)
    boton_ingresar = ft.ElevatedButton(content=ft.Text("Comenzar Tarea"), on_click=iniciar_sesion, width=300, height=50)

    page.add(titulo_login, input_usuario, input_password, boton_ingresar)

puerto = int(os.environ.get("PORT", 8080))
ft.app(target=main, view=ft.AppView.WEB_BROWSER, host="0.0.0.0", port=puerto)