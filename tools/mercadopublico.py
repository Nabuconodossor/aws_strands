"""
Herramientas para consultar la API de Mercado Público de Chile.
URL base correcta: https://api.mercadopublico.cl/servicios/v1/publico/
"""
import os
import json
import requests
from datetime import datetime, timedelta
from strands import tool

BASE_URL = "https://api.mercadopublico.cl/servicios/v1/publico"


def _get_ticket() -> str:
    ticket = os.getenv("MERCADO_PUBLICO_TICKET")
    if not ticket:
        raise ValueError("MERCADO_PUBLICO_TICKET no configurado en .env")
    return ticket


@tool
def buscar_licitaciones(
    busqueda: str = "",
    estado: str = "activas",
    fecha: str = "",
    codigo_organismo: str = "",
) -> str:
    """
    Busca licitaciones en Mercado Público de Chile.

    Args:
        busqueda: Texto libre para buscar (rubro, producto, servicio). Ejemplo: "servicios TI", "aseo", "consultoria"
        estado: Estado de la licitación. Valores: "activas", "cerradas", "todas", "adjudicadas". Por defecto "activas"
        fecha: Fecha de búsqueda en formato DD/MM/AAAA. Si se omite, usa la fecha actual
        codigo_organismo: Código numérico del organismo comprador. Vacío para todos

    Returns:
        JSON con lista de licitaciones encontradas
    """
    ticket = _get_ticket()

    if not fecha:
        fecha_fmt = datetime.now().strftime("%d%m%Y")
    else:
        fecha_fmt = fecha.replace("/", "")

    params = {
        "ticket": ticket,
        "estado": estado,
        "fecha": fecha_fmt,
    }

    if codigo_organismo:
        params["CodigoOrganismo"] = codigo_organismo

    try:
        response = requests.get(f"{BASE_URL}/licitaciones.json", params=params, timeout=15)
        response.raise_for_status()
        data = json.loads(response.content.decode("latin-1"))

        licitaciones = data.get("Listado", [])
        total = data.get("Cantidad", 0)

        # Filtrar localmente por texto de búsqueda
        if busqueda:
            termino = busqueda.lower()
            filtradas = [
                l for l in licitaciones
                if termino in l.get("Nombre", "").lower()
                or termino in l.get("NombreOrganismo", "").lower()
            ]
            licitaciones = filtradas if filtradas else licitaciones

        if not licitaciones:
            return json.dumps({
                "mensaje": f"No se encontraron licitaciones para '{busqueda}' con estado '{estado}'",
                "total": 0,
                "licitaciones": []
            }, ensure_ascii=False)

        resultado = []
        for lic in licitaciones[:20]:
            resultado.append({
                "codigo": lic.get("CodigoExterno", ""),
                "nombre": lic.get("Nombre", ""),
                "organismo": lic.get("NombreOrganismo", ""),
                "region": lic.get("NombreRegion", ""),
                "estado": lic.get("CodigoEstado", ""),
                "fecha_cierre": lic.get("FechaCierre", ""),
                "monto_estimado": lic.get("MontoEstimado", 0),
                "tipo": lic.get("Tipo", ""),
            })

        return json.dumps({
            "total_encontradas": total,
            "mostrando": len(resultado),
            "licitaciones": resultado
        }, ensure_ascii=False, indent=2)

    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Error al consultar API: {str(e)}"}, ensure_ascii=False)


