#!/usr/bin/python3
# coding=utf8
import os
import sys
import time
import logging
import threading
from common import yaml_handle
from werkzeug.wrappers import Request, Response
from werkzeug.serving import run_simple
from jsonrpc import JSONRPCResponseManager, dispatcher
import common.misc as Misc
from common.ros_robot_controller_sdk import Board
import functions.running as running
import functions.remote_control as remote_control
import functions.color_classification as color_classification
import functions.color_tracking as color_tracking
import functions.face_detection as face_detection
import functions.rock_paper_scissors as rock_paper_scissors
import functions.gesture_recognition as gesture_recognition
from common.action_group_controller import ActionGroupController
from common.ros_robot_controller_sdk import Board
board = Board()
AGC = ActionGroupController(board)

if sys.version_info.major == 2:
    print('Please run this program with python3!')
    sys.exit(0)

__RPC_E01 = "E01 - Invalid number of parameter!"
__RPC_E02 = "E02 - Invalid parameter!"
__RPC_E03 = "E03 - Operation failed!"
__RPC_E04 = "E04 - Operation timeout!"
__RPC_E05 = "E05 - Not callable"

HWSONAR = None
QUEUE = None


def set_board():
    remote_control.board = board
    color_classification.board = board
    color_tracking.board = board
    face_detection.board = board
    rock_paper_scissors.board = board
    gesture_recognition.board = board
    remote_control.agc = AGC
    color_classification.agc = AGC
    color_tracking.agc = AGC
    face_detection.agc = AGC
    rock_paper_scissors.agc = AGC
    gesture_recognition.agc = AGC
    deviation_data = yaml_handle.get_yaml_data(yaml_handle.Deviation_file_path)
    board.pwm_servo_set_position(0.3, [[1, 1500+deviation_data[str(1)]], [2, 1500+deviation_data[str(2)]], [3, 1500+deviation_data[str(3)]],
                                 [4, 1500+deviation_data[str(4)]], [5, 1500+deviation_data[str(5)]], [6, 1500+deviation_data[str(6)]]])
    #AGC.runAction('15_5_12345')
    board.set_buzzer(1900, 0.3, 0.7, 1)

@dispatcher.add_method
def map(x, in_min, in_max, out_min, out_max):
    return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min

@dispatcher.add_method
def SetServo(*args):
    new_args = None
    deviation_data = yaml_handle.get_yaml_data(yaml_handle.Deviation_file_path)
    print(args)
    new_args = args[3]+ deviation_data[str(6)]
    data = []
    data.append([args[2], new_args])
    print(data)
    use_times = args[0]
    board.pwm_servo_set_position(use_times / 1000.0, data)

        
@dispatcher.add_method
def SetSortColor (*target_color):
    return runbymainth(color_classification.setTargetColor, target_color)

@dispatcher.add_method
def SetTargetTrackingColor  (*target_color):
    return runbymainth(color_tracking.setTargetColor, target_color)

def runbymainth(req, pas):
    if callable(req):
        event = threading.Event()
        ret = [event, pas, None]
        QUEUE.put((req, ret))
        count = 0
        while ret[2] is None:
            time.sleep(0.01)
            count += 1
            if count > 200:
                break
        if ret[2] is not None:
            if ret[2][0]:
                return ret[2]
            else:
                return (False, __RPC_E03 + " " + ret[2][1])
        else:
            return (False, __RPC_E04)
    else:
        return (False, __RPC_E05)

@dispatcher.add_method
def LoadFunc(new_func = 0):
    return runbymainth(running.loadFunc, (new_func, ))

@dispatcher.add_method
def UnloadFunc():
    return runbymainth(running.unloadFunc, ())

@dispatcher.add_method
def StartFunc():
    return runbymainth(running.startFunc, ())

@dispatcher.add_method
def StopFunc():
    return runbymainth(running.stopFunc, ())

@dispatcher.add_method
def FinishFunc():
    return runbymainth(running.finishFunc, ())

@dispatcher.add_method
def Heartbeat():
    return runbymainth(running.doHeartbeat, ())

@dispatcher.add_method
def GetRunningFunc():
    return runbymainth("GetRunningFunc", ())
    return (True, (0,))


@Request.application
def application(request):
    dispatcher["echo"] = lambda s: s
    dispatcher["add"] = lambda a, b: a + b
    response = JSONRPCResponseManager.handle(request.data, dispatcher)

    return Response(response.json, mimetype='application/json')

def startRPCServer():
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)
    run_simple('', 9030, application)


@dispatcher.add_method
def RunAction(*args,**kwargs):
    ret = (True, (), 'RunAction')
    print("args",args)
    if len(args) == 0:
        return (False, __RPC_E01, 'RunAction')
    if args[0] == '0':
        runaction ="0_0_0"
    elif args[0] == '6':
        runaction ="6_2_23"
    elif args[0] == '15':
        runaction ="15_5_12345"
    try:
        threading.Thread(target=AGC.runAction, args=(runaction, )).start()
    except Exception as e:
        ret = (False, __RPC_E03, 'RunAction')

    return ret
if __name__ == '__main__':
    startRPCServer()
