import sys
import time
import signal
import threading
import ros_robot_controller_sdk as rrc

print('''
**********************************************************
********功能:幻尔科技树莓派扩展板，控制总线舵机转动(function:hiwonder raspberry pi expansion board, control the rotation of bus servo)**********
**********************************************************
----------------------------------------------------------
Official website:https://www.hiwonder.com
Online mall:https://hiwonder.tmall.com
----------------------------------------------------------
Tips:
 * 按下Ctrl+C可关闭此次程序运行，若失败请多次尝试！(press Ctrl+C to close the program, try multiple times if failed)
----------------------------------------------------------
''')
board = rrc.Board()
start = True

# 关闭前处理(process before closing)
def Stop(signum, frame):
    global start
    start = False
    print('关闭中...')

signal.signal(signal.SIGINT, Stop)

if __name__ == '__main__':
    while True:
        board.bus_servo_set_position(0.5, [[1, 0],[2, 0]])
        time.sleep(0.5)
        board.bus_servo_set_position(2, [[1, 1000], [2, 1000]])
        time.sleep(1)
        board.bus_servo_stop([1, 2])
        time.sleep(1)
        if not start:
            board.bus_servo_stop([1, 2])
            time.sleep(1)
            print('已关闭')
            break