# 保存为pc_main.py
import serial
import time
import threading
import json
import cv2
import numpy as np
from screen_detector import ScreenDetector


class CameraLatencyTester:
    def __init__(self):
        # 1. 连接Pico
        self.setup_pico()

        # 2. 初始化屏幕检测
        self.setup_detector()

        # 3. 初始化数据记录
        self.pico_times = []
        self.screen_times = []
        self.latencies = []

    def setup_pico(self):
        """连接Pico"""
        try:
            # 自动检测串口
            ports = ['COM3', 'COM4', 'COM5']  # Windows
            # Linux: ['/dev/ttyACM0', '/dev/ttyACM1']

            for port in ports:
                try:
                    self.ser = serial.Serial(port, 115200, timeout=1)
                    time.sleep(2)  # 等待Pico启动
                    print(f"连接到Pico: {port}")

                    # 清空缓冲区
                    self.ser.flushInput()

                    # 发送测试命令
                    self.send_to_pico("ping")
                    response = self.read_from_pico()
                    if "pong" in response:
                        print("Pico连接成功！")
                        return
                except:
                    continue

            print("警告：未找到Pico，LED控制将不可用")
            self.ser = None
        except Exception as e:
            print(f"连接Pico失败: {e}")
            self.ser = None

    def setup_detector(self):
        """设置屏幕亮度检测"""
        self.detector = ScreenDetector()
        self.detector.set_region(100, 100, 200, 200)  # 检测区域
        self.detector.set_threshold(200)  # 亮度阈值

        # 启动检测线程
        self.detection_thread = threading.Thread(target=self.run_detection)
        self.detection_running = True
        self.detection_thread.start()

        print("屏幕检测已启动")

    def send_to_pico(self, command):
        """发送命令到Pico"""
        if self.ser:
            self.ser.write(f"{command}\n".encode())

    def read_from_pico(self):
        """从Pico读取数据"""
        if self.ser and self.ser.in_waiting:
            try:
                line = self.ser.readline().decode('utf-8').strip()
                return line
            except:
                return ""
        return ""

    def flash_led_and_record(self):
        """闪烁LED并记录时间"""
        if not self.ser:
            print("错误：Pico未连接")
            return None

        # 1. 记录PC发送命令的时间
        pc_send_time = time.perf_counter_ns()

        # 2. 发送闪烁命令
        self.send_to_pico("flash")

        # 3. 读取Pico响应
        start_time = time.time()
        while time.time() - start_time < 1:  # 等待1秒
            response = self.read_from_pico()
            if response:
                try:
                    data = json.loads(response)
                    if data.get("action") == "flash":
                        # 记录Pico的时间戳
                        pico_time = data["light_on_us"]

                        # 保存时间
                        self.pico_times.append({
                            "pc_send_time": pc_send_time,
                            "pico_time": pico_time,
                            "pc_receive_time": time.perf_counter_ns()
                        })

                        print(f"LED闪烁完成，Pico时间: {pico_time}us")
                        return pico_time
                except:
                    pass
            time.sleep(0.01)

        return None

    def run_detection(self):
        """屏幕检测线程"""
        last_brightness = 0

        while self.detection_running:
            # 检测屏幕亮度
            current_brightness = self.detector.get_brightness()

            # 检测亮度变化（LED亮起）
            if (current_brightness > 200 and
                    last_brightness < 100 and
                    self.detector.brightness_changed()):

                # 记录检测到的时间
                detection_time = time.perf_counter_ns()

                self.screen_times.append({
                    "timestamp": detection_time,
                    "brightness": current_brightness
                })

                print(f"检测到屏幕亮度变化: {detection_time}ns")

                # 如果正在测试，计算延迟
                if hasattr(self, 'is_testing') and self.is_testing:
                    self.calculate_latency()

            last_brightness = current_brightness
            time.sleep(0.01)  # 100Hz检测

    def calculate_latency(self):
        """计算延迟"""
        if len(self.pico_times) > 0 and len(self.screen_times) > 0:
            # 取最近一次数据
            pico_data = self.pico_times[-1]
            screen_data = self.screen_times[-1]

            # 计算延迟（纳秒转毫秒）
            latency_ns = screen_data["timestamp"] - pico_data["pc_receive_time"]
            latency_ms = latency_ns / 1_000_000

            self.latencies.append({
                "pico_time": pico_data["pico_time"],
                "screen_time": screen_data["timestamp"],
                "latency_ns": latency_ns,
                "latency_ms": latency_ms
            })

            print(f"延迟: {latency_ms:.2f}ms")

    def run_single_test(self):
        """运行单次测试"""
        print("=== 开始单次测试 ===")

        # 1. 闪烁LED
        print("1. 闪烁LED...")
        pico_time = self.flash_led_and_record()

        if pico_time:
            print("2. 等待屏幕检测...")
            time.sleep(1)  # 等待检测

            if self.screen_times:
                # 计算并显示结果
                self.calculate_latency()

                if self.latencies:
                    latest = self.latencies[-1]
                    print(f"测试结果: {latest['latency_ms']:.2f}ms")
            else:
                print("未检测到屏幕亮度变化")
        else:
            print("LED闪烁失败")

    def run_continuous_test(self, count=10, interval=1.0):
        """连续测试"""
        print(f"=== 开始连续测试，共{count}次 ===")

        self.is_testing = True

        for i in range(count):
            print(f"\n第{i + 1}/{count}次测试:")
            self.run_single_test()

            if i < count - 1:
                time.sleep(interval)

        self.is_testing = False
        self.print_statistics()

    def print_statistics(self):
        """打印统计信息"""
        if not self.latencies:
            print("没有测试数据")
            return

        latencies_ms = [l["latency_ms"] for l in self.latencies]

        print("\n=== 测试统计 ===")
        print(f"测试次数: {len(self.latencies)}")
        print(f"平均延迟: {np.mean(latencies_ms):.2f}ms")
        print(f"最小延迟: {np.min(latencies_ms):.2f}ms")
        print(f"最大延迟: {np.max(latencies_ms):.2f}ms")
        print(f"标准差: {np.std(latencies_ms):.2f}ms")

    def cleanup(self):
        """清理资源"""
        self.detection_running = False
        if self.detection_thread:
            self.detection_thread.join()

        if self.ser:
            self.ser.close()


