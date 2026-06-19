from flask import Flask, jsonify, request, render_template_string
import os
import time

app = Flask(__name__)

# --- BASE DE DATOS EN MEMORIA ---
estado_luces = {
    "r": 255,
    "g": 255,
    "b": 255,
    "brillo": 100,
    "velocidad": 50,
    "modo": 0,          # 0: Fijo, 1 a 10: Efectos Especiales
    "objetivo": 0,      # 0: Todas, 1: Tira 1, 2: Tira 2, 3: Tira 3
    "num_leds": 150     # Cantidad de LEDs configurable por Admin en Servidor
}

dispositivos_activos = {}

# Nombres de los efectos para mostrar en la interfaz
EFECTOS = {
    0: "Color Fijo",
    1: "Cascada",
    2: "Flashes (Strobe)",
    3: "Estrellas (Sparkle)",
    4: "Ondas Inversas",
    5: "Barrido Lineal",
    6: "Degradado Suave",
    7: "Encendido Inicio a Fin",
    8: "Arcoíris Dinámico",
    9: "Fuego Lento",
    10: "Policía (Azul/Rojo)"
}

# --- ENDPOINTS PARA LA ESP32 ---

@app.route('/api/luces/ping', methods=['GET'])
def recibir_ping():
    disp_id = request.args.get('id', 'Matriz_Generica')
    version = request.args.get('v', '1')
    dispositivos_activos[disp_id] = {
        "ultima_conexion": time.time(),
        "version_software": f"v{version}",
        "status": "🟢 En línea"
    }
    return jsonify({"status": "ok"})

@app.route('/api/luces/estado', methods=['GET'])
def obtener_estado():
    disp_id = request.args.get('id', 'Matriz_Generica')
    dispositivos_activos[disp_id] = {
        "ultima_conexion": time.time(),
        "version_software": "v1",
        "status": "🟢 En línea"
    }
    return jsonify(estado_luces)

# --- ENDPOINTS DE CONTROL ADMIN ---

@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    datos = request.json
    if datos.get("username") == "phygital" and datos.get("password") == "jalapeno":
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Credenciales inválidas"}), 401

@app.route('/api/luces/actualizar', methods=['POST'])
def actualizar_estado():
    datos = request.json
    for clave in estado_luces:
        if clave in datos:
            estado_luces[clave] = int(datos[clave])
    return jsonify({"status": "success", "estado": estado_luces})

@app.route('/api/admin/dispositivos', methods=['GET'])
def listar_dispositivos():
    ahora = time.time()
    tabla_limpia = []
    for disp_id, info in dispositivos_activos.items():
        if ahora - info["ultima_conexion"] > 45: # Tolerancia de desconexión corta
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

