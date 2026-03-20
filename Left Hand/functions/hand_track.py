#!/usr/bin/python3
# coding=utf8
# 手掌追踪程序 (Palm Tracking with Servo Control)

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
from common.transform import vector_2d_angle


# 初始化全局变量 (Initialize global variables)
board = None
agc = None
hand_detector = None
servo_6 = 1500
enable_buzzer = True
not_detected_count = 0
dx = 10
target_detected = False
lab_data = None
palm_center_x = -1
palm_center_y = -1
size = (640, 480)
__isRunning = False

# PID控制器用于舵机6的角度调整 (PID controller for adjusting servo 6 angle)
servo6_pid = PID(P=0.04, I=0.03, D=0.003)

# 手势识别相关变量 (Gesture Recognition Variables)
gesture = None
mp_drawing = mp.solutions.drawing_utils
hand_recognizer = mp.solutions.hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_tracking_confidence=0.05,
    min_detection_confidence=0.4
)

# 初始位置 (Initial position)
def init_move():
    agc.runAction('15_5_12345')  # 初始化位置的动作组 (Action group for initial position)

def load_config():
    """加载配置文件 (Load configuration file)"""
    global lab_data
    lab_data = yaml_handle.get_yaml_data(yaml_handle.lab_file_path)

def reset():
    """重置变量 (Reset variables)"""
    global palm_center_x, palm_center_y, target_detected
    target_detected = False
    palm_center_x = -1
    palm_center_y = -1

def init():
    """程序初始化 (Program initialization)"""
    load_config()
    reset()
    init_move()
    print("PalmTracking and GestureRecognition Init")

def start():
    """启动程序 (Start program)"""
    global __isRunning
    reset()
    __isRunning = True
    print("PalmTracking and GestureRecognition Start")

def stop():
    """停止程序 (Stop program)"""
    global __isRunning
    __isRunning = False 
    reset()
    init_move()   
    print("PalmTracking and GestureRecognition Stop")

def exit_program():
    """退出程序 (Exit program)"""
    global __isRunning
    init_move()
    __isRunning = False
    reset()
    print("PalmTracking and GestureRecognition Exit")

def get_hand_landmarks(img, landmarks):
    """
    将landmarks从medipipe的归一化输出转为像素坐标 (Convert landmarks from normalized output of Mediapipe to pixel coordinates)
    :param img: 像素坐标对应的图片 (The image corresponding to pixel coordinates)
    :param landmarks: 归一化的关键点 (Normalized keypoints)
    :return:
    """
    h, w, _ = img.shape
    landmarks = [(lm.x * w, lm.y * h) for lm in landmarks]
    return np.array(landmarks)

def hand_angle(landmarks):
    """
    计算各个手指的弯曲角度 (Calculate the bending angle of each finger)
    :param landmarks: 手部关键点 (Hand key points)
    :return: 各个手指的角度 (Angles of each finger)
    """
    angle_list = []
    # 大拇指
    angle_ = vector_2d_angle(landmarks[3] - landmarks[4], landmarks[0] - landmarks[2])
    angle_list.append(angle_)
    # 食指
    angle_ = vector_2d_angle(landmarks[0] - landmarks[6], landmarks[7] - landmarks[8])
    angle_list.append(angle_)
    # 中指
    angle_ = vector_2d_angle(landmarks[0] - landmarks[10], landmarks[11] - landmarks[12])
    angle_list.append(angle_)
    # 无名指
    angle_ = vector_2d_angle(landmarks[0] - landmarks[14], landmarks[15] - landmarks[16])
    angle_list.append(angle_)
    # 小拇指
    angle_ = vector_2d_angle(landmarks[0] - landmarks[18], landmarks[19] - landmarks[20])
    angle_list.append(angle_)
    angle_list = [abs(a) for a in angle_list]
    return angle_list

def h_gesture(angle_list):
    """
    通过二维特征确定手指所摆出的手势 (Determine the hand gesture displayed by fingers using 2D features)
    :param angle_list: 各个手指弯曲的角度 (Bending angle of each finger)
    :return : 手势名称字符串 (Gesture name string)
    """
    thr_angle = 65.0
    thr_angle_thumb = 53.0
    thr_angle_s = 49.0
    gesture_str = "none"
    if (angle_list[0] < thr_angle_s) and (angle_list[1] < thr_angle_s) and (angle_list[2] < thr_angle_s) and \
         (angle_list[3] < thr_angle_s) and (angle_list[4] < thr_angle_s):
        gesture_str = "five"
    else:
        gesture_str = "none"
    return gesture_str

