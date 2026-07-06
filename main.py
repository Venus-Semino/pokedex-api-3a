from fastapi import FastAPI, HTTPException, status, Header
from pydantic import BaseModel
from typing import List, Optional
import json
import os
import requests
import random

app = FastAPI(title="PokéDex API hecha por Venus")
ARCHIVO_DB = "pokedex.json"

# Definimos la contraseña secreta
CLAVE_SECRETA = "hello_kidows"

# --- FUNCIONES DE PERSISTENCIA ---
# Función 1: Leer el archivo JSON del disco duro y cargarlo a la RAM
def cargar_pokedex() -> dict:
    """Devuelve la PokéDex completa en un diccionario de Python"""
    if not os.path.exists(ARCHIVO_DB):
        return {}
    with open(ARCHIVO_DB, "r", encoding="utf-8") as f:
        datos_texto = json.load(f)
        # Conversión de seguridad: JSON convierte los IDs a str, los regresamos a int
        return {int(k): v for k, v in datos_texto.items()}

# Función 2: Tomar los cambios de la RAM y guardarlos en el JSON del disco duro
def guardar_pokedex(pokedex_actualizada: dict):
    """Almacena el diccionario de Python en un archivo plano JSON"""
    with open(ARCHIVO_DB, "w", encoding="utf-8") as f:
        json.dump(pokedex_actualizada, f, ensure_ascii=False, indent=4)

# --- MODELOS ---
class Pokemon(BaseModel):
    id: int
    nombre: str
    tipo: List[str]
    nivel: int
    habilidad: str
    movimientos: List[str]
    ataque: int
    defensa: int

class PokemonParcial(BaseModel):
    nombre: str | None = None
    tipo: List[str] | None = None
    nivel: int | None = None
    habilidad: str | None = None
    movimientos: List[str] | None = None
    ataque: int | None = None
    defensa: int | None = None

# --- ENDPOINTS ---

@app.get("/")
def leer_raiz():
    return {"mensaje": ">> Bienvenido a la más completa Pokedex dirigida por Venus <<"}

# Endpoint para catálogo paginado
@app.get("/pokemons/catalogo")
def obtener_catalogo(page: int = 1, size: int = 3):
    # Validación de entradas: Si el usuario envía valores ilógicos, detener antes de calcular
    if page <= 0 or size <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="¡El valor recibido no es válido! Debe ingresar valores mayores a 0"
        )
    # Cálculo matemático para transformar page y size en índices
    start = (page - 1) * size
    end = start + size

    pokedex_real = cargar_pokedex()
    pokedex_en_lista = list(pokedex_real.items())

    # Aplicar el slicing y volvemos a empaquetar como diccionario
    resultados_paginados = dict(pokedex_en_lista[start:end])

    # Devolvemos los metadatos y la información final
    return { #metadatos
        "pagina_actual": page,
        "tamano_pagina": size,
        "resultado": resultados_paginados
    }

@app.get("/pokemons/{pokemon_id}")
def obtener_por_id(pokemon_id: int):
    #1 Cargar los datos reales del disco duro a la ram
    pokedex_local = cargar_pokedex()

    if pokemon_id not in pokedex_local:
        raise HTTPException(status_code=404, detail=f"¡El Pokémon con el ID# {pokemon_id} no existe en la región!")
    return pokedex_local[pokemon_id]

# Endpoint para REGISTRAR un nuevo Pokémon
@app.post("/pokemons", status_code=status.HTTP_201_CREATED)
def registrar_nuevo_pokemon(nuevo_pokemon: Pokemon, x_api_key: Optional[str] = Header(None)):
    # 1. Validar seguridad
    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso denegado para registrar nuevo Pokémon"
        )
    # 2. Cargamos la data actual del archivo
    pokedex_local = cargar_pokedex()

    # 3. Validamos que el nuevo_id no exista
    if nuevo_pokemon.id in pokedex_local:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"¡Ya existe un Pokémon con el ID #{nuevo_pokemon.id}! Se trata de {pokedex_local[nuevo_pokemon.id]['nombre']}"
        )

    # 4. Insertamos el nuevo registro y guardamos en el disco duro
    pokedex_local[nuevo_pokemon.id] = nuevo_pokemon.model_dump(exclude={"id"})
    guardar_pokedex(pokedex_local)

    return {
        "Mensaje": f"¡Ya está! {nuevo_pokemon.nombre} registrado con el ID# {nuevo_pokemon.id}!",
        "Datos": pokedex_local[nuevo_pokemon.id]
    }