@tool
def obtener_detalle_licitacion(codigo: str) -> str:
    """
    Obtiene el detalle completo de una licitación específica de Mercado Público.

    Args:
        codigo: Código de la licitación. Ejemplo: "1234-56-LE26"

    Returns:
        JSON con todos los detalles de la licitación incluyendo fechas, requisitos, items y contacto
    """
    ticket = _get_ticket()

    try:
        response = requests.get(
            f"{BASE_URL}/licitaciones.json",
            params={"ticket": ticket, "codigo": codigo},
            timeout=15
        )
        response.raise_for_status()
        data = json.loads(response.content.decode("latin-1"))

        licitaciones = data.get("Listado", [])
        lic = licitaciones[0] if licitaciones else {}

        if not lic:
            return json.dumps({"error": f"Licitación {codigo} no encontrada"}, ensure_ascii=False)

        detalle = {
            "codigo": lic.get("CodigoExterno", ""),
            "nombre": lic.get("Nombre", ""),
            "descripcion": lic.get("Descripcion", ""),
            "organismo": {
                "nombre": lic.get("NombreOrganismo", ""),
                "rut": lic.get("RutOrganismo", ""),
                "region": lic.get("NombreRegion", ""),
                "comuna": lic.get("NombreComuna", ""),
            },
            "estado": lic.get("CodigoEstado", ""),
            "tipo": lic.get("Tipo", ""),
            "fechas": {
                "publicacion": lic.get("FechaPublicacion", ""),
                "cierre": lic.get("FechaCierre", ""),
                "acto_apertura_tecnica": lic.get("FechaActoAperturaTecnica", ""),
                "acto_apertura_economica": lic.get("FechaActoAperturaEconomica", ""),
                "adjudicacion_estimada": lic.get("FechaEstimadaAdjudicacion", ""),
            },
            "monto_estimado": lic.get("MontoEstimado", 0),
            "moneda": lic.get("Moneda", "CLP"),
            "tiempo_evaluacion_dias": lic.get("TiempoEvaluacionDias", ""),
            "contacto": {
                "nombre": lic.get("NombreResponsableContrato", ""),
                "email": lic.get("EmailResponsableContrato", ""),
                "fono": lic.get("FonoResponsableContrato", ""),
            },
            "items": [
                {
                    "correlativo": item.get("Correlativo", ""),
                    "nombre": item.get("NombreEspanol", ""),
                    "descripcion": item.get("Descripcion", ""),
                    "cantidad": item.get("Cantidad", 0),
                    "unidad": item.get("UnidadMedida", ""),
                }
                for item in lic.get("Items", {}).get("Listado", [])[:10]
            ],
        }

        return json.dumps(detalle, ensure_ascii=False, indent=2)

    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Error al consultar API: {str(e)}"}, ensure_ascii=False)


@tool
def buscar_adjudicaciones_organismo(nombre_organismo: str, limite: int = 10) -> str:
    """
    Busca licitaciones adjudicadas de un organismo para analizar patrones históricos.
    Útil para saber qué proveedores suelen ganar y a qué precios.

    Args:
        nombre_organismo: Nombre parcial o completo del organismo comprador. Ejemplo: "municipalidad", "ministerio salud"
        limite: Número máximo de resultados (default 10, máximo 20)

    Returns:
        JSON con licitaciones adjudicadas del organismo
    """
    ticket = _get_ticket()
    limite = min(limite, 20)

    fecha_fmt = datetime.now().strftime("%d%m%Y")

    params = {
        "ticket": ticket,
        "estado": "adjudicadas",
        "fecha": fecha_fmt,
    }

    try:
        response = requests.get(f"{BASE_URL}/licitaciones.json", params=params, timeout=15)
        response.raise_for_status()
        data = json.loads(response.content.decode("latin-1"))

        licitaciones = data.get("Listado", [])

        # Filtrar localmente por nombre de organismo
        if nombre_organismo:
            termino = nombre_organismo.lower()
            filtradas = [
                l for l in licitaciones
                if termino in l.get("NombreOrganismo", "").lower()
                or termino in l.get("Nombre", "").lower()
            ]
            licitaciones = filtradas if filtradas else licitaciones

        licitaciones = licitaciones[:limite]

        if not licitaciones:
            return json.dumps({
                "mensaje": f"No se encontraron adjudicaciones para '{nombre_organismo}'",
                "licitaciones": []
            }, ensure_ascii=False)

        resultado = []
        for lic in licitaciones:
            resultado.append({
                "codigo": lic.get("CodigoExterno", ""),
                "nombre": lic.get("Nombre", ""),
                "organismo": lic.get("NombreOrganismo", ""),
                "monto_estimado": lic.get("MontoEstimado", 0),
                "fecha_cierre": lic.get("FechaCierre", ""),
                "tipo": lic.get("Tipo", ""),
            })

        return json.dumps({
            "organismo_buscado": nombre_organismo,
            "total_encontradas": len(resultado),
            "licitaciones_adjudicadas": resultado
        }, ensure_ascii=False, indent=2)

    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Error al consultar API: {str(e)}"}, ensure_ascii=False)