# 屏幕检测类
class ScreenDetector:
    def __init__(self):
        import mss
        self.sct = mss.mss()
        self.region = None
        self.threshold = 200
        self.last_brightness = 0

    def set_region(self, left, top, width, height):
        """设置检测区域"""
        self.region = {
            'left': left,
            'top': top,
            'width': width,
            'height': height
        }

    def set_threshold(self, threshold):
        """设置亮度阈值"""
        self.threshold = threshold

    def get_brightness(self):
        """获取当前亮度"""
        if not self.region:
            return 0

        try:
            # 截取屏幕区域
            screenshot = self.sct.grab(self.region)

            # 转换为numpy数组
            img = np.array(screenshot)

            # 转换为灰度并计算平均亮度
            if len(img.shape) == 3:
                gray = cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)
            else:
                gray = img

            brightness = np.mean(gray)
            self.last_brightness = brightness
            return brightness
        except:
            return 0

    def brightness_changed(self):
        """检测亮度是否显著变化"""
        # 简化的变化检测
        current = self.get_brightness()
        changed = abs(current - self.last_brightness) > 50
        return changed


# 主程序
if __name__ == "__main__":
    tester = CameraLatencyTester()

    try:
        # 简单命令行界面
        while True:
            print("\n=== 摄像头延迟测试器 ===")
            print("1. 单次测试")
            print("2. 连续测试10次")
            print("3. 显示统计")
            print("4. 退出")

            choice = input("请选择 (1-4): ")

            if choice == "1":
                tester.run_single_test()
            elif choice == "2":
                tester.run_continuous_test(10, 1.0)
            elif choice == "3":
                tester.print_statistics()
            elif choice == "4":
                break
            else:
                print("无效选择")

    except KeyboardInterrupt:
        print("\n程序被中断")
    finally:
        tester.cleanup()