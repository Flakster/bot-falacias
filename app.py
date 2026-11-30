
import os, json, re, requests
from flask import Flask, request, jsonify

app = Flask(__name__)

PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "falacias123")
GRAPH_URL = "https://graph.facebook.com/v21.0"

# --- Detector simple de falacias (puedes mejorarlo luego con IA) ---
FALACIAS = [
    {
        "claves": ["todos los veganos", "todos son", "siempre", "todos los que"],
        "nombre": "Generalización apresurada",
        "respuesta": "Hola, gracias por tu comentario. Veo una generalización apresurada: pasar de algunos casos a 'todos' no prueba que sea así para todos. ¿Podrías compartir un ejemplo concreto? 🌱"
    },
    {
        "claves": [" Hitler", "nazi", "comparado con hitler"],
        "nombre": "Reductio ad Hitlerum",
        "respuesta": "Hola, comparar un argumento con Hitler / nazis no lo refuta. Eso es una falacia de asociación. ¿Podemos volver al argumento en sí y revisarlo con datos? 🌱"
    },
    {
        "claves": ["si no comes carne", "vas a morir", "te vas a enfermar", "deficiencia"],
        "nombre": "Apelación al miedo",
        "respuesta": "Hola, entiendo la preocupación. Apelar al miedo no demuestra que el argumento sea falso o verdadero. La nutrición vegana bien planificada está respaldada por las principales asociaciones de dietética. ¿Quieres que compartamos fuentes? 🌱"
    },
    {
        "claves": ["las plantas sienten", "plantas también sufren"],
        "nombre": "Falsa equivalencia",
        "respuesta": "Hola, gracias por comentar. Las plantas no tienen sistema nervioso central ni cerebro como los animales, por lo que no hay evidencia de que sufran de la misma forma. Compararlos directamente es una falsa equivalencia. 🌱"
    },
    {
        "claves": ["nuestros ancestros", "siempre hemos comido", "es natural", "es normal"],
        "nombre": "Apelación a la naturaleza / tradición",
        "respuesta": "Hola, que algo se haya hecho siempre o parezca 'natural' no lo hace automáticamente correcto o necesario. Lo importante es si hay razones éticas y evidencia actual que lo respalden. 🌱"
    },
    {
        "claves": ["tu también", "y tú", "vos también", "hipócrita"],
        "nombre": "Tu quoque (tú también)",
        "respuesta": "Hola, señalar un error de quien argumenta no refuta el argumento en sí. Eso es una falacia 'tú también'. ¿Podemos enfocarnos en el argumento, no en la persona? 🌱"
    },
]

def detectar_falacia(texto):
    t = texto.lower()
    for f in FALACIAS:
        for clave in f["claves"]:
            if clave.strip().lower() in t:
                return f
    return None

def responder_comentario(comment_id, mensaje):
    url = f"{GRAPH_URL}/{comment_id}/comments"
    payload = {"message": mensaje, "access_token": PAGE_ACCESS_TOKEN}
    r = requests.post(url, data=payload, timeout=15)
    print("Respuesta a", comment_id, r.status_code, r.text)
    return r

@app.route("/", methods=["GET"])
def home():
    return "Bot Vegan Detector de Falacias funcionando ✅", 200

@app.route("/webhook", methods=["GET"])
def verificar():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("Webhook verificado")
        return challenge, 200
    return "Token de verificación incorrecto", 403

@app.route("/webhook", methods=["POST"])
def recibir():
    data = request.get_json()
    print("Evento recibido:", json.dumps(data, ensure_ascii=False)[:2000])
    try:
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                if change.get("field") != "feed":
                    continue
                value = change.get("value", {})
                if value.get("item") != "comment":
                    continue
                # Evitar responder a nuestros propios comentarios
                if value.get("from", {}).get("id") == entry.get("id"):
                    continue
                texto = value.get("message", "") or ""
                comment_id = value.get("comment_id") or value.get("id")
                if not texto or not comment_id:
                    continue
                falacia = detectar_falacia(texto)
                if falacia:
                    responder_comentario(comment_id, falacia["respuesta"])
    except Exception as e:
        print("Error procesando webhook:", e)
    return "EVENT_RECEIVED", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
