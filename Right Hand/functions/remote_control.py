#!/usr/bin/python3
# coding=utf8
#手机APP机体遥控(APP remote control)
import sys
import os
import cv2
import math
import time
import threading
import queue

if sys.version_info.major == 2:
    print('Please run this program with python3!')
    sys.exit(0)
    
board = None     
agc =None

# 初始位置(initial position)
def init_move():
    agc.runAction('15_5_12345') 

# app初始化玩法调用(app initialization program calling)
def init():
    init_move()
    print("remote_control Init")
   
# app开始玩法调用(app starting program calling)
def start():
    print("remote_control Start")
    
# app停止玩法调用(app stop program calling)
def stop():
    init_move()   
    print("remote_control Stop")
    
# app退出玩法调用(app exit program calling)
def exit():
    init_move()
    print("remote_control Exit")

def run(img):
    return img