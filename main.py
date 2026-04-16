"""
Agente Proveedor Mercado Público — Nerdearla Chile 2026
Construido con Strands Agents + Claude + API Mercado Público + MCP Filesystem
"""
import os
import sys
from dotenv import load_dotenv
from strands import Agent
from strands.models.anthropic import AnthropicModel
from strands.tools.mcp import MCPClient
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client

from tools import (
    buscar_licitaciones,
    obtener_detalle_licitacion,
    buscar_adjudicaciones_organismo,
    guardar_licitacion,
    ver_watchlist,
    eliminar_de_watchlist,
)
from session import cargar_sesion, guardar_sesion, registrar_busqueda, construir_contexto_sistema

load_dotenv()

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def configurar_perfil(perfil: dict) -> dict:
    """Primera vez: solicita datos básicos del proveedor."""
    if perfil.get("nombre_empresa"):
        return perfil

    print("\n" + "="*60)
    print("  CONFIGURACIÓN INICIAL — PERFIL PROVEEDOR")
    print("="*60)
    print("(Puedes presionar Enter para omitir cualquier campo)\n")

    nombre = input("Nombre de tu empresa: ").strip()
    if nombre:
        perfil["nombre_empresa"] = nombre

    rut = input("RUT empresa (sin puntos, con guión): ").strip()
    if rut:
        perfil["rut"] = rut

    rubros = input("Rubros de interés (separados por coma). Ej: servicios TI, consultoría: ").strip()
    if rubros:
        perfil["rubros"] = [r.strip() for r in rubros.split(",")]

    regiones = input("Regiones de interés (ej: Metropolitana, Valparaíso) o Enter para todas: ").strip()
    if regiones:
        perfil["regiones"] = [r.strip() for r in regiones.split(",")]

    guardar_sesion(perfil)
    print("\nPerfil guardado. Puedes actualizarlo cuando quieras.\n")
    return perfil


def main():
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key or api_key == "tu_api_key_aqui":
        print("ERROR: Configura ANTHROPIC_API_KEY en el archivo .env")
        sys.exit(1)

    ticket = os.getenv("MERCADO_PUBLICO_TICKET")
    if not ticket or ticket == "tu_ticket_aqui":
        print("ERROR: Configura MERCADO_PUBLICO_TICKET en el archivo .env")
        sys.exit(1)

    perfil = cargar_sesion()
    perfil = configurar_perfil(perfil)

    model = AnthropicModel(
        model_id="claude-sonnet-4-6",
        max_tokens=4096,
    )

    system_prompt = construir_contexto_sistema(perfil)

    custom_tools = [
        buscar_licitaciones,
        obtener_detalle_licitacion,
        buscar_adjudicaciones_organismo,
        guardar_licitacion,
        ver_watchlist,
        eliminar_de_watchlist,
    ]

    empresa = perfil.get("nombre_empresa", "Proveedor")

    # MCP Filesystem: expone la carpeta data/ para que Claude pueda
    # leer y escribir archivos de sesión y watchlist directamente
    mcp_client = MCPClient(lambda: stdio_client(
        StdioServerParameters(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-filesystem", DATA_DIR],
        )
    ))

    print("\n" + "="*60)
    print(f"  AGENTE MERCADO PÚBLICO — {empresa.upper()}")
    print("="*60)
    if perfil.get("rubros"):
        print(f"  Rubros: {', '.join(perfil['rubros'])}")
    if perfil.get("regiones"):
        print(f"  Regiones: {', '.join(perfil['regiones'])}")
    print("\n  Comandos útiles:")
    print("  - 'busca licitaciones de [rubro]'")
    print("  - 'detalle de la licitación [código]'")
    print("  - 'muestra mi watchlist'")
    print("  - 'quién gana licitaciones de [organismo]'")
    print("  - 'salir' para terminar")
    print("="*60 + "\n")

    with mcp_client:
        mcp_tools = mcp_client.list_tools_sync()
        all_tools = custom_tools + mcp_tools

        agent = Agent(
            model=model,
            system_prompt=system_prompt,
            tools=all_tools,
        )

        while True:
            try:
                user_input = input("Tú: ").strip()
            except (KeyboardInterrupt, EOFError):
                print("\n\nHasta luego!")
                guardar_sesion(perfil)
                break

            if not user_input:
                continue

            if user_input.lower() in ("salir", "exit", "quit", "q"):
                print("Hasta luego!")
                guardar_sesion(perfil)
                break

            perfil = registrar_busqueda(perfil, user_input)
            guardar_sesion(perfil)

            print("\nAgente: ", end="", flush=True)
            try:
                response = agent(user_input)
                print(str(response))
            except Exception as e:
                print(f"Error: {e}")

            print()


if __name__ == "__main__":
    main()
