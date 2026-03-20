#!/usr/bin/python3
# coding=utf8
import sys
import cv2
import time
import signal
import threading
import mediapipe as mp
from calibration.camera import Camera 
from common.ros_robot_controller_sdk import Board

board = Board()
# 人脸检测(face detection)
di_once = True
if sys.version_info.major == 2:
    print('Please run this program with python3!')
    sys.exit(0)

# 导入人脸识别模块(import human face detection module)
face = mp.solutions.face_detection
# 自定义人脸识别方法，最小的人脸检测置信度0.5(custom human face recognition method, the minimum human face detection confidence is 0.5)
face_detection = face.FaceDetection(min_detection_confidence=0.5)
di_once = True
detect_people = False
def buzzer():
    global detect_people
    
    global di_once
    if di_once:
        board.set_buzzer(1900, 0.3, 0.7, 1)
        di_once = False  # 响铃后将标志设为False
            
# 运行子线程(run sub-thread)
th = threading.Thread(target=buzzer)
th.daemon = True
th.start()

count = 0
size = (320, 240)
def run(img):
    global di_once
    img_copy = img.copy()
    img_h, img_w = img.shape[:2]

    # 将BGR图像转为RGB图像
    image_rgb = cv2.cvtColor(img_copy, cv2.COLOR_BGR2RGB)
    # 将每一帧图像传给人脸识别模块
    results = face_detection.process(image_rgb)
    
    # 如果检测到人脸
    if results.detections:
        for detection in results.detections:
            bboxC = detection.location_data.relative_bounding_box
            bbox = (int(bboxC.xmin * img_w), int(bboxC.ymin * img_h),  
                    int(bboxC.width * img_w), int(bboxC.height * img_h))
            cv2.rectangle(img, bbox, (0, 255, 0), 2)
        
        # 如果之前没有检测到人脸，则触发蜂鸣器
        if di_once:
            board.set_buzzer(1900, 0.3, 0.5, 1)
            di_once = False
    else:
        # 如果没有检测到人脸，重置蜂鸣器触发标志
        di_once = True

    return img
if __name__ == '__main__':
    from common.ros_robot_controller_sdk import Board
    from common.action_group_controller import ActionGroupController
    board = Board()
    camera = Camera()
    camera.camera_open(correction=True)  # 开启畸变矫正, 默认不开启
    while True:
        img = camera.frame
        if img is not None:
            frame = img.copy()
            Frame = run(frame)  # Make sure run() is defined and imported appropriately
            result_image = cv2.resize(Frame, (320, 240))  # Resize image to 320x240
            cv2.imshow('face_demo.py', result_image)
            key = cv2.waitKey(1)
            if key == 27:  # Exit on ESC key
                break
        else:
            time.sleep(0.01)
    
    camera.camera_close()
    cv2.destroyAllWindows()