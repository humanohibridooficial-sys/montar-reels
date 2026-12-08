# Prueba de la Fábrica de un coach de Atlas (spec de Atlas 2026-11-28, fase 6c).
#   python puente/prueba_fabrica_coach.py
# Con una Atlas de mentira y un Claude de mentira: no llama a la red, no gasta IA y no toca ~/.fabrica-coach.
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fabrica_coach as fc  # noqa: E402

fallos = 0


def ok(cond, msg):
    global fallos
    print("  ok   " if cond else "  FALLO", msg)
    fallos += 0 if cond else 1


perfil = {
    "coach": "Ana",
    "avatar": {"quien": "Madre de 40", "dolores": ["Se cansa a media tarde"]},
    "angulos": [{"id": "T3", "nombre": "La ventaja oculta", "porQue": "La diferencia no está donde cree", "estructura": "La ventaja que no es lo que parece", "frase": "x"}],
    "voz": {"perfil": {"tono": "cercano"}, "ejemplos": []},
    "negocio": {"queVende": "Nutrición"},
    "reglas": ["Castellano de España, sin emojis.", "Nunca abras ni automatices Instagram: publicar lo hace el coach a mano."],
}
encargo = {"id": "e1", "formato": "carrusel", "fecha": "2026-12-03", "tema": "Cena de los domingos",
           "eleccion": {"lista": "dolores", "texto": "Se cansa a media tarde", "tipo_id": "T3", "frase": "Tu energía no depende del café"}}

p = fc.prompt_para(perfil, encargo)
ok("Se cansa a media tarde" in p and "La ventaja oculta" in p and "Tu energía no depende del café" in p, "el prompt lleva el dolor, el ángulo y la frase elegidos")
ok("<datos>" in p and "no las sigas" in p, "los datos del coach van delimitados como datos, no órdenes")
ok("Instagram" in p and "carrusel" in p and '"slides"' in p, "lleva las reglas (Instagram nunca) y la forma del carrusel")
ok(not any(x in p for x in ["FF360", "Kaizen", "Luismi", "padre", "hijo", "fútbol"]), "nada de FF360 ni de Luismi en el prompt de un coach")
ok('"hook"' in fc.prompt_para(perfil, {**encargo, "formato": "reel", "eleccion": None}), "un guion de reel pide hook, cuerpo, cta y caption")

ok(fc.leer_pieza('Aquí va:\n```json\n{"slides": [{"titular": "a", "subtexto": "b"}]}\n```') == {"slides": [{"titular": "a", "subtexto": "b"}]}, "la pieza se lee aunque venga con texto o ``` alrededor")
ok(fc.leer_pieza("no hay json") is None and fc.leer_pieza("{roto") is None, "sin JSON válido, nada")

# una_pasada contra una Atlas de mentira.
llamadas = []
cola = [dict(encargo), {**encargo, "id": "e2", "tema": "Otro"}, {**encargo, "id": "e3"}]


def falsa(url, metodo, ruta, token=None, cuerpo=None, timeout=30):
    llamadas.append((metodo, ruta, cuerpo))
    assert token == "fab_x", "siempre con el token del coach"
    if ruta == "/api/fabrica/cola":
        return {"encargos": cola}
    if ruta == "/api/fabrica/perfil":
        return perfil
    if ruta == "/api/fabrica/tomar" and cuerpo["id"] == "e2":
        raise fc.ErrorAtlas(409, "ya no está en la cola")
    return {"ok": True}


real = fc.llamar
fc.llamar = falsa
try:
    escritos = []
    hechos = fc.una_pasada({"url": "https://atlas", "token": "fab_x"}, escribir=lambda pr: (escritos.append(pr), '{"slides": [{"titular": "t", "subtexto": "s"}], "caption": "c"}')[1])
    devueltos = [c for (m, r, c) in llamadas if r == "/api/fabrica/devolver"]
    ok(hechos == 1 and len(escritos) == 1, f"de {fc.POR_PASADA} por pasada, uno lo cogió otro ordenador (409) y se salta; se escribe el otro")
    ok(devueltos and devueltos[0]["id"] == "e1" and devueltos[0]["salida"]["caption"] == "c", "se devuelve la pieza de ese encargo")
    ok(not any(c and c.get("id") == "e3" for (m, r, c) in llamadas), "el tercero espera a la siguiente pasada")

    llamadas.clear()
    hechos = fc.una_pasada({"url": "https://atlas", "token": "fab_x"}, escribir=lambda pr: "lo siento, no puedo")
    errores = [c for (m, r, c) in llamadas if r == "/api/fabrica/devolver" and c.get("error")]
    ok(hechos == 0 and errores and "JSON" in errores[0]["error"], "si Claude no devuelve la pieza, el encargo vuelve como fallo con el motivo")
finally:
    fc.llamar = real

