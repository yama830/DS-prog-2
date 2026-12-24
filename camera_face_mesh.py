import time
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# 接続情報の取得
TESSELATION = vision.FaceLandmarksConnections.FACE_LANDMARKS_TESSELATION
CONTOURS = vision.FaceLandmarksConnections.FACE_LANDMARKS_CONTOURS

def draw_mesh(img,landmarks,connections,color,thickness=1):

    h,w,_ = img.shape

    for conn in connections:
        p1 = landmarks[conn.start]
        p2 = landmarks[conn.end]
        pt1 = (int(p1.x * w),int(p1.y * h))
        pt2 = (int(p2.x * w),int(p2.y * h))
        cv2.line(img,pt1,pt2,color,thickness)

# モデルの初期設定
base_opt = python.BaseOptions(model_asset_path="face_landmarker.task")
opt = vision.FaceLandmarkerOptions(
    base_options=base_opt,
    running_mode=vision.RunningMode.VIDEO,
    num_faces=1,
)

# カメラの読み込み
cap = cv2.VideoCapture(0)

with vision.FaceLandmarker.create_from_options(opt) as detector:
    while cap.isOpened():
        rat,frame = cap.read()
        if not rat:
            break

        rgb_img = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb_img)

        ts_ms = int(time.time() * 1000)
        res = detector.detect_for_video(mp_img,ts_ms)

        if res.face_landmarks:
            for face_lms in res.face_landmarks:
                # 細かい網目（薄いグレー）と輪郭（緑）を描画
                draw_mesh(frame,face_lms,TESSELATION,(200,200,200),1)
                draw_mesh(frame,face_lms,CONTOURS,(0,255,0),1) 

        cv2.imshow("Face Mesh",cv2.flip(frame,1))
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()