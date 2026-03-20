#!/usr/bin/python3
# coding=utf8
import sys
import time
import threading
import functions.remote_control as remote_control
import functions.color_classification as color_classification
import functions.color_tracking as color_tracking
import functions.face_detection as face_detection
import functions.rock_paper_scissors as rock_paper_scissors
import functions.gesture_recognition as gesture_recognition


RunningFunc = 0
LastHeartbeat = 0
cam = None

FUNCTIONS = {
    0: None,
    1: remote_control,          #遥控图传(remote control image transmission)
    2: color_classification,    # 颜色识别(color recognition)
    3: color_tracking,      # 颜色分拣(color sorting)
    4: face_detection,     # 人脸检测(face detection)
    5: rock_paper_scissors,    # 剪刀石头布(scissor-rock-paper)
    6: gesture_recognition,     # 手势识别(gesture recognition)
    
}

def doHeartbeat(tmp=()):
    global LastHeartbeat
    LastHeartbeat = time.time() + 15
    return (True, ())

def CurrentEXE():
    global RunningFunc
    
    if RunningFunc == 0:
        #print('RunningFunc2', RunningFunc)
        return FUNCTIONS[1]
    else:
        return FUNCTIONS[RunningFunc]

def loadFunc(newf):
    global RunningFunc
    new_func = newf[0]

    doHeartbeat()

    if new_func < 1 or new_func > 6:
        return (False,  sys._getframe().f_code.co_name + ": Invalid argument")
    else:
        try:
            
            if RunningFunc > 1:
                FUNCTIONS[RunningFunc].exit()
            RunningFunc = newf[0]
            cam.camera_close()
            cam.camera_open()
            if RunningFunc > 0:
                FUNCTIONS[RunningFunc].init()
        except Exception as e:
            print('error2', RunningFunc, e)
    return (True, (RunningFunc,))

def unloadFunc(tmp = ()):
    global RunningFunc
    if RunningFunc != 0 :
        FUNCTIONS[RunningFunc].exit()
        RunningFunc = 0
    cam.camera_close()
    return (True, (0,))

def getLoadedFunc(newf):
    global RunningFunc
    return (True, (RunningFunc,))

def startFunc(tmp):
    global RunningFunc
    FUNCTIONS[RunningFunc].start()
    return (True, (RunningFunc,))

def stopFunc(tmp):
    global RunningFunc
    FUNCTIONS[RunningFunc].stop()
    return (True, (RunningFunc,))

def heartbeatTask():
    global LastHeartbeat
    global RunningFunc
    while True:
        try:
            if LastHeartbeat < time.time():
                if RunningFunc != 0:
                    unloadFunc()
            time.sleep(0.1)
        except KeyboardInterrupt:
            print('error1')
            break

threading.Thread(target=heartbeatTask, daemon=True).start()
