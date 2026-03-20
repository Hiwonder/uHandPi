#!/usr/bin/python3
# coding=utf8
#2.AI视觉玩法/第4课 剪刀石头布(2.AI Vision Game/Lesson 4 Scissors-Rock-Paper)
import sys
import cv2
import time
import math
import signal
import threading
import numpy as np
import mediapipe as mp
from calibration.camera import Camera 
from common.transform import vector_2d_angle

# 剪刀石头布(scissors-rock-paper)
board = None
agc =None


if sys.version_info.major == 2:
    print('Please run this program with python3!')
    sys.exit(0)
   
gesture = None
mp_drawing = mp.solutions.drawing_utils
hand_detector = mp.solutions.hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_tracking_confidence=0.05,
            min_detection_confidence=0.6
        )


# 初始位置(initial position)
def init_move():
    agc.runAction('15_5_12345')



size = (640, 480)
__isRunning = False
_stop = False


# app初始化调用(app initialization program calling)
def init():
    init_move()
    print("RockPaperScissors Init")
    
# app开始玩法调用(app starting program calling)
def start():
    global __isRunning
    __isRunning = True
    print("RockPaperScissors Start")
    
# app停止玩法调用(app stop program calling)
def stop():
    global __isRunning
    __isRunning = False 
    init_move()   
    print("RockPaperScissors Stop")

# app退出玩法调用(app exit program calling)
def exit():
    global __isRunning
    init_move()
    __isRunning = False
    print("RockPaperScissors Exit")

def get_hand_landmarks(img, landmarks):
    """
    将landmarks从medipipe的归一化输出转为像素坐标(convert landmarks from normalized output of Mediapipe to pixel coordinates)
    :param img: 像素坐标对应的图片(the image corresponding to pixel coordinates)
    :param landmarks: 归一化的关键点(normalized keypoints)
    :return:
    """
    h, w, _ = img.shape
    landmarks = [(lm.x * w, lm.y * h) for lm in landmarks]
    return np.array(landmarks)

def hand_angle(landmarks):
    """
    计算各个手指的弯曲角度(calculate the bending angle of each finger)
    :param landmarks: 手部关键点(hand key points)
    :return: 各个手指的角度(each finger angle)
    """
    angle_list = []
    # thumb 大拇指
    angle_ = vector_2d_angle(landmarks[3] - landmarks[4], landmarks[0] - landmarks[2])
    angle_list.append(angle_)
    # index 食指
    angle_ = vector_2d_angle(landmarks[0] - landmarks[6], landmarks[7] - landmarks[8])
    angle_list.append(angle_)
    # middle 中指
    angle_ = vector_2d_angle(landmarks[0] - landmarks[10], landmarks[11] - landmarks[12])
    angle_list.append(angle_)
    # ring 无名指
    angle_ = vector_2d_angle(landmarks[0] - landmarks[14], landmarks[15] - landmarks[16])
    angle_list.append(angle_)
    # pink 小拇指
    angle_ = vector_2d_angle(landmarks[0] - landmarks[18], landmarks[19] - landmarks[20])
    angle_list.append(angle_)
    angle_list = [abs(a) for a in angle_list]
    return angle_list

def h_gesture(angle_list):
    """
    通过二维特征确定手指所摆出的手势(determine the hand gesture displayed by fingers using 2D features)
    :param angle_list: 各个手指弯曲的角度(the bending angle of each finger)
    :return : 手势名称字符串(gesture name string)
    """
    thr_angle = 65.
    thr_angle_thumb = 53.
    thr_angle_s = 49.
    gesture_str = "none"
    if (angle_list[0] > thr_angle_thumb) and (angle_list[1] > thr_angle) and (angle_list[2] > thr_angle) and (
            angle_list[3] > thr_angle) and (angle_list[4] > thr_angle):
        gesture_str = "rock"
    elif (angle_list[0] > thr_angle_thumb) and (angle_list[1] < thr_angle_s) and (angle_list[2] < thr_angle_s) and (
            angle_list[3] > thr_angle) and (angle_list[4] > thr_angle):
        gesture_str = "scissors"
    elif (angle_list[0] < thr_angle_s) and (angle_list[1] < thr_angle_s) and (angle_list[2] < thr_angle_s) and (
            angle_list[3] < thr_angle_s) and (angle_list[4] < thr_angle_s):
        gesture_str = "paper"
    else:
        "none"
    return gesture_str

            
