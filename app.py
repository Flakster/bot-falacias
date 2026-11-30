import os
import requests
from flask import Flask, request

app = Flask(__name__)

PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "vegan-falacias-123")
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")

SYSTEM_PROMPT = """
Eres 'Vegan Detector de Falacias'. Analiza el mensaje del usuario.
Si contiene una falacia lógica, identifícala, explica en 2-3 frases por qué es una falacia y da un contraejemplo vegano.
Si no contiene falacia, dilo amablemente y pregunta por otro argumento.
Responde siempre en español, tono claro, sin sermones.
"""

def llamar_deepseek(mensaje_usuario):
    try:
        r = requests.post(
            "https://api.deepseek.com/chat/completions",
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": mensaje_usuario}
                ],
                "temperature": 0.7
            },
            timeout=30
        )
        print("DeepSeek status:", r.status_code)
        print("DeepSeek respuesta:", r.text[:500])
        data = r.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        print("Error DeepSeek:", e)
        return "Lo recibí, pero tuve un problema para analizarlo. ¿Me lo puedes repetir?"

def enviar_messenger(recipient_id, texto):
    try:
        r = requests.post(
            "https://graph.facebook.com/v21.0/me/messages",
            params={"access_token": PAGE_ACCESS_TOKEN},
            json={
                "recipient": {"id": recipient_id},
                "message": {"text": texto[:2000]}
            },
            timeout=20
        )
        print("Messenger status:", r.status_code)
        print("Messenger respuesta:", r.text[:500])
    except Exception as e:
        print("Error enviando a Messenger:", e)

@app.route("/webhook", methods=["GET"])
def verify():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "Token invalido", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    print("Evento recibido:", data)
    try:
        for entry in data.get("entry", []):
            for messaging in entry.get("messaging", []):
                sender_id = messaging.get("sender", {}).get("id")
                message = messaging.get("message", {})
                texto = message.get("text")
                if sender_id and texto:
                    respuesta = llamar_deepseek(texto)
                    enviar_messenger(sender_id, respuesta)
    except Exception as e:
        print("Error en webhook:", e)
    return "OK", 200

@app.route("/", methods=["GET"])
def home():
    return "Bot Vegan Detector activo con DeepSeek", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
