#!/usr/bin/python3
# coding=utf8
import sys
import os
import cv2
import time
import queue
import logging
import threading
import rpc_server
import mjpg_server
import numpy as np
from calibration.camera import Camera
from common.ros_robot_controller_sdk import Board
import functions.running as Running

# uHandPi主程序(uHandPi main program)
'''
----------------------------------------------------------
Version: --V1.0  2020/04/01
Author: waves
Note: right_hand
----------------------------------------------------------
'''
board = Board()
if sys.version_info.major == 2:
    print('Please run this program with python3!')
    sys.exit(0)
board.enable_reception()
QUEUE_RPC = queue.Queue(10)


def startTruckPi():
    global HWEXT, HWSONIC
    global voltage
    
    rpc_server.board = board
    rpc_server.set_board()
    rpc_server.QUEUE = QUEUE_RPC

    threading.Thread(target=rpc_server.startRPCServer,
                     daemon=True).start()  # rpc服务器(rpc server)
    threading.Thread(target=mjpg_server.startMjpgServer,
                     daemon=True).start()  # mjpg流服务器(mjpg stream server)
    
    loading_picture = cv2.imread('/home/pi/uhandpi/loading.jpg')
    cam = Camera()  # 相机读取(camera reading)
    #cam.camera_open()
    Running.cam = cam

    while True:
        
        time.sleep(0.03)
        # 执行需要在本线程中执行的RPC命令(execute RPC commands that need to be performed in this thread)
        while True:
            try:
                req, ret = QUEUE_RPC.get(False)
                event, params, *_ = ret
                ret[2] = req(params)  # 执行RPC命令(execute RPC command)
                event.set()
            except:
                break
        #####
        # 执行功能玩法程序：(execute function program)
        try:
            if Running.RunningFunc > 0 and Running.RunningFunc <= 9:
                #print('Running.RunningFunc=',Running.RunningFunc)
                if cam.frame is not None:
                    frame = cam.frame.copy()
                    img = Running.CurrentEXE().run(frame)
                    if Running.RunningFunc == 9:
                        mjpg_server.img_show = np.vstack((img, frame))
                    else:
                          mjpg_server.img_show = img
                        
                else:
                    mjpg_server.img_show = loading_picture
            else:
                mjpg_server.img_show = cam.frame
        except KeyboardInterrupt:
            print('RunningFunc1', Running.RunningFunc)
            break

if __name__ == '__main__':
    logging.basicConfig(level=logging.ERROR)
    startTruckPi()
