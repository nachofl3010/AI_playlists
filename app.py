import streamlit as st
import os
import json
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from google import genai
from google.genai import types
from dotenv import load_dotenv
from PIL import Image # Importamos Pillow para manejar imagenes

# Configuración básica
st.set_page_config(page_title="Generador de Playlists AI", page_icon="🎵", layout="centered")
load_dotenv()

st.title("🤖 DJ Gemini: Texto o Foto a Spotify")
st.markdown("Sube una foto de un disco/lista o escribe lo que quieres escuchar.")

# --- BACKEND ---
def obtener_playlist_gemini(entrada, es_imagen=False):
    """Consulta a Gemini y limpia la respuesta para evitar errores de JSON."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        st.error("Falta la API Key.")
        return None

    client = genai.Client(api_key=api_key)
    
    instrucciones = """
    Actúa como un DJ experto.
    Tu tarea es generar una lista de canciones en formato JSON PURO.
    NO uses bloques de código Markdown (```json). Devuelve solo el texto crudo del JSON.
    
    Estructura obligatoria:
    { "playlist_name": "...", "description": "...", "songs": [ {"artist": "...", "track": "..."}, ... ] }
    
    Si es una IMAGEN: Extrae las canciones. Si no estás seguro del artista, déjalo vacío "".
    No inventes canciones que no lees claramente.
    """

    contenido = [instrucciones]
    
    if es_imagen:
        contenido.append("Esta es la imagen con la lista de canciones:")
        contenido.append(entrada)
    else:
        contenido.append(f"El usuario pide: {entrada}")

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=contenido,
            config=types.GenerateContentConfig(response_mime_type='application/json')
        )
        
        # --- PASO DE LIMPIEZA (LA SOLUCIÓN AL ERROR) ---
        texto_crudo = response.text
        
        # 1. Quitamos bloques de código si la IA los puso
        if "```json" in texto_crudo:
            texto_crudo = texto_crudo.replace("```json", "").replace("```", "")
        
        # 2. Quitamos espacios extra al principio/final
        texto_crudo = texto_crudo.strip()

        return json.loads(texto_crudo)

    except json.JSONDecodeError as e:
        # Esto te mostrará en pantalla QUÉ salió mal para que puedas verlo
        st.error(f"Error interpretando el JSON de Gemini: {e}")
        st.warning("Esto fue lo que respondió la IA (copia esto para depurar):")
        st.code(response.text) # Muestra el texto culpable
        return None
    except Exception as e:
        st.error(f"Error general con Gemini: {e}")
        return None
    
def guardar_en_spotify(playlist_json):
    """Recibe el JSON, busca las canciones y crea la playlist."""
    scope = "playlist-modify-public"
    
    try:
        # Autenticación
        sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
            scope=scope,
            client_id=os.getenv("SPOTIPY_CLIENT_ID"),
            client_secret=os.getenv("SPOTIPY_CLIENT_SECRET"),
            redirect_uri=os.getenv("SPOTIPY_REDIRECT_URI"),
            cache_path=".spotify_cache" # Guarda el token para no loguearse siempre
        ))
        
        user_id = sp.current_user()['id']
        track_uris = []
        not_found = []

        # Barra de progreso
        progress_bar = st.progress(0)
        total_songs = len(playlist_json['songs'])
        
        for i, song in enumerate(playlist_json['songs']):
            query = f"track:{song['track']} artist:{song['artist']}"
            result = sp.search(q=query, type='track', limit=1)
            
            try:
                uri = result['tracks']['items'][0]['uri']
                track_uris.append(uri)
            except (IndexError, KeyError):
                not_found.append(f"{song['track']} - {song['artist']}")
            
            # Actualizar barra
            progress_bar.progress((i + 1) / total_songs)

        if not track_uris:
            st.error("No se encontraron canciones válidas en Spotify.")
            return None, not_found

        # Crear Playlist
        playlist = sp.user_playlist_create(
            user=user_id,
            name=playlist_json['playlist_name'],
            public=True,
            description=playlist_json['description'] + " (Creada con IA)"
        )
        
        sp.playlist_add_items(playlist['id'], track_uris)
        return playlist['external_urls']['spotify'], not_found

    except Exception as e:
        st.error(f"Error conectando con Spotify: {e}")
        return None, None

# --- FRONTEND ---
tab1, tab2 = st.tabs(["📝 Escribir Idea", "📸 Subir Foto"])

datos_generados = None

with tab1:
    idea_texto = st.text_input("¿Qué quieres escuchar?", placeholder="Ej: Jazz para leer con lluvia")
    if st.button("Generar por Texto"):
        if idea_texto:
            with st.spinner("Creando..."):
                datos_generados = obtener_playlist_gemini(idea_texto, es_imagen=False)
                st.session_state['datos'] = datos_generados

with tab2:
    foto = st.file_uploader("Sube una foto de un álbum o lista", type=["jpg", "png", "jpeg"])
    if foto and st.button("Analizar Foto"):
        with st.spinner("Gemini está mirando tu foto..."):
            imagen_pil = Image.open(foto)
            datos_generados = obtener_playlist_gemini(imagen_pil, es_imagen=True)
            st.session_state['datos'] = datos_generados

# Mostrar resultados (Común para ambas tabs)
if 'datos' in st.session_state and st.session_state['datos']:
    data = st.session_state['datos']
    st.success(f"Playlist: {data['playlist_name']}")
    st.table(data['songs'])
    
    if st.button("🚀 Guardar en Spotify"):
        url, not_found = guardar_en_spotify(data)
        if url:
            st.balloons()
            st.markdown(f"### [Abrir en Spotify]({url})")
        if not_found:
            st.warning(f"No se encontraron en Spotify ({len(not_found)}):")
            for cancion in not_found:
                st.write(f"- {cancion}")