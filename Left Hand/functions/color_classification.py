#!/usr/bin/python3
# coding=utf8
#2.AI视觉玩法/第1课 颜色分类(2.AI Vision Game/Lesson 1 Color Sorting)
import sys
import cv2
import time
import math
import signal
import threading
import numpy as np
from common import yaml_handle
from calibration.camera import Camera 


# 颜色分类(color sorting)
board = None
agc =None
target_color = 'None'
if sys.version_info.major == 2:
    print('Please run this program with python3!')
    sys.exit(0)


lab_data = None
def load_config():
    global lab_data
    lab_data = yaml_handle.get_yaml_data(yaml_handle.lab_file_path)

# 初始位置(initial position)
def init_move():
    agc.runAction('15_5_12345')
    set_rgb('None') 

range_rgb = {
    'red': (0, 0, 255),
    'blue': (255, 0, 0),
    'black': (0, 0, 0),
}

def setTargetColor(color):
    global target_color
    target_color = color
    return (True, ())

_stop = False
color_list = []
size = (640, 480)
__isRunning = False
detect_color = ''
start_pick_up = False
draw_color = range_rgb["black"]

# 变量重置(variable reset)
def reset(): 
    global _stop
    global color_list
    global target_color
    global start_pick_up
    
    _stop = False
    color_list = []
    target_color = 'None'
        

# app初始化玩法调用(app initialization program calling)
def init():
    load_config()
    reset()
    init_move()
    print("ColorDetect Init")

# app开始玩法调用(app starting program calling)
def start():
    global __isRunning
    global color_list
    __isRunning = True
    color_list = []
    print("ColorDetect Start")
 
# app停止玩法调用(app stop program calling)
def stop():
    global __isRunning
    __isRunning = False 
    init_move() 
    print("ColorDetect Stop")
       
# app退出玩法调用(app exit program calling)
def exit():
    global __isRunning
    __isRunning = False 
    init_move() 
    reset() 
    print("ColorDetect Exit")
    
    
#设置扩展板的RGB灯颜色使其跟要追踪的颜色一致(set the RGB light color on the expansion board to match the target color)
def set_rgb(color):
    if color == "red":
        board.set_rgb([[1, 255, 0, 0], [2, 255, 0, 0]])
    elif color == "blue":
        board.set_rgb([[1, 0, 0, 255], [2, 0, 0, 255]])
    else:
        board.set_rgb([[1, 0, 0, 0], [2, 0, 0, 0]])

# 找出面积最大的轮廓(find out the contour with the largest area)
# 参数为要比较的轮廓的列表(the parameter is a list of contours to compare)
def get_area_maxContour(contours):
    contour_area_temp = 0
    contour_area_max = 0
    area_max_contour = None

    for c in contours:  # 历遍所有轮廓(iterate through all the contours)
        contour_area_temp = math.fabs(cv2.contourArea(c))  # 计算轮廓面积(calculate contour area)
        if contour_area_temp > contour_area_max:
            contour_area_max = contour_area_temp
            if contour_area_temp > 300:  # 只有在面积大于300时，最大面积的轮廓才是有效的，以过滤干扰(only contours with an area greater than 300 are considered valid, with the largest area being selected to filter out interference)
                area_max_contour = c

    return area_max_contour, contour_area_max  # 返回最大的轮廓(return the largest contour)


