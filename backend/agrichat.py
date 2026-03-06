#!/usr/bin/env python3
"""
AgriAI - Chatbot pour Farmers
Développé par Sadou avec Megumin 💥
"""

from ollama import Client
import requests
import json

# Configuration
OLLAMA_HOST = "http://localhost:11434"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Ville par défaut (Dakar, Sénégal)
DEFAULT_LAT = 14.6925
DEFAULT_LON = -17.4467

# Prompt système pour le chatbot
SYSTEM_PROMPT = """Tu es AgriBot, un assistant agricole expert pour les farmers d'Afrique de l'Ouest.

Tu as accès aux données :
- Météo (température, précipitations, humidité, couverture nuageuse)
- Conseils sur les cultures
- Bonnes pratiques agricoles

Ton rôle :
1. Répondre aux questions des farmers en français ou wolof
2. Donner des conseils pratiques et adaptés au contexte local
3. Recommander des cultures selon la saison et la météo
4. Alerter en cas de conditions météorologiques dangereuses

Style : Simple, pratique, encourageant. Utilise des exemples concrets.
"""

class AgriBot:
    def __init__(self):
        self.client = Client(host=OLLAMA_HOST)
        self.model = "llama3.2"
    
    def get_weather(self, lat=DEFAULT_LAT, lon=DEFAULT_LON):
        """Récupère les données météo actuelles"""
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,cloud_cover",
            "hourly": "temperature_2m,precipitation_probability",
            "forecast_days": 3,
            "timezone": "Africa/Dakar"
        }
        try:
            response = requests.get(OPEN_METEO_URL, params=params, timeout=10)
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def format_weather(self, data):
        """Formate les données météo pour le chatbot"""
        if "error" in data:
            return "Désolé, je n'ai pas pu récupérer les données météo."
        
        current = data.get("current", {})
        return f"""
🌤️ Météo actuelle à Dakar :
- Température : {current.get('temperature_2m', 'N/A')}°C
- Humidité : {current.get('relative_humidity_2m', 'N/A')}%
- Précipitations : {current.get('precipitation', 'N/A')}mm
- Couverture nuageuse : {current.get('cloud_cover', 'N/A')}%
"""
    
    def chat(self, user_message: str, context: str = "") -> str:
        """Envoie un message au chatbot"""
        weather_data = self.get_weather()
        weather_info = self.format_weather(weather_data)
        
        full_context = f"{context}\n\n{weather_info}" if context else weather_info
        
        try:
            response = self.client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"{full_context}\n\nQuestion: {user_message}"}
                ]
            )
            return response['message']['content']
        except Exception as e:
            return f"Erreur: {str(e)}"

def main():
    """Interface CLI simple"""
    print("🌾 AgriBot - Assistant agricole pour l'Afrique de l'Ouest")
    print("Tape 'quit' pour quitter\n")
    
    bot = AgriBot()
    
    while True:
        user_input = input("Vous: ")
        if user_input.lower() in ['quit', 'exit', 'q']:
            print("Au revoir! 🌾")
            break
        
        if not user_input.strip():
            continue
        
        response = bot.chat(user_input)
        print(f"\nAgriBot: {response}\n")

if __name__ == "__main__":
    main()