# Endpoint para actualizar un Pokémon por COMPLETO
@app.put("/pokemons/{pokemon_id}")
def actualizar_pokemon_completo(pokemon_id: int, pokemon_actualizado: Pokemon, x_api_key: Optional[str] = Header(None)):
    # 1. Validar seguridad
    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso denegado para actualizar Pokémon"
        )

    pokedex_local = cargar_pokedex()
    if pokemon_id not in pokedex_local:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No existe ningún Pokémon con el ID# {pokemon_id}!")

    pokedex_local[pokemon_id] = pokemon_actualizado.model_dump(exclude={"id"})
    guardar_pokedex(pokedex_local)
    return {"mensaje": "Reemplazo total exitoso", "Datos": pokedex_local[pokemon_id]}

# Endpoint para actualizar un Pokémon PARCIALMENTE
@app.patch("/pokemons/{pokemon_id}")
def actualizar_pokemon_parcial(pokemon_id: int, pokemon_parcial: PokemonParcial, x_api_key: Optional[str] = Header(None)):
    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso denegado para actualizar Pokémon"
        )
    pokedex_local = cargar_pokedex()
    if pokemon_id not in pokedex_local:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe ningún Pokémon con el ID# {pokemon_id}!"
        )
    # Extraer únicamente los datos a actualizar (exclude_unset=True para ignorar campos vacíos)
    datos_a_actualizar = pokemon_parcial.model_dump(exclude_unset=True)

    for llave, valor in datos_a_actualizar.items():
        pokedex_local[pokemon_id][llave] = valor

    guardar_pokedex(pokedex_local)
    return {"mensaje": "Actualización parcial completada", "Datos": pokedex_local[pokemon_id]}

# Endpoint para LIBERAR (eliminar) un Pokémon
@app.delete("/pokemons/{pokemon_id}")
def liberar_pokemon(pokemon_id: int, x_api_key: Optional[str] = Header(None)):

    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Acceso denegado para liberar pokemon"
        )
    pokedex_local = cargar_pokedex()

    # 1. Regla de negocio: Prohibir liberar a los iniciales
    if pokemon_id in [1, 4, 7]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"¡No es posible! No puedes liberar a los Pokémon iniciales."
        )

    # 2. Validar si el Pokémon existe
    if pokemon_id not in pokedex_local:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe ningún Pokémon con el ID# {pokemon_id}!"
        )

    # 3. Extraer, borrar y guardar cambios
    pokemon_liberado = pokedex_local.pop(pokemon_id)
    guardar_pokedex(pokedex_local)

    return {"Mensaje": f"¡Adiós {pokemon_liberado['nombre']}! Pokémon liberado exitosamente"}

# ENDPOINT PAR AEXTRAER INFORMACIÓN DE INTERNET
@app.get("/investigar/{nombre}", response_model=Pokemon)
def investigar_pokemon_externo(nombre: str):
    #1. armar la URL apuntando al servidor externo (PokéAPI)
    url_externa = f"https://pokeapi.co/api/v2/pokemon/{nombre.lower()}"
    #2. nuestro servidor ace una llamada GET hacia internet
    respuesta = requests.get(url_externa)
    #3. verificar si el servidor externo nos devolivión un 404
    if respuesta.status_code != status.HTTP_200_OK:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No hay información de {nombre.capitalize()} en la PokéAPI externa"
        )

    #4. convertimos la respuesta cruda (raw) de internet a un diccionario de Python
    datos=respuesta.json()

    #5. trasformación: extraemos sómo lo que queremos del JSON gigante
    resumen= {
        "id": datos["id"],
        "nombre": datos["name"],
        "nivel": random.randint(1,100),
        "tipo": [t["type"]["name"] for t in datos["types"]],
        "habilidad": datos["abilities"][0]["ability"]["name"],
        "movimientos": [m["move"]["name"] for m in datos["moves"][:4]],
        "ataque": datos["stats"][1]["base_stat"],
        "defensa": datos["stats"][2]["base_stat"]
    }
    return resumen
