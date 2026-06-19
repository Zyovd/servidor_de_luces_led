from flask import Flask, jsonify, request, render_template_string
import os
import time

app = Flask(__name__)

# --- BASE DE DATOS EN MEMORIA ---
# Estado global de los LEDs (lo que las placas leen)
estado_luces = {
    "r": 255,
    "g": 255,
    "b": 255,
    "brillo": 100,
    "velocidad": 50,
    "modo": 0,          # 0: Fijo, 1: Arcoíris
    "objetivo": 0       # 0: Todas, 1: Tira 1, etc.
}

# Diccionario para rastrear la telemetría (latidos) de las ESP32
dispositivos_activos = {}

# --- ENDPOINTS DE TELEMETRÍA Y CONTROL PARA LA ESP32 ---

@app.route('/api/luces/ping', methods=['GET'])
def recibir_ping():
    """La ESP32 avisa cada 30 segundos que sigue viva"""
    dispositivo_id = request.args.get('id', 'Matriz_Generica')
    version = request.args.get('v', '1')
    
    # Guardamos el nombre del lugar y la hora exacta del último latido
    dispositivos_activos[dispositivo_id] = {
        "ultima_conexion": time.time(),
        "version_software": f"v{version}",
        "status": "En línea"
    }
    return jsonify({"status": "acknowledged"})

@app.route('/api/luces/estado', methods=['GET'])
def obtener_estado():
    """La ESP32 consulta aquí cada 400ms para clonar los colores"""
    dispositivo_id = request.args.get('id', 'Matriz_Generica')
    # Aprovechamos la consulta ordinaria para actualizar también su estado en línea
    if dispositivo_id not in dispositivos_activos:
        dispositivos_activos[dispositivo_id] = {"version_software": "v1"}
    dispositivos_activos[dispositivo_id]["ultima_conexion"] = time.time()
    dispositivos_activos[dispositivo_id]["status"] = "En línea"
    
    return jsonify(estado_luces)


# --- ENDPOINTS DE CONTROL INTERNO (DASHBOARD AMIN) ---

@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    datos = request.json
    user = datos.get("username")
    password = datos.get("password")
    
    if user == "phygital" and password == "jalapeno":
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Credenciales incorrectas"}), 401

@app.route('/api/luces/actualizar', methods=['POST'])
def actualizar_estado():
    datos = request.json
    for clave in estado_luces:
        if clave in datos:
            estado_luces[clave] = int(datos[clave])
    return jsonify({"status": "success", "estado": estado_luces})

@app.route('/api/admin/dispositivos', methods=['GET'])
def listar_dispositivos():
    """Devuelve la lista de dispositivos procesando si caducó su latido"""
    ahora = time.time()
    tabla_limpia = []
    
    for disp_id, info in dispositivos_activos.items():
        # Si no ha mandado latido en más de 75 segundos, lo marcamos como Fuera de Línea
        if ahora - info["ultima_conexion"] > 75:
            estatus = "⚠️ Desconectado"
        else:
            estatus = "🟢 En línea"
            
        tabla_limpia.append({
            "id": disp_id,
            "version": info.get("version_software", "v1"),
            "status": estatus,
            "ultimo_visto": time.strftime('%H:%M:%S', time.localtime(info["ultima_conexion"]))
        })
    return jsonify(tabla_limpia)


