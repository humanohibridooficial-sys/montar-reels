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

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fabrica_coach.py"), encoding="utf-8").read()
ok('"--tools", ""' in src and '"--restricted"' in src and '"--strict-mcp-config"' in src, "Claude Code se lanza sin herramientas, restringido y sin MCP")
ok("instagram.com" not in src.lower() and "puente.py" in src and "KAIZEN" in src, "no toca Instagram; dice que no toca la Fábrica de FF360")

print("\nTodo en verde" if not fallos else f"\n{fallos} fallo(s)")
sys.exit(1 if fallos else 0)
