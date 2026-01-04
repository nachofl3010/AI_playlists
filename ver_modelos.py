from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("❌ Error: No se encontró la API Key.")
else:
    try:
        client = genai.Client(api_key=api_key)
        print("✅ Conectado. Listando modelos disponibles:\n")
        
        # Iteramos simple, sin filtros complejos
        for model in client.models.list():
            print(f"- {model.name}")
                
    except Exception as e:
        print(f"❌ Error crítico: {e}")