def run_gesture_recognition(img):
    """手势识别处理函数 (Gesture recognition processing function)"""
    global gesture
    img_copy = img.copy()
    frame_resize = cv2.resize(img_copy, size, interpolation=cv2.INTER_NEAREST)
    frame_gb = cv2.GaussianBlur(frame_resize, (3, 3), 3)
    frame_rgb = cv2.cvtColor(frame_gb, cv2.COLOR_BGR2RGB)
    
    gesture = "none"
    results = hand_recognizer.process(frame_rgb)
    result_image = frame_rgb.copy()
    if results is not None and results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_drawing.draw_landmarks(
                result_image,
                hand_landmarks,
                mp.solutions.hands.HAND_CONNECTIONS)
            landmarks = get_hand_landmarks(img_copy, hand_landmarks.landmark)
            angle_list = hand_angle(landmarks)
            gesture = h_gesture(angle_list)
            cv2.putText(result_image, gesture, (10, img.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
    
    result_image = cv2.cvtColor(result_image, cv2.COLOR_RGB2BGR)
    return result_image

def get_palm_center(landmarks, img_shape):
    """
    获取手掌中心坐标 (Get the palm center coordinates)
    :param landmarks: 手部关键点 (Hand landmarks)
    :param img_shape: 图像尺寸 (Image dimensions)
    :return: 手掌中心的像素坐标 (Palm center pixel coordinates)
    """
    h, w, _ = img_shape
    # 使用手腕点（landmark 0）作为手掌中心 (Use wrist landmark (0) as the palm center)
    wrist = landmarks[0]
    return int(wrist.x * w), int(wrist.y * h)

def move_servo():
    """舵机控制逻辑处理 (Servo control logic processing)"""
    global __isRunning
    global servo_6, dx, target_detected, palm_center_x
    
    img_w = size[0]
    while True:
        if __isRunning:
            if target_detected and palm_center_x != -1:
                # PID控制舵机6以调整到手掌位置 (PID control servo 6 to adjust to palm position)
                servo6_pid.SetPoint = img_w / 2.0
                servo6_pid.update(palm_center_x)
                servo_6 += int(servo6_pid.output)
    
                # 限制舵机角度范围 (Limit servo angle range)
                servo_6 = max(800, min(2200, servo_6))
                board.pwm_servo_set_position(0.01, [[6, 3000 - servo_6]])
                time.sleep(0.01)
            else:
                time.sleep(0.01)
        else:
            time.sleep(0.01)

def gesture_control():
    """基于手势控制的舵机和追踪逻辑 (Servo and tracking logic based on gesture control)"""
    global __isRunning, gesture, target_detected, palm_center_x, palm_center_y,enable_buzzer, not_detected_count

    while True:
        if __isRunning:
            if gesture == 'five':
                if enable_buzzer:
                        board.set_buzzer(1900,0.1,0.9,1)
                        enable_buzzer = False
                not_detected_count = 0
                pass 
            else:
                not_detected_count += 1
                if not_detected_count == 10:
                    enable_buzzer = True
                reset()
        time.sleep(0.1)

def run_palm_tracking(img):
    """手掌检测处理函数，仅当识别到特定手势时进行追踪 (Palm detection processing function, only track when specific gesture is recognized)"""
    global target_detected, palm_center_x, palm_center_y, gesture

    if gesture != 'five':
        return img.copy()

    img_copy = img.copy()
    frame_resize = cv2.resize(img_copy, size, interpolation=cv2.INTER_NEAREST)
    frame_rgb = cv2.cvtColor(frame_resize, cv2.COLOR_BGR2RGB)

    results = hand_detector.process(frame_rgb)
    result_image = frame_rgb.copy()
    target_detected = False
    palm_center_x = -1
    palm_center_y = -1

    if results and results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            # 绘制手部关键点连接 (Draw hand landmarks connections)
            mp.solutions.drawing_utils.draw_landmarks(
                result_image,
                hand_landmarks,
                mp.solutions.hands.HAND_CONNECTIONS)
            landmarks = hand_landmarks.landmark
            x, y = get_palm_center(landmarks, img.shape)
            palm_center_x, palm_center_y = x, y
            target_detected = True
            # 在图像上标记手掌中心 (Mark the palm center on the image)
            cv2.circle(result_image, (x, y - 110), 10, (0, 255, 0), -1)
            cv2.putText(result_image, "Palm", (x + 10, y - 100), cv2.FONT_HERSHEY_SIMPLEX, 
                        0.5, (255, 0, 0), 2)

    result_image = cv2.cvtColor(result_image, cv2.COLOR_RGB2BGR)
    return result_image 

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

    # 初始化手掌检测 (Initialize palm detection)
    hand_detector = mp.solutions.hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_tracking_confidence=0.5,
        min_detection_confidence=0.5
    )

    # 启动手势控制线程 (Start gesture control thread)
    threading.Thread(target=gesture_control, args=(), daemon=True).start()

    # 启动舵机控制线程 (Start servo control thread)
    threading.Thread(target=move_servo, args=(), daemon=True).start()

    start()
    camera = Camera()
    camera.camera_open(correction=True)  # 启用畸变校正 (Enable distortion correction)
    signal.signal(signal.SIGINT, manual_stop)

    while __isRunning:
        img = camera.frame
        if img is not None:
            frame = img.copy()

            # 先进行手势识别
            processed_frame_gesture = run_gesture_recognition(frame)

            # 根据手势决定是否进行手掌追踪
            processed_frame_palm = run_palm_tracking(frame)

            # 合并两个处理后的图像
            result_image = cv2.addWeighted(processed_frame_gesture, 0.5, processed_frame_palm, 0.5, 0)

            # 缩放图像以适应显示窗口
            result_image = cv2.resize(result_image, (320, 240))  # 画面缩放到320*240 (Resize the image to 320x240)
            cv2.imshow('PalmTracking and GestureRecognition', result_image)

            key = cv2.waitKey(1)
            if key == 27:  # 按下ESC键退出 (Press ESC key to exit)
                break
        else:
            time.sleep(0.01)

    camera.camera_close()
    cv2.destroyAllWindows()
    exit_program()
