import os
import requests
from flask import Flask, request

app = Flask(__name__)

PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "vegan-falacias-123")
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
PAGE_ID = "1512927398563968"

SYSTEM_PROMPT = os.environ.get("SYSTEM_PROMPT")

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

cache_posts = {}

def obtener_texto_publicacion(post_id):
    if post_id in cache_posts:
        return cache_posts[post_id]
    try:
        r = requests.get(
            f"https://graph.facebook.com/v21.0/{post_id}",
            params={"fields": "message", "access_token": PAGE_ACCESS_TOKEN},
            timeout=20
        )
        print("Graph post status:", r.status_code, r.text[:500])
        texto = r.json().get("message", "")
    except Exception as e:
        print("Error obteniendo post:", e)
        texto = ""
    if texto:
        cache_posts[post_id] = texto
    print("Texto publicación:", texto[:200])
    return texto

def comentario_tiene_foto(comment_id):
    try:
        r = requests.get(
            f"https://graph.facebook.com/v21.0/{comment_id}",
            params={"fields": "message,attachment", "access_token": PAGE_ACCESS_TOKEN},
            timeout=20
        )
        data = r.json()
        return "attachment" in data, data.get("message", "")
    except Exception as e:
        print("Error revisando foto:", e)
        return False, ""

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
                        post_id = value.get("post_id")
                        parent_id = value.get("parent_id")
                        texto_comentario = value.get("message") or ""
                        sender_id = value.get("from", {}).get("id")
                        print(f"Comentario recibido: {texto_comentario} id: {comment_id} post: {post_id} parent: {parent_id}")

                        if sender_id == PAGE_ID or not comment_id:
                            continue

                        # Solo comentarios principales, respuesta a la publicación
                        # Si parent_id existe y es distinto al post, es respuesta a otra persona
                        if parent_id and parent_id != post_id:
                            print("Es respuesta a otro comentario, se ignora por ahora")
                            continue

                        # Caso foto / imagen
                        tiene_foto, mensaje_real = comentario_tiene_foto(comment_id)
                        if tiene_foto:
                            responder_comentario(comment_id, "Solo analizo argumentos escritos. Si en esa imagen hay un argumento, escríbelo como texto y te digo si contiene falacias.")
                            continue

                        if not texto_comentario.strip():
                            continue

                        # Caso normal: ahora sí con contexto de la publicación
                        texto_post = obtener_texto_publicacion(post_id) if post_id else ""

                        prompt_usuario = f"Publicación original:\n{texto_post}\n\nComentario a analizar:\n{texto_comentario}"
                        respuesta = llamar_deepseek(prompt_usuario)

                        if respuesta.strip() == "NO_REPLY":
                            print("DeepSeek dijo NO_REPLY, no se responde")
                            continue

                        responder_comentario(comment_id, respuesta)    
    except Exception as e:
        print("Error en webhook:", e)
    return "OK", 200

@app.route("/", methods=["GET"])
def home():
    return "Bot Vegan Detector activo con DeepSeek", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
