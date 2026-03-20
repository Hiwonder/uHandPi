#!/usr/bin/python3
# coding=utf8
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

detect_color = 'None'  # 定义全局变量
buzzer_triggered = False  # 添加标记，用于跟踪蜂鸣器是否已被触发
# 颜色检测(color detection)
range_rgb = {
    'red': (0, 0, 255),
    'black': (0, 0, 0),   
}

# 找出面积最大的轮廓(find out the contour with the largest area)
# 参数为要比较的轮廓的列表(the parameter is a list of contours to be compared)
def getAreaMaxContour(contours):
    contour_area_temp = 0
    contour_area_max = 0
    areaMaxContour = None

    for c in contours:  # 历遍所有轮廓(iterate through all contours)
        contour_area_temp = math.fabs(cv2.contourArea(c))  # 计算轮廓面积(calculate contour area)
        if contour_area_temp > contour_area_max:
            contour_area_max = contour_area_temp
            if contour_area_temp > 50:  # 只有在面积大于50时，最大面积的轮廓才是有效的，以过滤干扰(only contours with an area greater than 50 are considered valid, and among them, the contour with the maximum area is selected to filter out interference)
                areaMaxContour = c

    return areaMaxContour, contour_area_max  # 返回最大的轮廓(return the contour with the maximal area)


lab_data = None
def load_config():
    global lab_data
    
    lab_data = yaml_handle.get_yaml_data(yaml_handle.lab_file_path)

load_config()

size = (320, 240)
def run(img):
    global buzzer_triggered  # 使用全局变量
    detect_color = 'None'  
    draw_color = range_rgb["black"]
    
    img_copy = img.copy()
    img_h, img_w = img.shape[:2]

    frame_resize = cv2.resize(img_copy, size, interpolation=cv2.INTER_NEAREST)
    frame_gb = cv2.GaussianBlur(frame_resize, (3, 3), 3)
    frame_lab = cv2.cvtColor(frame_gb, cv2.COLOR_BGR2LAB)

    frame_mask = cv2.inRange(frame_lab,
                             (lab_data['red']['min'][0], lab_data['red']['min'][1], lab_data['red']['min'][2]),
                             (lab_data['red']['max'][0], lab_data['red']['max'][1], lab_data['red']['max'][2]))
    eroded = cv2.erode(frame_mask, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)))
    dilated = cv2.dilate(eroded, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)))
    contours = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[-2]
    areaMaxContour, area_max = getAreaMaxContour(contours)
    
    if areaMaxContour is not None and area_max > 200:
        if not buzzer_triggered:
            board.set_buzzer(1900, 0.1, 0.2, 1)  # Trigger the buzzer
            buzzer_triggered = True  # 更新状态为已触发

        ((centerX, centerY), radius) = cv2.minEnclosingCircle(areaMaxContour)
        centerX = int(misc.map(centerX, 0, size[0], 0, img_w))
        centerY = int(misc.map(centerY, 0, size[1], 0, img_h))
        radius = int(misc.map(radius, 0, size[0], 0, img_w))            
        detect_color = 'red'
        draw_color = range_rgb["red"]
        cv2.putText(img, "Color: " + detect_color, (10, img.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.65, draw_color, 2)
        cv2.circle(img, (centerX, centerY), radius, draw_color, 2)
    else:
        buzzer_triggered = False  # 没有检测到颜色，重置蜂鸣器触发标记

    return img


if __name__ == '__main__':
    from common.ros_robot_controller_sdk import Board
    from common.action_group_controller import ActionGroupController
    board = Board()
    agc = ActionGroupController(board)

    camera = Camera()
    camera.camera_open(correction=True)  # 开启畸变矫正, 默认不开启
    while True:
        img = camera.frame
        if img is not None:
            frame = img.copy()
            Frame = run(frame)  # Make sure run() is defined and imported appropriately
            result_image = cv2.resize(Frame, (320, 240))  # Resize image to 320x240
            cv2.imshow('color_tracking', result_image)
            key = cv2.waitKey(1)
            if key == 27:  # Exit on ESC key
                break
        else:
            time.sleep(0.01)
    
    camera.camera_close()
    cv2.destroyAllWindows()