# 机器人移动逻辑处理(robot movement logic processing)
def move():
    global _stop
    global __isRunning
    global detect_color
    global start_pick_up
    

    while True:
        if __isRunning:
            if detect_color != 'None' and start_pick_up:  # 检测到色块(a color block is detected)
                board.set_buzzer(1900, 0.1, 0.9, 1)# 设置蜂鸣器响0.1秒(set the buzzer to emit for 0.1 seconds)
                set_rgb(detect_color) # 设置扩展板上的彩灯与检测到的颜色一样(set the color light on the expansion board to match the detected color)
                
                if detect_color == 'red' :  # 检测到红色,则抓取小球放到右边(red is detected, grasp the ball and place it to the right)
                    time.sleep(2)   
                    agc.runAction('18_right_move')
                                       
                else:                      # 检测到蓝色，则抓取小球放到左边(blue is detected, grasp the ball and place it to the left)
                    time.sleep(2)   
                    agc.runAction('17_left_move')
                    
                #_stop = True
                detect_color = 'None'
                start_pick_up = False
                set_rgb(detect_color)
                
            else:
                time.sleep(0.01)
        else:
            if _stop:
                init_move()  # 回到初始位置(return to initial position)
                time.sleep(1.5)               
            time.sleep(0.01)

# 运行子线程(run sub-thread)
threading.Thread(target=move, args=(), daemon=True).start()

# 机器人图像处理(robot image processing)
def run(img):
    global __isRunning
    global start_pick_up
    global detect_color, draw_color, color_list

    img_copy = img.copy()

    if not __isRunning:  # 检测是否开启玩法，没有开启则返回原图像(detect whether start the game, return the original image if the game is not starting)
        return img 
    
    frame_resize = cv2.resize(img_copy, size, interpolation=cv2.INTER_NEAREST)
    frame_gb = cv2.GaussianBlur(frame_resize, (3, 3), 3)
    
    frame_lab = cv2.cvtColor(frame_gb, cv2.COLOR_BGR2LAB)  # 将图像转换到LAB空间(convert the image to LAB space)

    color_area_max = None
    max_area = 0
    if not start_pick_up:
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
                areaMaxContour, area_max = get_area_maxContour(contours)  # 找出最大轮廓(find out the largest contour)
                if areaMaxContour is not None:
                    if area_max > max_area:  # 找最大面积(find the largest area)
                        max_area = area_max
                        color_area_max = i
                        areaMaxContour_max = areaMaxContour

        if max_area > 2500:  # 有找到最大面积(the largest area is found)
            (center_x, center_y), radius = cv2.minEnclosingCircle(areaMaxContour_max)  # 获取最小外接圆(get the minimum bounding circumcircle)
            cv2.circle(img, (int(center_x), int(center_y)), int(radius), range_rgb[color_area_max], 2)
            
            if not start_pick_up:
                if color_area_max == 'red':  # 红色最大(red is the largest area)
                    color = 1
                elif color_area_max == 'blue':  # 蓝色最大(blue is the largest area)
                    color = 2
                else:
                    color = 0
                color_list.append(color)

                if len(color_list) == 50:  # 多次判断(determine for multiple times)
                    # 取平均值(take average value)
                    color = np.mean(np.array(color_list))
                    color_list = []
                    start_pick_up = True
                    if color == 1:
                        detect_color = 'red'
                        draw_color = range_rgb["red"]
                    elif color == 2:
                        detect_color = 'blue'
                        draw_color = range_rgb["blue"]
                    else:
                        start_pick_up = False
                        detect_color = 'None'
                        draw_color = range_rgb["black"]
        else:
            if not start_pick_up:
                detect_color = 'None'
                draw_color = range_rgb["black"]
    
    cv2.putText(img, "Color: " + detect_color, (10, img.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 1, draw_color, 2) # 把检测到的颜色打印在画面上(print the detected color to the screen)

    return img

#关闭前处理(process before closing)
def manual_stop(signum, frame):
    global __isRunning
    
    print('关闭中...')
    set_rgb('None')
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
    target_color = ('red', 'blue')
    signal.signal(signal.SIGINT, manual_stop)
    while __isRunning:
        img = camera.frame
        if img is not None:
            frame = img.copy()
            Frame = run(frame)  
            result_image = cv2.resize(Frame, (320, 240)) # 画面缩放到320*240(resize the image to 320*240)
            cv2.imshow('color_classification', result_image)
            key = cv2.waitKey(1)
            if key == 27:
                break
        else:
            time.sleep(0.01)
    camera.camera_close()
    cv2.destroyAllWindows()

