# AIRCONTROL

**Controle seus slides no ar, só com a mão.**

O AIRCONTROL usa a webcam para reconhecer gestos da mão em tempo real e transforma esses gestos em comandos de teclado. Assim, você apresenta um seminário sem encostar no computador.

Projeto desenvolvido para a disciplina de Linguagem de Programação (Fatec Rio Claro), usando **MediaPipe** e **OpenCV**.

Demostração em video: 
https://github.com/user-attachments/assets/977f67f8-4820-4b71-9ffb-9b8d42b21752

---

## O que ele faz

| Gesto                                                         | Ação                         |
| ------------------------------------------------------------- | ---------------------------- |
| ☝️ Só o indicador levantado + mover a mão para a **direita**  | Avança o slide               |
| ☝️ Só o indicador levantado + mover a mão para a **esquerda** | Volta o slide                |
| ✊ Punho fechado por ~0,6 s                                   | Inicia a apresentação        |
| 🖐️ Mão aberta por ~2 s                                        | Encerra a apresentação (Esc) |

---

## Como funciona

```
Webcam → MediaPipe (21 pontos da mão) → regras do gesto → tecla simulada (PyAutoGUI)
```

1. A **câmera** é lida em uma thread separada, para o programa sempre processar o frame mais recente (menos atraso).
2. O **MediaPipe Hand Landmarker** encontra 21 pontos da mão em cada frame.
3. O código compara a posição das pontas dos dedos com as articulações para saber quais dedos estão levantados. Isso define o gesto: indicador, punho ou mão aberta.
4. A posição da mão passa por uma **média móvel** dos últimos frames, o que reduz o tremor.
5. Um **cooldown** evita que o mesmo movimento troque vários slides de uma vez.
6. O **PyAutoGUI** envia a tecla correspondente para a janela em foco.

---

## Instalação

Requisitos: Python 3.9 ou superior e uma webcam.

```bash
pip install -r requirements.txt
```

O arquivo `hand_landmarker.task` (modelo do MediaPipe) precisa estar na mesma pasta do script.

---

## Como usar

```bash
python rastreamento_v2.py
```

1. Abra sua apresentação e **clique na janela dos slides** (as teclas vão para a janela em foco).
2. Fique de frente para a câmera, com boa iluminação.
3. Faça os gestos da tabela acima.
4. Pressione **Esc** na janela do OpenCV para fechar o programa.

---

## Configurações

No início do arquivo `rastreamento_v2.py`:

| Variável                    | O que faz                                                                                     |
| --------------------------- | --------------------------------------------------------------------------------------------- |
| `COOLDOWN_SLIDE`            | Tempo mínimo entre duas trocas de slide (padrão: 0,7 s)                                       |
| `JANELA_SUAVIZACAO`         | Quantidade de frames na média móvel (padrão: 5)                                               |
| `TEMPO_PUNHO_INICIAR`       | Tempo com o punho fechado para iniciar (padrão: 0,6 s)                                        |
| `TEMPO_ABERTA_SAIR`         | Tempo com a mão aberta para encerrar (padrão: 2 s)                                            |
| `COOLDOWN_ACAO`             | Tempo mínimo entre iniciar e encerrar (padrão: 3 s)                                           |
| `APRESENTACAO_NO_NAVEGADOR` | `True` usa Ctrl+F5 (Google Slides / PowerPoint online); `False` usa F5 (PowerPoint instalado) |
| `limite_movimento`          | Distância que a mão precisa percorrer para trocar de slide                                    |

Se a câmera não abrir, troque o índice em `CameraThread(indice=1)` por `0`.

---

## Limitações

- Funciona melhor com boa iluminação e fundo sem muita bagunça.
- Reconhece apenas uma mão por vez.
- Em alguns notebooks, as teclas F precisam do **Fn** para funcionar como F1–F12.
- O comando vai para a janela em foco, então a janela dos slides precisa estar selecionada.

---

## Ideias futuras

- Controlar o mouse com o gesto de pinça.
- Calibração automática conforme a distância do usuário.
- Suporte a mais de uma mão e a outros aplicativos (vídeo, música).

---

## Tecnologias

- [Python](https://www.python.org/)
- [MediaPipe](https://ai.google.dev/edge/mediapipe)
- [OpenCV](https://opencv.org/)
- [PyAutoGUI](https://pyautogui.readthedocs.io/)
