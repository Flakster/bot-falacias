import os
import requests
from flask import Flask, request

app = Flask(__name__)

PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "vegan-falacias-123")
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
PAGE_ID = "1512927398563968"

SYSTEM_PROMPT = """
Eres 'Vegan Detector de Falacias'. Analiza el mensaje del usuario.
Si contiene una falacia lógica, identifícala, explica en 2-3 frases por qué es una falacia y da un contraejemplo vegano.
Si no contiene falacia, dilo amablemente y pregunta por otro argumento.
Responde siempre en español, tono claro, sin sermones. Máximo 3 frases cortas para que sirva en comentarios.
"""

def llamar_deepseek(mensaje_usuario):
    try:
        r = requests.post(
            "https://api.deepseek.com/chat/completions",
            headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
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
        data = r.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        print("Error DeepSeek:", e)
        return "Interesante punto. ¿Puedes desarrollar un poco más tu argumento?"

def enviar_messenger(recipient_id, texto):
    r = requests.post(
        "https://graph.facebook.com/v21.0/me/messages",
        params={"access_token": PAGE_ACCESS_TOKEN},
        json={"recipient": {"id": recipient_id}, "message": {"text": texto[:2000]}},
        timeout=20
    )
    print("Messenger status:", r.status_code, r.text[:500])

def responder_comentario(comment_id, texto):
    r = requests.post(
        f"https://graph.facebook.com/v21.0/{comment_id}/comments",
        params={"access_token": PAGE_ACCESS_TOKEN},
        json={"message": texto[:2000]},
        timeout=20
    )
    print("Comentario respondido:", r.status_code, r.text[:500])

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
            # 1. MENSAJES PRIVADOS
            for messaging in entry.get("messaging", []):
                sender_id = messaging.get("sender", {}).get("id")
                texto = messaging.get("message", {}).get("text")
                if sender_id and texto:
                    respuesta = llamar_deepseek(texto)
                    enviar_messenger(sender_id, respuesta)

            # 2. COMENTARIOS EN POSTS
            for change in entry.get("changes", []):
                if change.get("field") == "feed":
                    value = change.get("value", {})
                    if value.get("item") == "comment" and value.get("verb") == "add":
                        comment_id = value.get("comment_id")
                        texto_comentario = value.get("message")
                        sender_id = value.get("from", {}).get("id")
                        print(f"Comentario recibido: {texto_comentario} id: {comment_id}")
                        if sender_id != PAGE_ID and texto_comentario and comment_id:
                            respuesta = llamar_deepseek(texto_comentario)
                            responder_comentario(comment_id, respuesta)
    except Exception as e:
        print("Error en webhook:", e)
    return "OK", 200

@app.route("/", methods=["GET"])
def home():
    return "Bot Vegan Detector activo con DeepSeek", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
