import cv2
import numpy as np

cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()

    if not ret:
        break

   #半分サイズに
    frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)

    #BGRのそれぞれの単色映像
    b_only = frame.copy()
    b_only[:, :, [1, 2]] = 0 #GreenとRedを0にする

    g_only = frame.copy()
    g_only[:,:,[0,2]]= 0 #BとGえお０にする

    r_only = frame.copy()
    r_only[:, :, [0, 1]] = 0 #BとGを0にする

    #映像を横に並べる
    top_row = cv2.hconcat([frame, r_only])
    botttom_row = cv2.hconcat([g_only, b_only])

    #上下に並べる
    combind = cv2.vconcat([top_row, botttom_row])

    #１つのウィンドウに
    cv2.imshow("RGB Channel in 1 Window", combind)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()