# --- INTERFAZ GRÁFICA MASTER ---
@app.route('/')
def home():
    html_dashboard = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name='viewport' content='width=device-width, initial-scale=1.0'>
        <title>Phygital LED Master Panel</title>
        <style>
            body { font-family: 'Segoe UI', sans-serif; background: #0b0b0f; color: #e2e2e9; padding: 20px; margin: 0; }
            .container { max-width: 1000px; margin: 0 auto; }
            header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1f1f2e; padding-bottom: 15px; margin-bottom: 25px; }
            h1 { margin: 0; color: #2ecc71; font-size: 1.8rem; }
            .card { background: #13131a; border-radius: 12px; padding: 25px; box-shadow: 0 4px 20px rgba(0,0,0,0.4); margin-bottom: 25px; border: 1px solid #1f1f2e; }
            h2 { margin-top: 0; font-size: 1.2rem; color: #9bb3c4; display: flex; align-items: center; justify-content: space-between; }
            
            table { width: 100%; border-collapse: collapse; text-align: left; }
            th, td { padding: 12px; border-bottom: 1px solid #1f1f2e; }
            th { background: #1a1a26; color: #8892b0; font-size: 0.85rem; text-transform: uppercase; }
            
            .btn { padding: 10px 18px; background: #2ecc71; color: white; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; transition: 0.2s; }
            .btn:hover { background: #27ae60; }
            .btn-danger { background: #e74c3c; } .btn-danger:hover { background: #c0392b; }
            
            /* Inputs de seguridad estricta anti-guardado */
            input[type='text'], input[type='password'] { background: #1c1c27; border: 1px solid #2d2d3f; padding: 10px; border-radius: 6px; color: white; width: 160px; }
            
            #admin-panel { display: none; }
            .control-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 25px; }
            
            /* Esfera de Color y Botones Clásicos */
            .color-picker-wrapper { display: flex; align-items: center; gap: 20px; margin: 15px 0; }
            input[type="color"] { -webkit-appearance: none; border: none; width: 70px; height: 70px; border-radius: 50%; cursor: pointer; background: none; }
            input[type="color"]::-webkit-color-swatch-wrapper { padding: 0; }
            input[type="color"]::-webkit-color-swatch { border: 3px solid #2d2d3f; border-radius: 50%; }
            
            .preset-container { display: flex; gap: 8px; flex-wrap: wrap; }
            .btn-preset { width: 40px; height: 40px; border-radius: 6px; border: 2px solid #2d2d3f; cursor: pointer; transition: 0.2s; }
            .btn-preset:hover { transform: scale(1.1); }
            
            .slider-group { margin: 15px 0; }
            .slider-group label { display: block; font-size: 0.9rem; color: #8892b0; margin-bottom: 5px; }
            input[type='range'] { width: 100%; height: 6px; background: #222230; border-radius: 5px; outline: none; }
            
            /* Contenedor Grid de 10 Efectos */
            .effects-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-top: 15px; }
            .btn-effect { padding: 12px; background: #1c1c27; color: #fff; border: 1px solid #2d2d3f; border-radius: 6px; cursor: pointer; font-size: 0.9rem; text-align: left; transition: 0.2s; }
            .btn-effect:hover { background: #2d2d3f; border-color: #2ecc71; }
            .effect-active { background: #2ecc71 !important; color: white; font-weight: bold; border-color: #27ae60; }
            
            .badge-timer { font-size: 0.8rem; background: #ff9f43; color: #0b0b0f; padding: 3px 8px; border-radius: 4px; font-weight: bold; }
        </style>
    </head>
    <body>
        <div class="container">
            <header>
                <div>
                    <h1>Phygital LED Core v2</h1>
                    <p style="margin: 3px 0 0; color: #62627a; font-size: 0.85rem;">Consola de Distribución y Flota Multimatriz</p>
                </div>
                <div id="login-area">
                    <form autocomplete="off" onsubmit="event.preventDefault();">
                        <input type="text" id="user-in" placeholder="Usuario" autocomplete="new-username">
                        <input type="password" id="pass-in" placeholder="Contraseña" autocomplete="new-password">
                        <button class="btn" style="background:#e67e22;" onclick="intentarLogin()">Acceder</button>
                    </form>
                </div>
                <div id="logout-area" style="display:none;">
                    <span style="color:#2ecc71; font-weight:bold; margin-right:10px;">🛡️ Modo Administrador</span>
                    <span id="timer-display" class="badge-timer">Inactividad: 120s</span>
                    <button class="btn btn-danger" style="margin-left:10px; padding: 6px 12px;" onclick="cerrarSesion()">Cerrar</button>
                </div>
            </header>

            <div class="card">
                <h2>📊 Estado de Nodos Conectados <span style="font-size:0.8rem; color:#555;">(Auto-refresh 20s)</span></h2>
                <table>
                    <thead>
                        <tr>
                            <th>Ubicación Física</th>
                            <th>Firmware</th>
                            <th>Último Reporte (Latido)</th>
                            <th>Estatus del Sistema</th>
                        </tr>
                    </thead>
                    <tbody id="tabla-dispositivos">
                        <tr><td colspan="4" style="text-align:center; color:#62627a;">Escaneando espectro IoT...</td></tr>
                    </tbody>
                </table>
            </div>

            <div id="admin-panel" class="card">
                <h2>🎛️ Consola Maestra de Configuración</h2>
                <hr style="border:0; border-top:1px solid #1f1f2e; margin: 15px 0 20px;">
                
                <div class="control-grid">
                    <div>
                        <h3>🎨 Paleta Cromática</h3>
                        <div class="color-picker-wrapper">
                            <input type="color" id="picker-color" onchange="actualizarDesdePicker(this.value)">
                            <div>
                                <span style="font-size:0.85rem; color:#8892b0;">Esfera de Color Nativa</span>
                                <p id="rgb-texto" style="margin:5px 0 0; font-family:monospace; color:#2ecc71;">RGB: 255, 255, 255</p>
                            </div>
                        </div>
                        
                        <label style="font-size:0.9rem; color:#8892b0; display:block; margin-bottom:8px;">Botones Clásicos:</label>
                        <div class="preset-container">
                            <button class="btn-preset" style="background:#ff0000;" onclick="cargarPreset(255,0,0)"></button>
                            <button class="btn-preset" style="background:#00ff00;" onclick="cargarPreset(0,255,0)"></button>
                            <button class="btn-preset" style="background:#0000ff;" onclick="cargarPreset(0,0,255)"></button>
                            <button class="btn-preset" style="background:#ffff00;" onclick="cargarPreset(255,255,0)"></button>
                            <button class="btn-preset" style="background:#ffffff;" onclick="cargarPreset(255,255,255)"></button>
                        </div>

                        <h3 style="margin-top:25px;">📐 Dimensionamiento Hardware</h3>
                        <div class="slider-group">
                            <label>Cantidad de LEDs en las Tiras: <b id="lbl-leds">{{ num_leds }}</b></label>
                            <input type="range" min="10" max="600" value="{{ num_leds }}" id="slide-leds" oninput="document.getElementById('lbl-leds').innerText=this.value; registrarActividad();" onchange="enviarComandosLuz()">
                        </div>
                    </div>

                    <div>
                        <h3>⚡ Parámetros Eléctricos</h3>
                        <div class="slider-group">
                            <label>Brillo General (PWM): <b id="lbl-brillo">{{ brillo }}</b></label>
                            <input type="range" min="0" max="255" value="{{ brillo }}" id="slide-brillo" oninput="document.getElementById('lbl-brillo').innerText=this.value; registrarActividad();" onchange="enviarComandosLuz()">
                        </div>
                        <div class="slider-group">
                            <label>Velocidad de Barrido/Efecto: <b id="lbl-vel">{{ velocidad }}</b></label>
                            <input type="range" min="1" max="100" value="{{ velocidad }}" id="slide-vel" oninput="document.getElementById('lbl-vel').innerText=this.value; registrarActividad();" onchange="enviarComandosLuz()">
                        </div>
                        
                        <div class="slider-group">
                            <label>Tiras de Destino:</label>
                            <select id="select-tira" style="width:100%; background:#1c1c27; color:white; border:1px solid #2d2d3f; padding:10px; border-radius:6px; outline:none;" onchange="registrarActividad(); enviarComandosLuz();">
                                <option value="0">Enviar a Todas las Tiras (Sincronizadas)</option>
                                <option value="1">Línea de Datos 1 (Pin 17)</option>
                                <option value="2">Línea de Datos 2 (Pin 16)</option>
                                <option value="3">Línea de Datos 3 (Pin 4)</option>
                            </select>
                        </div>
                    </div>
                </div>

                <h3 style="margin-top:25px;">🎬 Galería de Efectos Dinámicos</h3>
                <div class="effects-grid">
                    <button class="btn-effect" id="fx-0" onclick="cambiarModoEfecto(0)">0️⃣ Color Fijo Plano</button>
                    <button class="btn-effect" id="fx-1" onclick="cambiarModoEfecto(1)">1️⃣ Cascada de Agua</button>
                    <button class="btn-effect" id="fx-2" onclick="cambiarModoEfecto(2)">2️⃣ Flashes Continuos (Strobe)</button>
                    <button class="btn-effect" id="fx-3" onclick="cambiarModoEfecto(3)">3️⃣ Estrellas Destellantes (Sparkle)</button>
                    <button class="btn-effect" id="fx-4" onclick="cambiarModoEfecto(4)">4️⃣ Ondas Inversas Sinusoidales</button>
                    <button class="btn-effect" id="fx-5" onclick="cambiarModoEfecto(5)">5️⃣ Barrido Lineal de Pixeles</button>
                    <button class="btn-effect" id="fx-6" onclick="cambiarModoEfecto(6)">6️⃣ Degradado Suave de Tonos</button>
                    <button class="btn-effect" id="fx-7" onclick="cambiarModoEfecto(7)">7️⃣ Encendido de Inicio a Fin</button>
                    <button class="btn-effect" id="fx-8" onclick="cambiarModoEfecto(8)">8️⃣ Arcoíris Dinámico Fluido</button>
                    <button class="btn-effect" id="fx-9" onclick="cambiarModoEfecto(9)">9️⃣ Fuego Lento Corporativo</button>
                    <button class="btn-effect" id="fx-10" onclick="cambiarModoEfecto(10)">🔟 Patrulla Policial (Rojo/Azul)</button>
                </div>
            </div>
        </div>

        <script>
            let tiempoInactividadRestante = 120;
            let temporizadorSesionInterval = null;
            let modoAdminActivo = false;
            let currentFxIndex = {{ modo }};

            // 1. Monitoreo e Interfaz Pública: Servidor se actualiza cada 20 segundos
            async function refrescarTablaFlotas() {
                try {
                    let res = await fetch('/api/admin/dispositivos');
                    let datos = await res.json();
                    let html = "";
                    if(datos.length === 0) {
                        html = "<tr><td colspan='4' style='text-align:center; color:#62627a;'>No hay matrices reportando actividad actual...</td></tr>";
                    } else {
                        datos.forEach(d => {
                            html += `<tr>
                                <td style='font-weight:bold; color:#fff;'>📍 ${d.id}</td>
                                <td><span style='background:#1a1a26; padding:3px 8px; border-radius:4px; font-size:11px;'>${d.version}</span></td>
                                <td style='color:#8892b0;'>${d.ultimo_visto}</td>
                                <td style='color: ${d.status.includes("🟢") ? "#2ecc71" : "#e74c3c"}; font-weight:bold;'>${d.status}</td>
                            </tr>`;
                        });
                    }
                    document.getElementById('tabla-dispositivos').innerHTML = html;
                } catch(e){ console.error(e); }
            }
            setInterval(refrescarTablaFlotas, 20000); // 20 Segundos exactos de recarga pública
            refrescarTablaFlotas();

            // 2. Control de Inactividad de Administrador (2 Minutos)
            function registrarActividad() {
                if(modoAdminActivo) {
                    tiempoInactividadRestante = 120; 
                }
            }

            function tickTemporizador() {
                if(!modoAdminActivo) return;
                tiempoInactividadRestante--;
                document.getElementById('timer-display').innerText = `Inactividad: ${tiempoInactividadRestante}s`;
                if(tiempoInactividadRestante <= 0) {
                    cerrarSesion();
                    alert("Sesión cerrada automáticamente por inactividad (2 minutos sin configurar).");
                }
            }

            // 3. Login Avanzado Seguro (Bloquea autoguardado del navegador)
            async function intentarLogin() {
                let u = document.getElementById('user-in').value;
                let p = document.getElementById('pass-in').value;
                
                let res = await fetch('/api/admin/login', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ username: u, password: p })
                });
                
                if(res.ok) {
                    modoAdminActivo = true;
                    tiempoInactividadRestante = 120;
                    document.getElementById('login-area').style.display = 'none';
                    document.getElementById('logout-area').style.display = 'block';
                    document.getElementById('admin-panel').style.display = 'block';
                    
                    // Borrado inmediato de memoria RAM del input para evitar inspecciones
                    document.getElementById('user-in').value = "";
                    document.getElementById('pass-in').value = "";
                    
                    marcarBotonEfectoActivo(currentFxIndex);
                    temporizadorSesionInterval = setInterval(tickTemporizador, 1000);
                } else {
                    alert("Credenciales incorrectas.");
                }
            }

            function cerrarSesion() {
                modoAdminActivo = false;
                clearInterval(temporizadorSesionInterval);
                document.getElementById('login-area').style.display = 'block';
                document.getElementById('logout-area').style.display = 'none';
                document.getElementById('admin-panel').style.display = 'none';
            }

            // 4. Lógica de Transmisión Hardware hacia Render
            function enviarComandosLuz() {
                if(!modoAdminActivo) return;
                let brillo = document.getElementById('slide-brillo').value;
                let vel = document.getElementById('slide-vel').value;
                let leds = document.getElementById('slide-leds').value;
                let obj = document.getElementById('select-tira').value;
                
                let textoRGB = document.getElementById('rgb-texto').innerText.replace("RGB: ", "");
                let rgbArr = textoRGB.split(", ");
                
                fetch('/api/luces/actualizar', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        r: rgbArr, g: rgbArr, b: rgbArr,
                        brillo: brillo, velocidad: vel, num_leds: leds, objetivo: obj
                    })
                });
            }

            function actualizarDesdePicker(hex) {
                registrarActividad();
                let r = parseInt(hex.slice(1, 3), 16);
                let g = parseInt(hex.slice(3, 5), 16);
                let b = parseInt(hex.slice(5, 7), 16);
                document.getElementById('rgb-texto').innerText = `RGB: ${r}, ${g}, ${b}`;
                enviarComandosLuz();
            }

            function cargarPreset(r,g,b) {
                registrarActividad();
                document.getElementById('rgb-texto').innerText = `RGB: ${r}, ${g}, ${b}`;
                // Mapear el color al input visual de la esfera
                let hex = "#" + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
                document.getElementById('picker-color').value = hex;
                enviarComandosLuz();
            }

            function cambiarModoEfecto(fxId) {
                registrarActividad();
                currentFxIndex = fxId;
                marcarBotonEetonActivo(fxId);
                fetch('/api/luces/actualizar', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ modo: fxId })
                });
            }

            function marcarBotonEfectoActivo(id) {
                for(let i=0; i<=10; i++) {
                    let btn = document.getElementById(`fx-${i}`);
                    if(btn) btn.classList.remove('effect-active');
                }
                let btnActivo = document.getElementById(`fx-${id}`);
                if(btnActivo) btnActivo.classList.add('effect-active');
            }
            
            // Captura de clicks en sliders para resetear inactividad
            document.getElementById('admin-panel').addEventListener('click', registrarActividad);
        </script>
    </body>
    </html>
    """
    return render_template_string(html_dashboard, 
                                  r=estado_luces["r"], g=estado_luces["g"], b=estado_luces["b"],
                                  brillo=estado_luces["brillo"], velocidad=estado_luces["velocidad"],
                                  num_leds=estado_luces["num_leds"], modo=estado_luces["modo"])

if __name__ == '__main__':
    puerto = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=puerto)