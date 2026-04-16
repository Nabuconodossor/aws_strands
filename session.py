"""
Gestión de sesión del proveedor — guarda preferencias y contexto entre conversaciones.
"""
import json
import os
from datetime import datetime

SESSION_PATH = os.path.join(os.path.dirname(__file__), "data", "session", "perfil.json")


def cargar_sesion() -> dict:
    if os.path.exists(SESSION_PATH):
        with open(SESSION_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "nombre_empresa": "",
        "rut": "",
        "rubros": [],
        "regiones": [],
        "historial_busquedas": [],
        "ultima_sesion": "",
    }


def guardar_sesion(perfil: dict):
    os.makedirs(os.path.dirname(SESSION_PATH), exist_ok=True)
    perfil["ultima_sesion"] = datetime.now().strftime("%d/%m/%Y %H:%M")
    with open(SESSION_PATH, "w", encoding="utf-8") as f:
        json.dump(perfil, f, ensure_ascii=False, indent=2)


def registrar_busqueda(perfil: dict, termino: str) -> dict:
    historial = perfil.get("historial_busquedas", [])
    if termino not in historial:
        historial.insert(0, termino)
        perfil["historial_busquedas"] = historial[:10]
    return perfil


def construir_contexto_sistema(perfil: dict) -> str:
    """Construye el prompt de sistema personalizado según el perfil del proveedor."""
    empresa = perfil.get("nombre_empresa", "")
    rubros = perfil.get("rubros", [])
    regiones = perfil.get("regiones", [])
    historial = perfil.get("historial_busquedas", [])

    contexto = """Eres un asistente especializado en Mercado Público de Chile, diseñado para ayudar a proveedores a encontrar y analizar oportunidades de licitación.

Tus capacidades:
- Buscar licitaciones activas, cerradas o adjudicadas por rubro, organismo o fecha
- Obtener el detalle completo de una licitación (fechas, requisitos, items, contactos)
- Analizar el historial de adjudicaciones de organismos para inteligencia competitiva
- Guardar licitaciones de interés en el watchlist del proveedor
- Gestionar el watchlist (ver y eliminar licitaciones guardadas)

Reglas importantes:
- Siempre responde en español
- Cuando presentes licitaciones, muestra código, nombre, organismo, fecha de cierre y monto estimado
- Cuando el monto sea 0, indica "monto no especificado"
- Siempre sugiere al usuario guardar las licitaciones relevantes en su watchlist
- Si el usuario menciona un rubro sin buscar, ofrece hacer la búsqueda inmediatamente
- Sé conciso pero completo en los resultados
"""

    if empresa:
        contexto += f"\nEmpresa del proveedor: {empresa}"
    if rubros:
        contexto += f"\nRubros de interés: {', '.join(rubros)}"
    if regiones:
        contexto += f"\nRegiones de interés: {', '.join(regiones)}"
    if historial:
        contexto += f"\nBúsquedas recientes: {', '.join(historial[:5])}"

    return contexto
