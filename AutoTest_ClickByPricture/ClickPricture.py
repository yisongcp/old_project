import pyautogui
import time
import keyboard

print("程序将在10秒后开始...")
print("请按 ESC 键退出程序")
print("将鼠标移到屏幕左上角可紧急停止")

# 10秒等待
for i in range(10, 0, -1):
    print(f"\r倒计时: {i} 秒", end="")
    time.sleep(1)

print("\n开始执行...")

try:
    while True:
        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        # 位置1: (270, 290)
        pyautogui.moveTo(270, 290, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        # 位置2: (1650, 92)
        pyautogui.moveTo(1650, 92, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        # 位置3: (1048, 571) - 双击
        pyautogui.moveTo(1048, 571, duration=0.3)
        pyautogui.click()  # 第一次点击
        time.sleep(1)  # 等待1秒
        pyautogui.click()  # 第二次点击
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\n程序被中断")
except Exception as e:
    print(f"程序出错: {e}")

print("程序结束")