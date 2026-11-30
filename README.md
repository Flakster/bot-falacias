
# Vegan Detector de Falacias - Bot para Facebook

## 1. Subir a Render
1. Crea un repositorio en GitHub y sube estos 3 archivos: app.py, requirements.txt, Procfile
2. En Render.com > New > Web Service > Conecta tu GitHub
3. Build Command: pip install -r requirements.txt
4. Start Command: gunicorn app:app
5. En Environment Variables agrega:
   - PAGE_ACCESS_TOKEN = tu token que empieza con EAA... (el de la PAGINA, no el de usuario)
   - VERIFY_TOKEN = falacias123 (o la palabra que quieras, debe ser igual en Meta)
6. Deploy y copia la URL que te da Render, ejemplo: https://vegan-detector.onrender.com

## 2. Configurar Webhook en Meta
- En Developers > Tu App > Casos de uso > Administrar todos los aspectos de tu página > Personalizar > Webhooks > Page
- URL de devolución: https://tu-url.onrender.com/webhook
- Token de verificación: falacias123 (el mismo que pusiste en Render)
- Suscribirse a: feed
- Luego en tu Página > Configuración > Integraciones, asegúrate de que la app está conectada.

## 3. Probar
- Comenta en un post de tu Página: "las plantas sienten también"
- El bot debe responder con la explicación de falsa equivalencia.

## IMPORTANTE SEGURIDAD
- El token que pegaste en el chat ya está expuesto. Cuando el bot funcione, genera uno nuevo en Graph API Explorer > me/accounts y actualízalo en Render.
- Nunca subas el token a GitHub en el código. Solo en Variables de Entorno de Render.
