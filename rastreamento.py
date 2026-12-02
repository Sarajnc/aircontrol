import threading
import time
from collections import deque

import cv2
import mediapipe as mp
import pyautogui

pyautogui.PAUSE = 0

COOLDOWN_SLIDE = 0.7        # segundos mínimos entre trocas de slide
JANELA_SUAVIZACAO = 5       # nº de frames na média móvel
TEMPO_PUNHO_INICIAR = 0.6   # segundos com punho fechado para apertar F5
TEMPO_ABERTA_SAIR = 2.0     # segundos com mão aberta para apertar Esc
COOLDOWN_ACAO = 3.0         # segundos mínimos entre F5/Esc

limite_movimento = 0.04
limite_retorno = 0.02

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

opcoes = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="hand_landmarker.task"),
    running_mode=RunningMode.VIDEO,
    num_hands=1,)

class CameraThread:
    def __init__(self, indice=1, largura=640, altura=480):
        self.cap = cv2.VideoCapture(indice, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, largura)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, altura)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self.frame = None
        self.id_frame = 0
        self.rodando = True
        self.lock = threading.Lock()
        threading.Thread(target=self._ler, daemon=True).start()

    def _ler(self):
        while self.rodando:
            ok, f = self.cap.read()
            if ok:
                with self.lock:
                    self.frame = f
                    self.id_frame += 1

    def ler(self):
        with self.lock:
            if self.frame is None:
                return 0, None
            return self.id_frame, self.frame.copy()

    def parar(self):
        self.rodando = False
        self.cap.release()


def dedos_estendidos(mao):
    """Retorna (indicador, médio, anelar, mindinho): True se o dedo está levantado."""
    return (
        mao[8].y < mao[6].y,
        mao[12].y < mao[10].y,
        mao[16].y < mao[14].y,
        mao[20].y < mao[18].y,)

def classificar(mao):
    d = dedos_estendidos(mao)
    if d == (True, False, False, False):
        return "indicador"
    if not any(d):
        return "punho"
    if all(d):
        return "aberta"
    return "outro"

posicao_inicial = None
estado = "aguardando"
historico_x = deque(maxlen=JANELA_SUAVIZACAO)
historico_y = deque(maxlen=JANELA_SUAVIZACAO)

gesto_anterior = "nenhum"
inicio_gesto = time.monotonic()
ultimo_acao = 0.0
ultimo_slide = 0.0

camera = CameraThread(indice=1)
ultimo_id = 0
ultimo_tempo = 0

with HandLandmarker.create_from_options(opcoes) as detector:
    while True:
        id_frame, imagem = camera.ler()

        if imagem is None or id_frame == ultimo_id:
            if cv2.waitKey(1) & 0xFF == 27:
                break
            continue
        ultimo_id = id_frame

        imagem = cv2.flip(imagem, 1)

        imagem_rgb = cv2.cvtColor(imagem, cv2.COLOR_BGR2RGB)
        imagem_mp = mp.Image(image_format=mp.ImageFormat.SRGB, data=imagem_rgb)

        tempo = int(time.monotonic() * 1000)
        if tempo <= ultimo_tempo:
            tempo = ultimo_tempo + 1
        ultimo_tempo = tempo

        resultado = detector.detect_for_video(imagem_mp, tempo)

        agora = time.monotonic()
        mao = resultado.hand_landmarks[0] if resultado.hand_landmarks else None
        gesto = classificar(mao) if mao else "nenhum"
        mensagem = "MAO NAO DETECTADA"

        if gesto != gesto_anterior:
            gesto_anterior = gesto
            inicio_gesto = agora

        tempo_gesto = agora - inicio_gesto

        if gesto != "indicador":
            historico_x.clear()
            historico_y.clear()
            posicao_inicial = None
            estado = "aguardando"

        if gesto == "indicador":
            mensagem = "GESTO ATIVO"

            x_bruto = (mao[5].x + mao[9].x + mao[13].x + mao[17].x) / 4
            y_bruto = (mao[5].y + mao[9].y + mao[13].y + mao[17].y) / 4

            historico_x.append(x_bruto)
            historico_y.append(y_bruto)
            x = sum(historico_x) / len(historico_x)
            y = sum(historico_y) / len(historico_y)

            if posicao_inicial is None:
                posicao_inicial = x

            em_cooldown = (agora - ultimo_slide) < COOLDOWN_SLIDE

            if estado == "aguardando":
                if em_cooldown:
                    posicao_inicial = x
                else:
                    deslocamento = x - posicao_inicial  # imagem espelhada

                    if deslocamento > limite_movimento:
                        mensagem = "AVANCAR SLIDE"
                        pyautogui.press("right")
                        ultimo_slide = agora
                        estado = "aguardando_retorno"

                    elif deslocamento < -limite_movimento:
                        mensagem = "VOLTAR SLIDE"
                        pyautogui.press("left")
                        ultimo_slide = agora
                        estado = "aguardando_retorno"

            elif estado == "aguardando_retorno":
                if abs(x - posicao_inicial) < limite_retorno:
                    estado = "aguardando"
                    posicao_inicial = x

            cv2.circle(
                imagem,
                (int(x * imagem.shape[1]), int(y * imagem.shape[0])),
                10,
                (0, 0, 255),
                -1,
            )

        elif gesto == "punho":
            mensagem = "PUNHO: INICIAR APRESENTACAO"
            if tempo_gesto >= TEMPO_PUNHO_INICIAR and (agora - ultimo_acao) >= COOLDOWN_ACAO:
                pyautogui.press("f5")
                ultimo_acao = agora
                mensagem = "APRESENTACAO INICIADA"

        elif gesto == "aberta":
            mensagem = "MAO ABERTA: SEGURE PARA SAIR"
            if tempo_gesto >= TEMPO_ABERTA_SAIR and (agora - ultimo_acao) >= COOLDOWN_ACAO:
                pyautogui.press("esc")
                ultimo_acao = agora
                mensagem = "APRESENTACAO ENCERRADA"

        elif gesto == "outro":
            mensagem = "GESTO INATIVO"

        cv2.putText(
            imagem, mensagem, (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2,)

        cv2.imshow("AIRCONTROL - Rastreamento", imagem)

        # Esc na janela do OpenCV também fecha o programa
        if cv2.waitKey(1) & 0xFF == 27:
            break

camera.parar()
cv2.destroyAllWindows()