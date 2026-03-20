#!/usr/bin/python3
# coding=utf8
#2.AI视觉玩法/第2课 颜色追踪(2.AI Vision Game/Lesson 2 Color Tracking)
import sys
import cv2
import time
import math
import signal
import threading
import numpy as np
from common import yaml_handle
from common.pid import PID
from common import misc
from calibration.camera import Camera 


# 颜色追踪(color tracking)
board = None
agc =None

if sys.version_info.major == 2:
    print('Please run this program with python3!')
    sys.exit(0)

servo6_pid = PID(P=0.03, I=0.03, D=0.003)
servo_6 = 1500
lab_data = None

def load_config():
    global lab_data
    lab_data = yaml_handle.get_yaml_data(yaml_handle.lab_file_path)

# 初始位置(initial position)
def init_move():
    agc.runAction('15_5_12345')
    
range_rgb = {
    'red': (0, 0, 255),
    'green': (0, 255, 0),
    'blue': (255, 0, 0),
    'black': (0, 0, 0),
}
def setTargetColor(color):
    global target_color

    target_color = color
    return (True, ())


color_radius = 0
color_center_x = -1
color_center_y = -1

size = (640, 480)
target_color = ""
__isRunning = False


#设置扩展板的RGB灯颜色使其跟要追踪的颜色一致(set the RGB light color on the expansion board to match the target color)
def set_rgb(color):
    if color == "red":
        board.set_rgb([[1, 255, 0, 0], [2, 255, 0, 0]])
    elif color == "green":
        board.set_rgb([[1, 0, 255, 0], [2, 0, 255, 0]])
    elif color == "blue":
        board.set_rgb([[1, 0, 0, 255], [2, 0, 0, 255]])
    else:
        board.set_rgb([[1, 0, 0, 0], [2, 0, 0, 0]])

# 变量重置(variable reset)
def reset():
    global color_radius, target_color
    global color_center_x, color_center_y
    
    target_color = ''
    color_radius = 0
    color_center_x = -1
    color_center_y = -1
   

# app初始化玩法调用(app initialization program calling)
def init():
    load_config()
    reset()
    init_move()
    print("ColorTracking Init")
    
# app开始玩法调用(app starting program calling)
def start():
    global __isRunning
    reset()
    __isRunning = True
    print("ColorTracking Start")
    
    
# app停止玩法调用(app stop program calling)
def stop():
    global __isRunning
    __isRunning = False 
    reset()
    init_move()   
    print("ColorTracking Stop")
    
# app退出玩法调用(app exit program calling)
def exit():
    global __isRunning
    init_move()
    __isRunning = False
    reset()
    set_rgb('None')
    print("ColorTracking Exit")

# 找出面积最大的轮廓(find out the contour with the largest area)
# 参数为要比较的轮廓的列表(the parameter is a list of contours to compare)
def getAreaMaxContour(contours):
    contour_area_temp = 0
    contour_area_max = 0
    areaMaxContour = None
    for c in contours:  # 历遍所有轮廓(iterate through all contours)
        contour_area_temp = math.fabs(cv2.contourArea(c))  # 计算轮廓面积(calculate contour area)
        if contour_area_temp > contour_area_max:
            contour_area_max = contour_area_temp
            if contour_area_temp > 300:  # 只有在面积大于300时，最大面积的轮廓才是有效的，以过滤干扰(only contours with an area greater than 300 are considered valid, with the largest area being selected to filter out interference)
                areaMaxContour = c
    return areaMaxContour, contour_area_max  # 返回最大的轮廓(return the largest contour)

