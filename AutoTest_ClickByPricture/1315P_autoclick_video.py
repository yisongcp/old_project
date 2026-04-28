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

        pyautogui.moveTo(1829, 611, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(1840, 84, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(1818, 768, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(1840, 84, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(1823, 916, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(1840, 84, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(51, 582, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(40, 757, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(45, 944, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(202, 171, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(187, 222, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(190, 288, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(184, 341, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(179, 413, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(399, 270, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(402, 396, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(371, 522, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(375, 604, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(375, 733, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(375, 860, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

        # 检查是否按了ESC
        if keyboard.is_pressed('esc'):
            print("\nESC键被按下，退出程序")
            break

        pyautogui.moveTo(33, 138, duration=0.3)
        pyautogui.click()
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\n程序被中断")
except Exception as e:
    print(f"程序出错: {e}")

print("程序结束")