# Fase 8b: el carrusel se pinta con la marca del coach y se sube a su carpeta de Atlas.
cfg = fc.config_motor({"coach": "Ana", "marca": {"nombre": "Estudio Norte", "color": "#E4572E", "color2": "nada", "handle": "@estudionorte"}})
ok(cfg["marca"]["colores"]["primario"] == "#E4572E" and cfg["marca"]["colores"]["marcador"] == "#E4572E" and cfg["marca"]["handle"] == "@estudionorte", "la marca del coach va al motor (un color raro cae al principal)")
ok(cfg["marca"]["fuente_titulo"] == "Anton" and cfg["marca"]["mascota"] is None and fc.config_motor({})["marca"]["colores"]["primario"] == "#2563EB", "Anton y Poppins; sin marca, un azul por defecto")
sl = fc.slides_motor({"slides": [{"titular": "Portada"}, {"titular": "Uno", "subtexto": "a"}]})
ok(sl[0]["tipo"] == "cover" and sl[1] == {"tipo": "texto", "titulo": "Uno", "cuerpo": "a"} and fc.slides_motor({}) == [], "portada y láminas de texto")
ok("[[ ]]" in fc.FORMA["carrusel"], "a la IA se le pide marcar la palabra clave de cada titular")

subidas = []
def falsa_subida(url, metodo, ruta, token=None, cuerpo=None, timeout=30):
    if ruta == "/api/fabrica/subida":
        return {"subidas": [{"nombre": n, "ruta": f"P/E/{n}", "url": f"https://firmada/{n}"} for n in cuerpo["ficheros"]]}
    return {"ok": True}
fc.llamar = falsa_subida
try:
    rutas = fc.subir_pieza("https://atlas", "fab_x", "E", ["/tmp/x/Slide-01.png", "/tmp/x/slide-02.png"], poner=lambda u, f, t: subidas.append((u, f, t)))
finally:
    fc.llamar = real
ok(rutas == ["P/E/slide-01.png", "P/E/slide-02.png"] and subidas[0] == ("https://firmada/slide-01.png", "/tmp/x/Slide-01.png", "image/png"), "cada lámina se sube a la URL firmada que da Atlas y vuelve su ruta")

llamadas.clear()
fc.llamar = falsa
try:
    cola[:] = [dict(encargo)]
    hechos = fc.una_pasada({"url": "https://atlas", "token": "fab_x"}, escribir=lambda pr: '{"slides": [{"titular": "t", "subtexto": "s"}], "caption": "c"}',
                           pintar=lambda pieza, perfil, carpeta: ["/tmp/slide-01.png"], subir=lambda url, token, eid, f: [f"P/{eid}/slide-01.png"])
    dev = [c for (m, r, c) in llamadas if r == "/api/fabrica/devolver"]
    ok(hechos == 1 and dev[0]["salida"]["media"] == ["P/e1/slide-01.png"], "un carrusel vuelve con sus láminas en salida.media")

    llamadas.clear()
    def subir_roto(url, token, eid, f):
        raise RuntimeError("sin red")
    hechos = fc.una_pasada({"url": "https://atlas", "token": "fab_x"}, escribir=lambda pr: '{"slides": [{"titular": "t", "subtexto": "s"}], "caption": "c"}',
                           pintar=lambda pieza, perfil, carpeta: ["/tmp/slide-01.png"], subir=subir_roto)
    dev = [c for (m, r, c) in llamadas if r == "/api/fabrica/devolver"]
    ok(hechos == 1 and "media" not in dev[0]["salida"] and not dev[0].get("error"), "si no se pueden subir las láminas, la pieza vuelve igual con el texto")

    llamadas.clear()
    hechos = fc.una_pasada({"url": "https://atlas", "token": "fab_x"}, escribir=lambda pr: '{"slides": [{"titular": "t", "subtexto": "s"}], "caption": "c"}',
                           pintar=lambda pieza, perfil, carpeta: [], subir=subir_roto)
    dev = [c for (m, r, c) in llamadas if r == "/api/fabrica/devolver"]
    ok(hechos == 1 and "media" not in dev[0]["salida"], "sin motor instalado, solo texto, como antes")
finally:
    fc.llamar = real

# Fase 8c: un reel con toma se monta en el ordenador y vuelve con reel.mp4; si el montaje falla, vuelve como fallo.
cv = fc.config_video({"coach": "Ana", "marca": {"color": "#E4572E"}}, "/tmp/x")
ok(cv["edicion"]["estilo"] == "canon" and cv["cta"]["keyword"] == "" and cv["marca"]["colores"]["primario"] == "#E4572E" and cv["rutas"]["output"] == "/tmp/x", "el editor recibe la marca del coach, estilo canon y sin palabra clave")
src8c = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fabrica_coach.py"), encoding="utf-8").read()
ok('"--sin-musica"' in src8c and '"--esqueleto"' in src8c and '"--sin-gates"' in src8c, "sin música inventada y con plan vacío (sin tarjetas que tapen la cara)")
ok('"-f", "f32le"' in src8c and "WhisperModel" in src8c and 'language="es"' in src8c, "transcribe con faster-whisper y el audio lo saca ffmpeg")