# 机器人移动逻辑处理(robot movement logic processing)
def move():
    global __isRunning
    global servo_6 , color_radius, color_center_x, color_center_y, target_color

    img_w = size[0]
    while True:
        if __isRunning:
            if color_center_x != -1 and color_center_y != -1:
                set_rgb(target_color[0]) # 设置扩展板上的彩灯与检测到的颜色一样(set the color light on the expansion board to match the detected color)
                # 手掌云台追踪(hand pan-tilt tracking)
                # 根据摄像头X轴坐标追踪(track based on the camera x-axis)
                if abs(color_center_x - img_w/2.0) < 15: # 移动幅度比较小，则不需要动(if the movement amplitude is relatively small, there is no need to move)
                    color_center_x = img_w/2.0
                servo6_pid.SetPoint = img_w/2.0    # 设定(set)
                servo6_pid.update(color_center_x)  # 当前(current)
                servo_6 += int(servo6_pid.output)  # 获取PID输出值(get PID output value)

                servo_6 = 800 if servo_6 < 800 else servo_6  # 设置舵机范围(set servo range)
                servo_6 = 2200 if servo_6 > 2200 else servo_6
                board.pwm_servo_set_position(0.01, [[6, 3000-servo_6]]) # 设置舵机移动(set servo movement)
                time.sleep(0.01)
                
        else:
            time.sleep(0.01)

# 运行子线程(run sub-thread)
threading.Thread(target=move, args=(), daemon=True).start()

# 机器人图像处理(robot image processing)
def run(img):
    global __isRunning
    global color_radius, color_center_x, color_center_y

    img_copy = img.copy()
    img_h, img_w = img.shape[:2]
    
    if not __isRunning:   # 检测是否开启玩法，没有开启则返回原图像(detect whether start the game, return the original image if the game is not starting)
        return img
        
    frame_resize = cv2.resize(img_copy, size, interpolation=cv2.INTER_NEAREST)
    frame_gb = cv2.GaussianBlur(frame_resize, (3, 3), 3)   
    frame_lab = cv2.cvtColor(frame_gb, cv2.COLOR_BGR2LAB)  # 将图像转换到LAB空间(convert the image to LAB space)
    area_max = 0
    areaMaxContour = 0
    for i in target_color:
        if i in lab_data:
            frame_mask = cv2.inRange(frame_lab,
                                         (lab_data[i]['min'][0],
                                          lab_data[i]['min'][1],
                                          lab_data[i]['min'][2]),
                                         (lab_data[i]['max'][0],
                                          lab_data[i]['max'][1],
                                          lab_data[i]['max'][2]))  #对原图像和掩模进行位运算(perform bitwise operation to original image and mask)
            opened = cv2.morphologyEx(frame_mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))  # 开运算(opening operation)
            closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))  # 闭运算(closing operation)
            contours = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[-2]  # 找出轮廓(find out contour)
            areaMaxContour, area_max = getAreaMaxContour(contours)  # 找出最大轮廓(find out the largest contour)

    if area_max > 1000:  # 有找到最大面积(the largest area is found)
        (center_x, center_y), radius = cv2.minEnclosingCircle(areaMaxContour)  # 获取最小外接圆(get the minimum bounding circumcircle)
        color_radius = int(misc.map(radius, 0, size[0], 0, img_w))
        color_center_x = int(misc.map(center_x, 0, size[0], 0, img_w))
        color_center_y = int(misc.map(center_y, 0, size[1], 0, img_h))
        if color_radius > 300:
            color_radius = 0
            color_center_x = -1
            color_center_y = -1
            return img
        
        cv2.circle(img, (color_center_x, color_center_y), color_radius, range_rgb[i], 2)
       

    else:
        color_radius = 0
        color_center_x = -1
        color_center_y = -1
            
    return img


#关闭前处理(process before closing)
def manual_stop(signum, frame):
    global __isRunning
    
    print('关闭中...')
    __isRunning = False
    init_move()  # 舵机回到初始位置(servo return to the initial position)
    set_rgb('None')

if __name__ == '__main__':
    from common.ros_robot_controller_sdk import Board
    from common.action_group_controller import ActionGroupController


    board = Board()
    agc = ActionGroupController(board)

    init()
    start()
    target_color = ('red',)
    
    camera = Camera()
    camera.camera_open(correction=True) # 开启畸变矫正,默认不开启(enable distortion correction, disabled by default)
    signal.signal(signal.SIGINT, manual_stop)

    while __isRunning:
        img = camera.frame
        if img is not None:
            frame = img.copy()
            Frame = run(frame)  
            result_image = cv2.resize(Frame, (320, 240)) # 画面缩放到320*240(resize the image to 320*240)
            cv2.imshow('color_tracking', result_image)
            key = cv2.waitKey(1)
            if key == 27:
                break
        else:
            time.sleep(0.01)
    camera.camera_close()
    cv2.destroyAllWindows()
