# Desenfoque de fondo por profundidad (10-12, de la búsqueda de técnicas de IA): el efecto "objetivo caro" sobre la
# toma hablada. Video Depth Anything (pequeño, local, GPU) da un mapa de profundidad estable entre fotogramas; lo que
# está cerca (tú) queda nítido y el fondo se desenfoca en degradado, así que los pies y el suelo cercano no se cortan
# como con una silueta. Lo llama montar.py cuando la ficha lleva "profundidad": {"desenfoque": 0-1}.
#   python fondo_profundidad.py entra.mp4 sale.mp4 [fuerza=0.6]
# Necesita el entorno ~/.venvs/ia (torch con CUDA) y el repo Video-Depth-Anything en ~/herramientas/ia.
import subprocess, sys, json, pathlib
import numpy as np, cv2, torch

ENTRA, SALE = sys.argv[1], sys.argv[2]
FUERZA = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
VDA = pathlib.Path.home() / 'herramientas/ia/Video-Depth-Anything'
sys.path.insert(0, str(VDA))
from video_depth_anything.video_depth import VideoDepthAnything

info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                  'stream=width,height,r_frame_rate', '-of', 'json', ENTRA],
                                 capture_output=True, text=True).stdout)['streams'][0]
W, H = info['width'], info['height']
num, den = map(int, info['r_frame_rate'].split('/'))
FPS = num / den

def frames(w, h):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', ENTRA, '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                          '-vf', f'scale={w}:{h}', '-'], stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)

# 1. profundidad a baja resolución (el modelo trabaja a 518 de todos modos): 30 s caben en memoria
pequenos = np.stack(list(frames(360, 640)))
m = VideoDepthAnything(encoder='vits', features=64, out_channels=[48, 96, 192, 384])
m.load_state_dict(torch.load(VDA / 'checkpoints/video_depth_anything_vits.pth', map_location='cpu', weights_only=True), strict=True)
m = m.to('cuda').eval()
prof, _ = m.infer_video_depth(pequenos, FPS, input_size=518, device='cuda', fp32=False)
del m, pequenos
torch.cuda.empty_cache()
prof = np.asarray(prof, np.float16)   # disparidad relativa, más alto = más cerca; float16 para no llenar la memoria (10-12)

# 2. foco = la profundidad donde estás TÚ, no lo más cercano: en un plano abierto lo más cercano es el suelo de
# delante, y enfocarlo te desenfocaba a ti (primera prueba, 10-12). La silueta sale del mismo segmentador que usa
# "detras" (MediaPipe selfie); sin persona en el fotograma, se enfoca lo más cercano.
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
SELFIE = pathlib.Path(__file__).resolve().parent.parent / 'modelos/selfie_segmenter.tflite'
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=BaseOptions(model_asset_path=str(SELFIE)), running_mode=vision.RunningMode.VIDEO,
    output_confidence_masks=True))
pequenos = np.stack(list(frames(360, 640)))
pers = np.zeros((len(prof), 640, 360), np.uint8)   # 0-255, para no llenar la memoria
foco = np.zeros(len(prof), np.float32)
for i in range(len(prof)):
    r = seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(pequenos[i])),
                              int(i * 1000 / FPS))
    pm = r.confidence_masks[0].numpy_view().astype(np.float32)
    pm = pm[..., 0] if pm.ndim == 3 else pm
    pers[i] = (pm * 255).astype(np.uint8)
    sel = prof[i][pm > 0.5].astype(np.float32)
    foco[i] = np.median(sel) if sel.size > 200 else np.percentile(prof[i].astype(np.float32), 92)
del pequenos
for i in range(1, len(foco)):
    if abs(foco[i] - foco[i - 1]) < 0.25 * foco[i - 1]:   # sin salto de plano: suaviza; con corte, se reinicia
        foco[i] = 0.85 * foco[i - 1] + 0.15 * foco[i]

# 3. composición a resolución completa: nítido donde está cerca, desenfocado donde está lejos, en degradado
sigma = 4 + 14 * FUERZA
out = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                        '-r', f'{num}/{den}', '-i', '-', '-i', ENTRA, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264',
                        '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'copy', SALE],
                       stdin=subprocess.PIPE)
for i, f in enumerate(frames(W, H)):
    if i >= len(prof):
        break
    d = cv2.resize(prof[i].astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    # nítido en una franja alrededor de tu profundidad (como una lente: lo de mucho más lejos se emborrona; lo de
    # delante, menos), y tu silueta siempre nítida, con borde suave para que no se vea el recorte
    lejos = np.clip((foco[i] - d) / (0.5 * foco[i] + 1e-6) - 0.1, 0, 1)
    cerca = np.clip((d - foco[i]) / (1.2 * foco[i] + 1e-6), 0, 1)
    nitido = 1 - np.maximum(lejos, 0.5 * cerca)
    p = cv2.resize(pers[i], (W, H), interpolation=cv2.INTER_LINEAR)
    p = cv2.GaussianBlur(cv2.dilate((p > 127).astype(np.float32), np.ones((9, 9), np.uint8)), (0, 0), 5)
    nitido = cv2.GaussianBlur(np.maximum(nitido, p), (0, 0), 4)[..., None]
    borroso = cv2.GaussianBlur(f, (0, 0), sigma)
    out.stdin.write((f * nitido + borroso * (1 - nitido)).astype(np.uint8).tobytes())
out.stdin.close()
sys.exit(out.wait())
