import math
from pynput import keyboard, mouse
import threading
import time
import pyautogui

control = mouse.Controller()

# 全局标志和事件控制
loop_running = threading.Event()
stop_event = threading.Event()
do_fish = threading.Event()
pull_detected = threading.Event()  # 新增：拉回检测标志

# 屏幕像素坐标
PIXEL_X, PIXEL_Y = 1785, 873
PIXEL_X_pull, PIXEL_Y_pull = 1789, 793
PIXEL_X_get, PIXEL_Y_get = 1062, 943

# 目标颜色
TARGET_COLOR = (28, 42, 181)
TARGET_COLOR_pull = (27, 189, 136)
TARGET_COLOR_get = (241, 122, 0)
COLOR_TOLERANCE = 30
COLOR_TOLERANCE_pull = 10
COLOR_TOLERANCE_get = 30

# 线程列表
active_threads = []


def get_pixel_color(x, y):
    """获取屏幕指定坐标的像素颜色"""
    return pyautogui.screenshot(region=(x, y, 1, 1)).getpixel((0, 0))


def color_distance(c1, c2):
    """计算两个颜色之间的欧氏距离"""
    return math.sqrt((c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2)


def monitor_pixel():
    """监控鱼上钩像素（蓝色）的线程函数"""
    print("刺鱼检测线程启动")
    while not stop_event.is_set() and loop_running.is_set() and not pull_detected.is_set():
        # 只有当 do_fish 被设置时才检测
        if do_fish.is_set():
            current_color = get_pixel_color(PIXEL_X, PIXEL_Y)
            if color_distance(current_color, TARGET_COLOR) <= COLOR_TOLERANCE:
                print("检测到鱼上钩，执行刺鱼操作")
                # 执行右键刺鱼操作
                control.press(mouse.Button.right)
                time.sleep(1)
                control.release(mouse.Button.right)

        time.sleep(0.1)  # 提高检测频率
    print("刺鱼检测线程退出")


def monitor_pixel_pull():
    """监控拉回像素（绿色）的线程函数"""
    print("拉回检测线程启动")
    while True:
        current_color = get_pixel_color(PIXEL_X_pull, PIXEL_Y_pull)
        if color_distance(current_color, TARGET_COLOR_pull) <= COLOR_TOLERANCE_pull:
            print("检测到拉回阶段，执行拉回操作")
            # 设置拉回检测标志，终止所有其他操作
            pull_detected.set()

            # 禁用刺鱼检测
            do_fish.clear()

            # 确保释放所有按键（避免按键冲突）
            control.release(mouse.Button.right)
            control.release(mouse.Button.left)
            time.sleep(1)
            # 直接按下左键并保持（不再松开）
            control.press(mouse.Button.left)
            print("拉回中 - 持续按住左右键")
            time.sleep(1)
            control.press(mouse.Button.left)
            # 终止所有其他线程
            stop_event.set()
            print("已终止所有其他操作，专注拉回")
            click_get()
            break
        time.sleep(0.1)  # 提高检测频率
    print("拉回检测线程退出")


def mouse_loop():
    """主鼠标操作循环：抛竿动作"""
    print("抛竿线程启动")
    while not stop_event.is_set() and loop_running.is_set() and not pull_detected.is_set():
        print("开始抛竿")
        # 模拟抛竿：按住左键2秒
        control.press(mouse.Button.left)
        print("按下左键")
        time.sleep(2)
        # 释放左键
        control.release(mouse.Button.left)
        print("释放左键")
        time.sleep(1)

        # 启动刺鱼检测
        do_fish.set()
        print("启用刺鱼检测")
    print("抛竿线程退出")


def click_get():
    """执行收获操作"""
    while True:
        current_color = get_pixel_color(PIXEL_X_get, PIXEL_Y_get)
        if color_distance(current_color, TARGET_COLOR_get) <= COLOR_TOLERANCE_get:
            print("开始收获操作")

            # 移动鼠标到收获位置
            control.position = (PIXEL_X_get, PIXEL_Y_get)
            time.sleep(0.5)

            # 点击左键
            control.click(mouse.Button.left, 2)
            print("已点击收获按钮")
            time.sleep(0.5)
            break
        time.sleep(0.2)
    reset_for_next_fishing()


def reset_for_next_fishing():
    """重置状态准备下一次钓鱼"""
    print("重置状态准备下一次钓鱼")

    # 释放所有按键
    control.release(mouse.Button.right)
    control.release(mouse.Button.left)

    # 重置事件标志
    stop_event.clear()
    pull_detected.clear()
    do_fish.clear()

    # 等待1秒让系统稳定
    time.sleep(1)

    # 重新启动钓鱼线程
    start_fishing()


def start_fishing():
    """启动钓鱼线程"""
    print("启动钓鱼程序")
    loop_running.set()

    # 启动功能线程
    threads = [
        threading.Thread(target=mouse_loop, daemon=True),
        threading.Thread(target=monitor_pixel, daemon=True),
        threading.Thread(target=monitor_pixel_pull, daemon=True)
    ]

    # 保存线程引用
    global active_threads
    active_threads = threads

    # 启动所有线程
    for t in threads:
        t.start()


def stop_all():
    """停止所有操作"""
    print("停止钓鱼程序")
    stop_event.set()
    loop_running.clear()
    do_fish.clear()
    pull_detected.set()

    # 确保释放所有按键
    control.release(mouse.Button.right)
    control.release(mouse.Button.left)

    # 等待所有线程结束
    for t in active_threads:
        if t.is_alive():
            t.join(timeout=1.0)

    print("程序已停止。按 '[' 键重新开始")


def on_press(key):
    """键盘按键监听回调函数"""
    try:
        if key == keyboard.KeyCode.from_char('['):
            if not loop_running.is_set():
                reset_for_next_fishing()
        elif key == keyboard.KeyCode.from_char(']'):
            stop_all()
    except Exception as e:
        print(f"发生错误: {e}")


def on_release(key):
    """键盘释放监听（空实现）"""
    pass


def start_listener():
    """启动键盘监听器"""
    print("钓鱼程序已启动。按 [ 键开始钓鱼，按 ] 键停止。")
    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        listener.join()


if __name__ == "__main__":
    start_listener()