# --- INTERFAZ FRONTERA DINÁMICA (HTML + JS) ---
@app.route('/')
def home():
    html_dashboard = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name='viewport' content='width=device-width, initial-scale=1.0'>
        <title>Control Central IoT Matrix</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #0f0f12; color: #e0e0e6; padding: 20px; margin: 0; }
            .container { max-width: 900px; margin: 0 auto; }
            header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #262633; padding-bottom: 15px; margin-bottom: 25px; }
            h1, h2 { margin: 0; color: #2ecc71; }
            h2 { font-size: 1.2rem; margin-bottom: 15px; color: #a2a2b0; }
            .card { background: #16161f; border-radius: 12px; padding: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.3); margin-bottom: 25px; border: 1px solid #222230; }
            
            /* Tablas Estilizadas */
            table { width: 100%; border-collapse: collapse; text-align: left; }
            th, td { padding: 12px 15px; border-bottom: 1px solid #222230; }
            th { background: #1e1e2c; color: #95afc0; font-size: 0.9rem; text-transform: uppercase; }
            tr:hover { background: #1c1c27; }
            
            /* Botones y Formularios */
            .btn { padding: 10px 20px; background: #2ecc71; color: white; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; transition: 0.2s; }
            .btn:hover { background: #27ae60; }
            .btn-lock { background: #e67e22; }
            .btn-lock:hover { background: #d35400; }
            input[type='text'], input[type='password'] { background: #222230; border: 1px solid #33334d; padding: 10px; border-radius: 6px; color: white; width: 200px; margin-right: 10px; }
            
            /* Controles Ocultos del Administrador */
            #admin-panel { display: none; animation: fadeIn 0.5s; }
            .control-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; }
            .slider-group { margin: 15px 0; }
            input[type='range'] { width: 100%; height: 6px; background: #2c2c3e; border-radius: 5px; outline: none; }
            
            @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
        </style>
    </head>
    <body>
        <div class="container">
            <header>
                <div>
                    <h1>Phygital LED Core</h1>
                    <p style="margin: 5px 0 0; color: #78788c; font-size: 0.9rem;">Plataforma de Monitoreo de Flotas IoT</p>
                </div>
                <div id="login-area">
                    <input type="text" id="user-in" placeholder="Usuario">
                    <input type="password" id="pass-in" placeholder="Contraseña">
                    <button class="btn btn-lock" onclick="intentarLogin()">Desbloquear Panel</button>
                </div>
                <div id="logout-area" style="display:none;">
                    <span style="color:#2ecc71; font-weight:bold; margin-right:15px;">🛡️ Modo Administrador Activo</span>
                    <button class="btn" onclick="cerrarSesion()" style="background:#e74c3c;">Cerrar Panel</button>
                </div>
            </header>

            <div class="card">
                <h2>📊 Matrices en Sitio (Reporte en Tiempo Real)</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Ubicación / ID</th>
                            <th>Firmware</th>
                            <th>Último Latido</th>
                            <th>Estatus</th>
                        </tr>
                    </thead>
                    <tbody id="tabla-dispositivos">
                        <tr>
                            <td colspan="4" style="text-align:center; color:#78788c;">Cargando dispositivos vinculados...</td>
                        </tr>
                    </tbody>
                </table>
            </div>

            <div id="admin-panel" class="card">
                <h2>🎛️ Consola Central de Efectos e Iluminación</h2>
                <hr style="border: 0; border-top: 1px solid #222230; margin-bottom: 20px;">
                
                <div class="control-grid">
                    <div>
                        <h3>🎨 Configurar Color Global</h3>
                        <div class="slider-group">
                            <label>Rojo (R)</label>
                            <input type="range" min="0" max="255" value="{{ r }}" id="slide-r" oninput="enviarComandosLuz()">
                        </div>
                        <div class="slider-group">
                            <label>Verde (G)</label>
                            <input type="range" min="0" max="255" value="{{ g }}" id="slide-g" oninput="enviarComandosLuz()">
                        </div>
                        <div class="slider-group">
                            <label>Azul (B)</label>
                            <input type="range" min="0" max="255" value="{{ b }}" id="slide-b" oninput="enviarComandosLuz()">
                        </div>
                    </div>
                    
                    <div>
                        <h3>⚡ Dinámicas del Sistema</h3>
                        <div class="slider-group">
                            <label>Brillo General</label>
                            <input type="range" min="0" max="255" value="{{ brillo }}" id="slide-brillo" oninput="enviarComandosLuz()">
                        </div>
                        <div class="slider-group">
                            <label>Velocidad de Efectos</label>
                            <input type="range" min="1" max="100" value="{{ velocidad }}" id="slide-vel" oninput="enviarComandosLuz()">
                        </div>
                        
                        <h3 style="margin-top:20px;">🎬 Disparador de Modos</h3>
                        <button class="btn" onclick="cambiarModoEfecto(0)" style="margin-right:5px;">Color Fijo</button>
                        <button class="btn" onclick="cambiarModoEfecto(1)" style="background:#9b59b6;">Arcoíris</button>
                    </div>
                </div>
            </div>
        </div>

        <script>
            // Actualizar la tabla de flotas automáticamente cada 3 segundos
            async function actualizarTablaFlotas() {
                try {
                    let res = await fetch('/api/admin/dispositivos');
                    let datos = await res.json();
                    let htmlTabla = "";
                    
                    if(datos.length === 0) {
                        htmlTabla = "<tr><td colspan='4' style='text-align:center; color:#78788c;'>Esperando pings de matrices configuradas...</td></tr>";
                    } else {
                        datos.forEach(d => {
                            htmlTabla += `<tr>
                                <td style="font-weight:bold; color:#fff;">📍 ${d.id}</td>
                                <td><span style="background:#222230; padding:3px 8px; border-radius:4px; font-size:12px;">${d.version}</span></td>
                                <td style="color:#a2a2b0;">${d.ultimo_visto}</td>
                                <td style="font-weight:bold;">${d.status}</td>
                            </tr>`;
                        });
                    }
                    document.getElementById('tabla-dispositivos').innerHTML = htmlTabla;
                } catch(e) { console.error("Error cargando telemetría", e); }
            }
            
            setInterval(actualizarTablaFlotas, 3000);
            actualizarTablaFlotas();

            // Lógica de Autenticación Local
            async function intentarLogin() {
                let u = document.getElementById('user-in').value;
                let p = document.getElementById('pass-in').value;
                
                let res = await fetch('/api/admin/login', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ username: u, password: p })
                });
                
                if(res.ok) {
                    document.getElementById('login-area').style.display = 'none';
                    document.getElementById('logout-area').style.display = 'block';
                    document.getElementById('admin-panel').style.display = 'block';
                } else {
                    alert("Acceso Denegado. Credenciales de Administrador Incorrectas.");
                }
            }
            
            function cerrarSesion() {
                document.getElementById('user-in').value = "";
                document.getElementById('pass-in').value = "";
                document.getElementById('login-area').style.display = 'block';
                document.getElementById('logout-area').style.display = 'none';
                document.getElementById('admin-panel').style.display = 'none';
            }

            // Despacho de comandos hacia las ESP32
            function enviarComandosLuz() {
                let r = document.getElementById('slide-r').value;
                let g = document.getElementById('slide-g').value;
                let b = document.getElementById('slide-b').value;
                let br = document.getElementById('slide-brillo').value;
                let vl = document.getElementById('slide-vel').value;
                
                fetch('/api/luces/actualizar', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ r: r, g: g, b: b, brillo: br, velocidad: vl })
                });
            }

            function cambiarModoEfecto(m) {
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
    return render_template_string(html_dashboard, 
                                  r=estado_luces["r"], g=estado_luces["g"], b=estado_luces["b"],
                                  brillo=estado_luces["brillo"], velocidad=estado_luces["velocidad"])

if __name__ == '__main__':
    puerto = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=puerto)