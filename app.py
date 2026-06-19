from flask import Flask, jsonify, request, render_template_string
import os

app = Flask(__name__)

# Base de datos simulada en memoria (Variables Globales de Estado)
estado_luces = {
    "r": 255,
    "g": 255,
    "b": 255,
    "brillo": 100,
    "velocidad": 50,
    "modo": 0,          # 0: Fijo, 1: Arcoíris, 2: Cascada, 3: Estrellas
    "objetivo": 0       # 0: Todas, 1: Tira 1, etc.
}

# Configuración del Firmware para actualizaciones OTA a distancia
config_firmware = {
    "version_actual": 2, # Incrementa este número cuando subas nuevo código a GitHub
    "url_binario": "https://raw.githubusercontent.com/TU_USUARIO/TU_REPOSITORIO/main/firmware.bin"
}

# --- ENDPOINTS PARA LA ESP32 (API) ---

@app.route('/api/luces/estado', methods=['GET'])
def obtener_estado():
    """La ESP32 consultará constantemente aquí para saber qué hacer"""
    return jsonify(estado_luces)

@app.route('/api/firmware/verificar', methods=['GET'])
def verificar_firmware():
    """La ESP32 consultará aquí para saber si tiene que actualizarse"""
    return jsonify(config_firmware)


# --- ENDPOINTS PARA EL PANEL DE CONTROL (Tu Celular/Compu) ---

@app.route('/api/luces/actualizar', methods=['POST'])
def actualizar_estado():
    """La interfaz web envía los nuevos parámetros aquí"""
    datos = request.json
    for clave in estado_luces:
        if clave in datos:
            estado_luces[clave] = int(datos[clave])
    return jsonify({"status": "success", "estado": estado_luces})

# --- INTERFAZ WEB SIMPLIFICADA (Frontend en Render) ---
@app.route('/')
def home():
    # Aquí puedes embeber un HTML similar al que teníamos antes, 
    # pero enviando las peticiones mediante fetch() hacia /api/luces/actualizar
    html_panel = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta name='viewport' content='width=device-width, initial-scale=1.0'>
        <style>
            body { font-family: sans-serif; text-align: center; background: #121212; color: white; padding: 20px; }
            .card { max-width: 400px; margin: 0 auto; background: #1e1e1e; padding: 20px; border-radius: 15px; }
            input[type='range'] { width: 100%; margin: 15px 0; }
            .btn { padding: 10px 20px; background: #2ecc71; color: white; border: none; border-radius: 5px; cursor: pointer; }
        </style>
    </head>
    <body>
        <div class="card">
            <h2>Panel Cloud LED Matrix</h2>
            <p>Brillo General</p>
            <input type="range" min="0" max="255" value="{{ brillo }}" id="brillo" onchange="enviarDatos()">
            <p>Velocidad Efectos</p>
            <input type="range" min="1" max="100" value="{{ velocidad }}" id="velocidad" onchange="enviarDatos()">
            <br><br>
            <button class="btn" onclick="cambiarModo(1)">Modo Arcoíris</button>
        </div>

        <script>
            function enviarDatos() {
                let b = document.getElementById('brillo').value;
                let v = document.getElementById('velocidad').value;
                fetch('/api/luces/actualizar', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ brillo: b, velocidad: v })
                });
            }
            function cambiarModo(m) {
                fetch('/api/luces/actualizar', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ modo: m })
                });
            }
        </script>
    </body>
    </html>
    """
    return render_template_string(html_panel, brillo=estado_luces["brillo"], velocidad=estado_luces["velocidad"])

if __name__ == '__main__':
    # Render asigna dinámicamente un puerto mediante la variable de entorno PORT
    puerto = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=puerto)