#!/usr/bin/python3
# coding=utf8
# 人脸追踪程序 (Face Tracking with Servo Control)

import sys
import cv2
import time
import math
import signal
import threading
import numpy as np
import mediapipe as mp
from calibration.camera import Camera
from common.ros_robot_controller_sdk import Board
from common.action_group_controller import ActionGroupController
from common.pid import PID
from common import yaml_handle, misc

# 初始化全局变量 (Initialize global variables)
board = None
agc = None
face_detection = None
servo_6 = 1500
dx = 10
target_detected = False
target_color = ""
lab_data = None
color_radius = 0
color_center_x = -1
color_center_y = -1
size = (640, 480)
__isRunning = False

# PID控制器用于舵机6的角度调整 (PID controller for adjusting servo 6 angle)
servo6_pid = PID(P=0.02, I=0.02, D=0.003)

# 定义颜色范围用于RGB指示 (Define color range for RGB indication)
range_rgb = {
    'red': (0, 0, 255),
    'green': (0, 255, 0),
    'blue': (255, 0, 0),
    'black': (0, 0, 0),
}

def load_config():
    """加载配置文件 (Load configuration file)"""
    global lab_data
    lab_data = yaml_handle.get_yaml_data(yaml_handle.lab_file_path)

def init_move():
    """初始化伺服电机位置 (Initialize servo motor position)"""
    agc.runAction('15_5_12345')

def set_rgb(color):
    """设置扩展板上的RGB灯颜色 (Set RGB LED color on the expansion board)"""
    if color == "red":
        board.set_rgb([[1, 255, 0, 0], [2, 255, 0, 0]])
    elif color == "green":
        board.set_rgb([[1, 0, 255, 0], [2, 0, 255, 0]])
    elif color == "blue":
        board.set_rgb([[1, 0, 0, 255], [2, 0, 0, 255]])
    else:
        board.set_rgb([[1, 0, 0, 0], [2, 0, 0, 0]])

def reset():
    """重置变量 (Reset variables)"""
    global color_radius, target_color
    global color_center_x, color_center_y
    target_color = ''
    color_radius = 0
    color_center_x = -1
    color_center_y = -1

def init():
    """程序初始化 (Program initialization)"""
    load_config()
    reset()
    init_move()
    print("FaceTracking Init")

def start():
    """启动程序 (Start program)"""
    global __isRunning
    reset()
    __isRunning = True
    print("FaceTracking Start")

def stop():
    """停止程序 (Stop program)"""
    global __isRunning
    __isRunning = False 
    reset()
    init_move()   
    set_rgb('black')
    print("FaceTracking Stop")

def exit_program():
    """退出程序 (Exit program)"""
    global __isRunning
    init_move()
    __isRunning = False
    reset()
    set_rgb('black')
    print("FaceTracking Exit")

def getAreaMaxContour(contours):
    """获取最大区域的轮廓 (Get the contour with the largest area)"""
    contour_area_max = 0
    areaMaxContour = None
    for c in contours:
        contour_area = math.fabs(cv2.contourArea(c))
        if contour_area > contour_area_max and contour_area > 300:
            contour_area_max = contour_area
            areaMaxContour = c
    return areaMaxContour, contour_area_max

def find_target():
    global __isRunning
    global servo_6, dx, target_detected, color_center_x
    # TODO: 实现目标查找逻辑 (TODO: Implement target finding logic)
    pass

def move():
    """舵机控制逻辑处理 (Servo control logic processing)"""
    global __isRunning
    global servo_6, dx, target_detected, color_center_x

    img_w = size[0]
    while True:
        if __isRunning:
            if target_detected and color_center_x != -1:
                # 设置RGB灯为绿色，表示检测到目标 (Set RGB to green indicating target detected)
                set_rgb('green')
                
                # PID控制舵机6以调整到目标位置 (PID control servo 6 to adjust to target position)
                servo6_pid.SetPoint = img_w / 2.0
                servo6_pid.update(color_center_x)
                servo_6 += int(servo6_pid.output)

                # 限制舵机角度范围 (Limit servo angle range)
                servo_6 = max(800, min(2200, servo_6))
                board.pwm_servo_set_position(0.01, [[6, 3000 - servo_6]])
                time.sleep(0.01)
            else:
                # 未检测到目标，进行扫描 (Target not detected, perform scanning)
                set_rgb('red')
        else:
            time.sleep(0.01)

def run_face_detection(img):
    """人脸检测处理函数 (Face detection processing function)"""
    global target_detected, color_center_x, color_center_y

    img.flags.writeable = False
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = face_detection.process(img_rgb)
    img.flags.writeable = True
    img_output = img.copy()

    if __isRunning:
        if results.detections:
            for detection in results.detections:
                scores = list(detection.score)
                if scores and scores[0] > 0.8:
                    bbox = detection.location_data.relative_bounding_box
                    h, w, _ = img.shape
                    x = int(bbox.xmin * w + bbox.width * w / 2)
                    y = int(bbox.ymin * h + bbox.height * h / 2)
                    cv2.circle(img_output, (x, y), 180, (0, 255, 0), 2) 
                    target_detected = True
                    color_center_x = x
                    color_center_y = y
        else:
            target_detected = False
            color_center_x = -1
            color_center_y = -1

    return img_output

def manual_stop(signum, frame):
    """手动停止程序 (Manually stop program)"""
    stop()

if __name__ == '__main__':
    if sys.version_info.major == 2:
        print('请使用python3运行此程序! (Please use python3 to run this program!)')
        sys.exit(0)

    # 初始化硬件控制 (Initialize hardware control)
    board = Board()
    agc = ActionGroupController(board)
    init()

    # 初始化人脸检测 (Initialize face detection)
    mp_face_detection = mp.solutions.face_detection
    mp_drawing = mp.solutions.drawing_utils
    face_detection = mp_face_detection.FaceDetection(model_selection=0, min_detection_confidence=0.8)

    start()
    camera = Camera()
    camera.camera_open(correction=True)  # 启用畸变校正 (Enable distortion correction)
    signal.signal(signal.SIGINT, manual_stop)

    # 启动舵机控制线程 (Start servo control thread)
    threading.Thread(target=move, args=(), daemon=True).start()

    while __isRunning:
        img = camera.frame
        if img is not None:
            frame = img.copy()
            processed_frame = run_face_detection(frame)
            result_image = cv2.resize(processed_frame, (320, 240))
            cv2.imshow('FaceTracking', result_image)

            key = cv2.waitKey(1)
            if key == 27:  # 按下ESC键退出 (Press ESC key to exit)
                break
        else:
            time.sleep(0.01)

    camera.camera_close()
    cv2.destroyAllWindows()
    exit_program()
