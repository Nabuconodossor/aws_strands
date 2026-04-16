"""
Herramientas para guardar y gestionar el watchlist de licitaciones del proveedor.
"""
import json
import os
from datetime import datetime
from strands import tool

WATCHLIST_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "watchlist", "watchlist.json")


def _load_watchlist() -> dict:
    if os.path.exists(WATCHLIST_PATH):
        with open(WATCHLIST_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"licitaciones": []}


def _save_watchlist(data: dict):
    os.makedirs(os.path.dirname(WATCHLIST_PATH), exist_ok=True)
    with open(WATCHLIST_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@tool
def guardar_licitacion(
    codigo: str,
    nombre: str,
    organismo: str,
    fecha_cierre: str,
    notas: str = ""
) -> str:
    """
    Guarda una licitación en el watchlist personal del proveedor para seguimiento.

    Args:
        codigo: Código de la licitación. Ejemplo: "1234-56-LE26"
        nombre: Nombre de la licitación
        organismo: Nombre del organismo comprador
        fecha_cierre: Fecha de cierre de la licitación
        notas: Notas personales sobre esta licitación (opcional)

    Returns:
        Confirmación de guardado
    """
    watchlist = _load_watchlist()

    codigos_existentes = [l["codigo"] for l in watchlist["licitaciones"]]
    if codigo in codigos_existentes:
        return f"La licitación {codigo} ya está en tu watchlist."

    watchlist["licitaciones"].append({
        "codigo": codigo,
        "nombre": nombre,
        "organismo": organismo,
        "fecha_cierre": fecha_cierre,
        "notas": notas,
        "guardada_el": datetime.now().strftime("%d/%m/%Y %H:%M"),
    })

    _save_watchlist(watchlist)
    return f"Licitación {codigo} guardada en tu watchlist."


@tool
def ver_watchlist() -> str:
    """
    Muestra todas las licitaciones guardadas en el watchlist del proveedor.

    Returns:
        Lista de licitaciones en seguimiento
    """
    watchlist = _load_watchlist()
    licitaciones = watchlist.get("licitaciones", [])

    if not licitaciones:
        return "Tu watchlist está vacío. Usa 'guardar_licitacion' para agregar licitaciones de interés."

    return json.dumps({
        "total": len(licitaciones),
        "licitaciones": licitaciones
    }, ensure_ascii=False, indent=2)


@tool
def eliminar_de_watchlist(codigo: str) -> str:
    """
    Elimina una licitación del watchlist.

    Args:
        codigo: Código de la licitación a eliminar

    Returns:
        Confirmación de eliminación
    """
    watchlist = _load_watchlist()
    originales = len(watchlist["licitaciones"])
    watchlist["licitaciones"] = [
        l for l in watchlist["licitaciones"] if l["codigo"] != codigo
    ]

    if len(watchlist["licitaciones"]) == originales:
        return f"La licitación {codigo} no está en tu watchlist."

    _save_watchlist(watchlist)
    return f"Licitación {codigo} eliminada del watchlist."
