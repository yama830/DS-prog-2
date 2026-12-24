import time
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions,vision
from huggingface_hub import hf_hub_download

# gesture_recognizer.taskをhugginfaceからダウンロードする
model_path = hf_hub_download(
    repo_id='litert-community/MediaPipe-GestureRecognizer',
    filename='gesture_recognizer.task'
)

# 描画用のユーティリティとスタイルを取得
drawing_utils = vision.drawing_utils
drawing_styles = vision.drawing_styles
HAND_CONNECTIONS = vision.HandLandmarksConnections.HAND_CONNECTIONS

# GestureRecognizerの設定（最大2本の手を検出する）
options = vision.GestureRecognizerOptions(
    base_options=BaseOptions(model_asset_path=model_path),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=2
)

with vision.GestureRecognizer.create_from_options(options) as recognizer:

    # カメラをオープン
    cap = cv2.VideoCapture(0)
    last_timestamp_ms = 0

    while cap.isOpened():

        rat,frame = cap.read()

        if not rat:
            break

        # BGR -> RGBに変換して Mediapipe用のImageを作成
        rgb_frame = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

        # 単調増加するタイムスタンプ（ミリ秒）を生成
        timestamp_ms = int(time.monotonic() * 1000)
        if timestamp_ms <= last_timestamp_ms:
            timestamp_ms = last_timestamp_ms + 1
        last_timestamp_ms = timestamp_ms

        # ジェスチャーと骨格を推論
        result = recognizer.recognize_for_video(mp_image,timestamp_ms)

        # 検出された手ごとに骨格とラベルを描画する
        if result.hand_landmarks:
            # カメラフレームの高さ（height）と幅（width）を取得

            h,w,_ = frame.shape

            for i,landmarks in enumerate(result.hand_landmarks):
                # 手の21点の骨格と接続線を描画

                drawing_utils.draw_landmarks(
                    image=frame,
                    landmark_list=landmarks,
                    connections=HAND_CONNECTIONS,
                    landmark_drawing_spec=drawing_styles.get_default_hand_landmarks_style(),
                    connection_drawing_spec=drawing_styles.get_default_hand_connections_style(),
                )

                # ジェスチャー名と各スコアを取得
                gesture_text = ""
                if result.gestures and i < len(result.gestures) and result.gestures[i]:
                    top_gesture = result.gestures[i][0]
                    gesture_text = f"{top_gesture.category_name} ({top_gesture.score: .2f})"

                # 手首（0番）の少し上にテキストを表示
                wrist = landmarks[0]
                x, y = int(wrist.x * w), int(wrist.y * h) - 15
               
                cv2.putText(
                    frame,
                    gesture_text,
                    (max(10, x - 50),max(30,y)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0,255,0),
                    2,
                    cv2.LINE_AA,
                )
        cv2.imshow("Mediapipe gesture and hand landmarks",frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()