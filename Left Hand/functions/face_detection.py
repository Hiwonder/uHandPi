#!/usr/bin/python3
# coding=utf8
#2.AI视觉玩法/第3课 人脸检测(2.AI Vision Game/Lesson 3 Face Detection)
import sys
import cv2
import time
import signal
import threading
import mediapipe as mp
from calibration.camera import Camera 

# 人脸检测(face detection)
board = None
agc =None

if sys.version_info.major == 2:
    print('Please run this program with python3!')
    sys.exit(0)


mp_face_detection = mp.solutions.face_detection
mp_drawing = mp.solutions.drawing_utils
face_detection = mp_face_detection.FaceDetection() #阈值(threshold)

target_detected = False
servo_6 = 1500
dx = 20

# 初始位置(initial position)
def init_move():
    agc.runAction('15_5_12345')


__isRunning = False



# app初始化玩法调用(app initialization program calling)
def init():
    init_move()
    print("FaceDetection Init")

# app开始玩法调用(app starting program calling)
def start():
    global __isRunning
    __isRunning = True
    print("FaceDetection Start")
    
# app停止玩法调用(app stop program calling)
def stop():
    global __isRunning
    __isRunning = False 
    init_move()   
    print("FaceDetection Stop")
    
# app退出玩法调用(app exit program calling)
def exit():
    global __isRunning
    init_move()
    __isRunning = False
    print("FaceDetection Exit")
    
# 机器人移动逻辑处理(robot movement logic processing)
def move(detection):
    global __isRunning
    global target_detected , servo_6 , dx
    
    while True:
        if __isRunning:
            if target_detected :
                time.sleep(1)   
                data_1 = [2100, 950, 950, 950, 950]     #设置舵机运行角度(set servo running angle)
                data_2 = [950, 2100, 2100, 2100, 2100]

                board.pwm_servo_set_position(0.4, [[1, data_1[0]], [2, data_1[1]], [3, data_1[2]],
                                 [4, data_1[3]], [5, data_1[4]]]) 
                time.sleep(0.4)
                board.pwm_servo_set_position(0.4, [[1, data_2[0]], [2, data_2[1]], [3, data_2[2]],
                                 [4, data_2[3]], [5, data_2[4]]])
                time.sleep(0.4)
                board.pwm_servo_set_position(0.4, [[1, data_1[0]], [2, data_1[1]], [3, data_1[2]],
                                 [4, data_1[3]], [5, data_1[4]]]) 
                time.sleep(0.4)
                board.pwm_servo_set_position(0.4, [[1, data_2[0]], [2, data_2[1]], [3, data_2[2]],
                                 [4, data_2[3]], [5, data_2[4]]])
                time.sleep(0.4)
                target_detected  = False
            else:
                servo_6 += dx
                if servo_6 >= 2300:
                    dx = -10
                    servo_6 = 2300
                if servo_6 <= 700:
                    dx = 10
                    servo_6 = 700
                board.pwm_servo_set_position(0.05, [[6, servo_6]])             
                time.sleep(0.05)
                
        else:
            servo_6 = 1500
            time.sleep(0.01)



# 运行子线程(run sub-thread)
threading.Thread(target=move, args=(None,), daemon=True).start()
# 机器人图像处理(robot image processing)
def run(img):
    global target_detected 
    img.flags.writeable = False
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = face_detection.process(img)
    img.flags.writeable = True
    
    if __isRunning:
        if results.detections:
            for detection in results.detections:
                scores = list(detection.score)   
                if scores and scores[0] > 0.8:
                    mp_drawing.draw_detection(img, detection)
                    target_detected = True

    return cv2.cvtColor(img, cv2.COLOR_RGB2BGR)


#关闭前处理(process before closing)
def manual_stop(signum, frame):
    global __isRunning
    
    print('关闭中...')
    __isRunning = False
    init_move()  # 舵机回到初始位置(servo return the initial position)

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
            cv2.imshow('face_detection', result_image)
            
            key = cv2.waitKey(1)
            if key == 27:
                break
        else:
            time.sleep(0.01)
    camera.camera_close()
    cv2.destroyAllWindows()