# 机器人移动逻辑处理(robot movement logic processing)
def move():
    global __isRunning, gesture
    global _stop
    
    while True:
        if __isRunning:
            if gesture == 'scissors' :  # 检测到剪刀,运行握拳动作组(scissor gesture is detected, run the fist action group)
                agc.runAction('0_0_0')
                                            
            elif gesture == 'rock' :  # 检测到石头,运行张开动作组(rock gesture is detected, run the opening action group)
                agc.runAction('15_5_12345')

            elif gesture == 'paper' :  # 检测到张开,运行剪刀动作组(opening gesture is detected, run scissor action group)
                agc.runAction('6_2_23')

            else :
                pass
            #_stop = True
        else:
            if _stop:
                init_move()  # 回到初始位置(return the initial position)
                #_stop = False
                time.sleep(1.5)               
            time.sleep(0.01)
            
# 运行子线程(run sub-thread)
threading.Thread(target=move, args=(), daemon=True).start()

# 机器人图像处理(robot image processing)
def run(img):
    global __isRunning
    global gesture, l_gesture
    img_copy = img.copy()

    if not __isRunning:  # 检测是否开启玩法，没有开启则返回原图像(detect whether start the game, return the original image if the game is not starting)
        return img 
    
    frame_resize = cv2.resize(img_copy, size, interpolation=cv2.INTER_NEAREST)
    frame_gb = cv2.GaussianBlur(frame_resize, (3, 3), 3)
    
    frame_rgb = cv2.cvtColor(frame_gb, cv2.COLOR_BGR2RGB)
    
    results = hand_detector.process(frame_rgb)
    result_image = frame_rgb.copy()
    if results is not None and results.multi_hand_landmarks:
        
        for hand_landmarks in results.multi_hand_landmarks:
            mp_drawing.draw_landmarks(
                result_image,
                hand_landmarks,
                mp.solutions.hands.HAND_CONNECTIONS)
            landmarks = get_hand_landmarks(img_copy, hand_landmarks.landmark)
            angle_list = (hand_angle(landmarks))
            gesture = (h_gesture(angle_list))
            cv2.putText(result_image, gesture, (10, img.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)

    result_image = cv2.cvtColor(result_image, cv2.COLOR_RGB2BGR)
    return  result_image 




#关闭前处理(process before closing)
def manual_stop(signum, frame):
    global __isRunning
    
    print('关闭中...')
    __isRunning = False
    init_move()  # 舵机回到初始位置(servo return to the initial position)

if __name__ == '__main__':
    from common.ros_robot_controller_sdk import Board
    from common.action_group_controller import ActionGroupController

    board = Board()
    agc = ActionGroupController(board)
    init()
    start()
    camera = Camera()
    camera.camera_open(correction=True) # 开启畸变矫正,默认不开启(enable distortion correction, disabled by default)
    signal.signal(signal.SIGINT, manual_stop)
    while __isRunning:
        img = camera.frame
        if img is not None:
            frame = img.copy()
            Frame = run(frame) 
               
            result_image = cv2.resize(Frame, (320, 240)) # 画面缩放到320*240(resize the image to 320*240)
            cv2.imshow('rock_paper_scissors', result_image)
            
            key = cv2.waitKey(1)
            if key == 27:
                break
        else:
            time.sleep(0.01)
    camera.camera_close()
    cv2.destroyAllWindows()