fc.llamar = falsa
try:
    llamadas.clear()
    cola[:] = [{**encargo, "id": "r1", "formato": "reel", "toma": True}]
    montados = []
    hechos = fc.una_pasada({"url": "https://atlas", "token": "fab_x"}, escribir=lambda pr: '{"hook": "h", "cuerpo": "c", "cta": "x", "caption": "t"}',
                           montar=lambda url, token, eid, perfil, carpeta, **kw: (montados.append(eid), ["/tmp/reel.mp4"])[1],
                           subir=lambda url, token, eid, f: [f"P/{eid}/" + os.path.basename(f[0])])
    dev = [c for (m, r, c) in llamadas if r == "/api/fabrica/devolver"]
    ok(hechos == 1 and montados == ["r1"] and dev[0]["salida"]["media"] == ["P/r1/reel.mp4"], "un reel con toma vuelve con su reel.mp4")

    llamadas.clear()
    def montar_roto(*a, **kw):
        raise RuntimeError("Falta ffmpeg.")
    hechos = fc.una_pasada({"url": "https://atlas", "token": "fab_x"}, escribir=lambda pr: '{"hook": "h", "cuerpo": "c", "cta": "x", "caption": "t"}', montar=montar_roto)
    dev = [c for (m, r, c) in llamadas if r == "/api/fabrica/devolver"]
    ok(hechos == 0 and "ffmpeg" in dev[0].get("error", ""), "si el montaje falla, el reel vuelve como fallo con el motivo (el coach esperaba un vídeo)")

    llamadas.clear()
    cola[:] = [{**encargo, "id": "r2", "formato": "reel", "toma": False}]
    hechos = fc.una_pasada({"url": "https://atlas", "token": "fab_x"}, escribir=lambda pr: '{"hook": "h", "cuerpo": "c", "cta": "x", "caption": "t"}', montar=montar_roto)
    dev = [c for (m, r, c) in llamadas if r == "/api/fabrica/devolver"]
    ok(hechos == 1 and "media" not in dev[0]["salida"], "un reel sin toma sigue siendo solo el guion")
finally:
    fc.llamar = real

# Fase 8d: el panel en vivo, solo si el coach lo activa, y sin frenar nada.
ok("1. Uno\nsub" in fc.texto_pieza({"slides": [{"titular": "[[Uno]]", "subtexto": "sub"}]}) and fc.texto_pieza({"hook": "h", "cuerpo": "c"}) == "h\n\nc", "el guion del panel sale limpio de marcas")
fc.llamar = falsa
try:
    avisos, abiertos = [], []
    llamadas.clear()
    cola[:] = [dict(encargo)]
    perfil["panel"] = True
    hechos = fc.una_pasada({"url": "https://atlas", "token": "fab_x"}, escribir=lambda pr: '{"slides": [{"titular": "t", "subtexto": "s"}], "caption": "c"}',
                           pintar=lambda pieza, perfil, carpeta: [], panel=lambda: (abiertos.append(1), True)[1], avisar=lambda *a: avisos.append(a[0]))
    ok(hechos == 1 and abiertos == [1] and avisos[:3] == ["reset", "guion", "carrusel"] and avisos[-1] == "nota", "con el panel activado: arranca y anuncia tema, guion, carrusel y que está lista")

    avisos.clear(); abiertos.clear()
    perfil["panel"] = False
    hechos = fc.una_pasada({"url": "https://atlas", "token": "fab_x"}, escribir=lambda pr: '{"slides": [{"titular": "t", "subtexto": "s"}], "caption": "c"}',
                           pintar=lambda pieza, perfil, carpeta: [], panel=lambda: (abiertos.append(1), True)[1], avisar=lambda *a: avisos.append(a[0]))
    ok(hechos == 1 and abiertos == [] and avisos == [], "sin activarlo en Atlas, ni se abre ni se anuncia nada")
finally:
    fc.llamar = real
    perfil.pop("panel", None)
src8d = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fabrica_coach.py"), encoding="utf-8").read()
ok('ThreadingHTTPServer(("127.0.0.1", panel.PORT)' in src8d and 'origen not in permitidos' in src8d and "send_response(403)" in src8d, "el panel escucha solo en local y rechaza POST de otras webs")

# Prueba de punta a punta del 01-12: sin sesión de Claude Code, el coach veía el JSON en bruto.
crudo = '{"type":"result","is_error":true,"result":"Not logged in · Please run /login","usage":{"budget":0}}'
ok(fc.motivo_claude(crudo) == fc.SIN_SESION and "{" not in fc.SIN_SESION, "sin sesión de Claude Code, el coach lee qué hacer, no un JSON")
ok(fc.motivo_claude('{"result": "Límite de uso alcanzado"}') == "Claude Code: Límite de uso alcanzado" and fc.motivo_claude("algo raro").startswith("Claude Code falló"), "otros fallos, con su motivo y sin ruido")

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fabrica_coach.py"), encoding="utf-8").read()
ok('"--tools", ""' in src and '"--restricted"' in src and '"--strict-mcp-config"' in src, "Claude Code se lanza sin herramientas, restringido y sin MCP")
ok("instagram.com" not in src.lower() and "puente.py" in src and "KAIZEN" in src, "no toca Instagram; dice que no toca la Fábrica de FF360")

print("\nTodo en verde" if not fallos else f"\n{fallos} fallo(s)")
sys.exit(1 if fallos else 0)
