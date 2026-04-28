import tkinter as tk
from tkinter import ttk
from pynput import mouse, keyboard
from pynput.keyboard import Key
import threading
import time


class MouseRecorder:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("鼠标操作录制器")
        self.window.geometry("600x550")

        # 记录状态
        self.is_recording = False
        self.is_playing = False
        self.recorded_points = []  # 存储记录的点 [(x, y, delay), ...]
        self.last_click_time = 0
        self.min_delay = 0.1  # 最小延迟时间

        # 播放模式
        self.playback_mode = tk.StringVar(value="recorded")  # "recorded" 或 "fixed"
        self.fixed_delay = tk.DoubleVar(value=0.3)  # 固定延迟时间

        # 控制标志
        self.stop_playback_event = threading.Event()
        self.recording_stop_event = threading.Event()

        # 监听器
        self.mouse_listener = None
        self.keyboard_listener = None
        self.playback_thread = None

        # 创建UI
        self.create_ui()

        # 启动热键监听
        self.start_keyboard_listener()

    def create_ui(self):
        # 标题
        title_label = tk.Label(self.window, text="鼠标操作录制器", font=("Arial", 16))
        title_label.pack(pady=10)

        # 按钮框架 - 第一行
        button_frame1 = tk.Frame(self.window)
        button_frame1.pack(pady=5)

        # 开始/停止录制按钮
        self.record_btn = tk.Button(button_frame1, text="开始录制 (空格)", command=self.toggle_recording,
                                    bg="green", fg="white", width=15, height=2)
        self.record_btn.pack(side=tk.LEFT, padx=5)

        # 播放按钮
        self.play_btn = tk.Button(button_frame1, text="播放录制 (V)", command=self.toggle_playback,
                                  bg="blue", fg="white", width=15, height=2, state=tk.DISABLED)
        self.play_btn.pack(side=tk.LEFT, padx=5)

        # 按钮框架 - 第二行
        button_frame2 = tk.Frame(self.window)
        button_frame2.pack(pady=5)

        # 清除按钮
        self.clear_btn = tk.Button(button_frame2, text="清除记录", command=self.clear_recordings,
                                   bg="orange", fg="white", width=15, height=2, state=tk.DISABLED)
        self.clear_btn.pack(side=tk.LEFT, padx=5)

        # 返回上一个节点按钮
        self.back_btn = tk.Button(button_frame2, text="返回上一点 (B)", command=self.go_to_previous_point,
                                  bg="purple", fg="white", width=15, height=2, state=tk.DISABLED)
        self.back_btn.pack(side=tk.LEFT, padx=5)

        # 紧急停止按钮
        self.emergency_btn = tk.Button(button_frame2, text="紧急停止 (Z)", command=self.emergency_stop,
                                       bg="red", fg="white", width=15, height=2)
        self.emergency_btn.pack(side=tk.LEFT, padx=5)

        # 播放模式选择框架
        mode_frame = tk.LabelFrame(self.window, text="播放模式设置", font=("Arial", 12))
        mode_frame.pack(pady=10, fill=tk.X, padx=10)

        # 录制间隔模式
        recorded_mode = tk.Radiobutton(mode_frame, text="使用录制时的间隔延迟",
                                       variable=self.playback_mode, value="recorded",
                                       command=self.on_mode_change)
        recorded_mode.pack(anchor=tk.W, padx=20, pady=5)

        # 固定间隔模式
        fixed_frame = tk.Frame(mode_frame)
        fixed_frame.pack(anchor=tk.W, padx=20, pady=5)

        self.fixed_radio = tk.Radiobutton(fixed_frame, text="使用固定间隔: ",
                                          variable=self.playback_mode, value="fixed",
                                          command=self.on_mode_change)
        self.fixed_radio.pack(side=tk.LEFT)

        # 固定延迟输入
        self.delay_spinbox = tk.Spinbox(fixed_frame, from_=0.1, to=5.0,
                                        increment=0.1, textvariable=self.fixed_delay,
                                        width=10, state=tk.DISABLED)
        self.delay_spinbox.pack(side=tk.LEFT, padx=5)

        tk.Label(fixed_frame, text="秒").pack(side=tk.LEFT)

        # 显示记录的点
        points_frame = tk.LabelFrame(self.window, text="记录的点", font=("Arial", 12))
        points_frame.pack(pady=10, fill=tk.BOTH, expand=True, padx=10)

        self.count_label = tk.Label(points_frame, text="记录的点数: 0", font=("Arial", 10))
        self.count_label.pack(anchor=tk.W, padx=5)

        self.points_listbox = tk.Listbox(points_frame, height=6)
        self.points_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        scrollbar = tk.Scrollbar(self.points_listbox)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.points_listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.points_listbox.yview)

        self.current_point_label = tk.Label(points_frame, text="当前节点: 无", font=("Arial", 10), fg="blue")
        self.current_point_label.pack(anchor=tk.W, padx=5, pady=(0, 5))

        # 状态栏
        self.status_label = tk.Label(self.window, text="就绪", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X)

        # 快捷键说明
        instruction = tk.Label(self.window,
                               text="快捷键说明:\n"
                                    "• 空格键: 开始/停止录制\n"
                                    "• V键: 开始播放\n"
                                    "• Z键: 停止播放/紧急停止\n"
                                    "• B键: 录制时返回上一个节点",
                               font=("Arial", 10), fg="gray", justify=tk.LEFT)
        instruction.pack(side=tk.BOTTOM, pady=5)

    def on_mode_change(self):
        """播放模式改变时的回调"""
        if self.playback_mode.get() == "fixed":
            self.delay_spinbox.config(state=tk.NORMAL)
        else:
            self.delay_spinbox.config(state=tk.DISABLED)

    def start_keyboard_listener(self):
        """启动键盘监听"""

        def on_press(key):
            try:
                # Z键：停止播放/紧急停止
                if hasattr(key, 'char') and key.char == 'z':
                    print("Z键被按下")
                    self.window.after(0, self.emergency_stop)
                    return True

                # 空格键：开始/停止录制
                elif key == Key.space:
                    if not self.is_playing:
                        if not self.is_recording:
                            self.window.after(0, self.start_recording)
                        else:
                            self.recording_stop_event.set()
                            self.window.after(0, self.stop_recording)
                    return True

                # V键：开始播放
                elif hasattr(key, 'char') and key.char == 'v':
                    if not self.is_playing and not self.is_recording and self.recorded_points:
                        self.stop_playback_event.clear()
                        self.window.after(0, self.start_playback)
                    return True

                # B键返回上一个节点
                elif hasattr(key, 'char') and key.char == 'b' and self.is_recording:
                    self.window.after(0, self.go_to_previous_point)
                    return True

            except Exception as e:
                print(f"热键处理错误: {e}")

        # 创建新的监听器
        if self.keyboard_listener:
            self.keyboard_listener.stop()

        self.keyboard_listener = keyboard.Listener(on_press=on_press)
        self.keyboard_listener.daemon = True
        self.keyboard_listener.start()

    def emergency_stop(self):
        """紧急停止 - 强制停止所有操作"""
        print("紧急停止被触发")
        self.stop_playback_event.set()
        self.recording_stop_event.set()
        self.is_playing = False
        self.is_recording = False

        # 更新UI
        self.play_btn.config(text="播放录制 (V)", bg="blue", state=tk.NORMAL if self.recorded_points else tk.DISABLED)
        self.record_btn.config(text="开始录制 (空格)", bg="green")
        self.clear_btn.config(state=tk.NORMAL if self.recorded_points else tk.DISABLED)
        self.back_btn.config(state=tk.DISABLED)
        self.status_label.config(text="已紧急停止")

        # 停止监听器
        if self.mouse_listener:
            self.mouse_listener.stop()

        # 重新启动键盘监听
        self.start_keyboard_listener()

    def go_to_previous_point(self):
        """返回上一个节点"""
        if self.recorded_points:
            removed_point = self.recorded_points.pop()

            if self.recorded_points:
                self.last_click_time = time.time()
            else:
                self.last_click_time = 0

            self.update_points_display()

            point_count = len(self.recorded_points)
            if point_count > 0:
                self.status_label.config(text=f"已返回上一个节点，当前共 {point_count} 个点")
                self.current_point_label.config(
                    text=f"当前最后一个节点: ({self.recorded_points[-1][0]}, {self.recorded_points[-1][1]})")
            else:
                self.status_label.config(text="已删除所有节点，请重新开始录制")
                self.current_point_label.config(text="当前节点: 无")

            self.points_listbox.insert(tk.END, f"--- 删除了点: ({removed_point[0]}, {removed_point[1]}) ---")
            self.points_listbox.see(tk.END)
            self.points_listbox.itemconfig(tk.END, fg='red')

    def toggle_recording(self):
        """切换录制状态"""
        if not self.is_recording:
            self.start_recording()
        else:
            self.recording_stop_event.set()
            self.stop_recording()

    def start_recording(self):
        """开始录制"""
        if self.is_recording:
            return

        self.is_recording = True
        self.recording_stop_event.clear()
        self.recorded_points = []
        self.last_click_time = 0
        self.update_points_display()
        self.record_btn.config(text="停止录制 (空格)", bg="red")
        self.play_btn.config(state=tk.DISABLED)
        self.clear_btn.config(state=tk.DISABLED)
        self.back_btn.config(state=tk.NORMAL)
        self.current_point_label.config(text="当前节点: 无")
        self.status_label.config(text="录制中... 点击左键记录位置，按B键返回上一个节点")

        def on_click(x, y, button, pressed):
            if pressed and button == mouse.Button.left and self.is_recording and not self.recording_stop_event.is_set():
                current_time = time.time()
                if self.recorded_points:
                    delay = current_time - self.last_click_time
                    delay = max(delay, self.min_delay)
                else:
                    delay = 0

                self.recorded_points.append((x, y, delay))
                self.last_click_time = current_time

                self.window.after(0, self.update_points_display)
                self.window.after(0, lambda: self.current_point_label.config(
                    text=f"当前最后一个节点: ({x}, {y})"))

        self.mouse_listener = mouse.Listener(on_click=on_click)
        self.mouse_listener.daemon = True
        self.mouse_listener.start()

    def stop_recording(self):
        """停止录制"""
        if self.is_recording:
            self.is_recording = False
            self.record_btn.config(text="开始录制 (空格)", bg="green")
            self.back_btn.config(state=tk.DISABLED)

            if self.recorded_points:
                self.play_btn.config(state=tk.NORMAL)
                self.clear_btn.config(state=tk.NORMAL)
                self.status_label.config(text=f"录制已停止，共 {len(self.recorded_points)} 个点，可按V键播放")
            else:
                self.status_label.config(text="录制已停止")

            if self.mouse_listener:
                self.mouse_listener.stop()

            self.start_keyboard_listener()

    def toggle_playback(self):
        """切换播放状态"""
        if not self.is_playing:
            self.start_playback()
        else:
            self.stop_playback_event.set()
            self.stop_playback()

    def start_playback(self):
        """开始播放"""
        if not self.recorded_points:
            self.status_label.config(text="没有录制点可以播放")
            return

        if self.is_playing:
            return

        self.is_playing = True
        self.stop_playback_event.clear()
        self.play_btn.config(text="播放中...", bg="gray", state=tk.DISABLED)
        self.record_btn.config(state=tk.DISABLED)
        self.clear_btn.config(state=tk.DISABLED)
        self.back_btn.config(state=tk.DISABLED)

        mode_text = "使用录制间隔" if self.playback_mode.get() == "recorded" else f"使用固定间隔({self.fixed_delay.get()}秒)"
        self.status_label.config(text=f"播放中... ({mode_text}) 按Z键停止")

        self.playback_thread = threading.Thread(target=self.play_loop)
        self.playback_thread.daemon = True
        self.playback_thread.start()

    def stop_playback(self):
        """停止播放"""
        if self.is_playing:
            self.is_playing = False
            self.stop_playback_event.set()
            self.play_btn.config(text="播放录制 (V)", bg="blue",
                                 state=tk.NORMAL if self.recorded_points else tk.DISABLED)
            self.record_btn.config(state=tk.NORMAL)
            if self.recorded_points:
                self.clear_btn.config(state=tk.NORMAL)
            self.status_label.config(text="播放已停止")

            if self.playback_thread and self.playback_thread.is_alive():
                self.playback_thread.join(timeout=1.0)

            self.start_keyboard_listener()

    def clear_recordings(self):
        """清除所有录制点"""
        self.recorded_points = []
        self.last_click_time = 0
        self.update_points_display()
        self.play_btn.config(state=tk.DISABLED)
        self.clear_btn.config(state=tk.DISABLED)
        self.back_btn.config(state=tk.DISABLED)
        self.current_point_label.config(text="当前节点: 无")
        self.status_label.config(text="已清除所有记录")

    def play_loop(self):
        """播放循环"""
        mouse_controller = mouse.Controller()

        try:
            while self.is_playing and not self.stop_playback_event.is_set():
                for i, (x, y, delay) in enumerate(self.recorded_points):
                    if not self.is_playing or self.stop_playback_event.is_set():
                        return

                    if self.playback_mode.get() == "fixed":
                        current_delay = self.fixed_delay.get()
                    else:
                        current_delay = delay

                    if current_delay > 0:
                        elapsed = 0
                        check_interval = 0.05
                        while elapsed < current_delay and not self.stop_playback_event.is_set():
                            time.sleep(check_interval)
                            elapsed += check_interval

                    if self.stop_playback_event.is_set():
                        return

                    mouse_controller.position = (x, y)
                    time.sleep(0.02)

                    if self.stop_playback_event.is_set():
                        return

                    mouse_controller.click(mouse.Button.left)

                    self.window.after(0, lambda idx=i: self.status_label.config(
                        text=f"播放中... 点击位置 {idx + 1}/{len(self.recorded_points)}"))

                    time.sleep(0.02)

                if not self.stop_playback_event.is_set():
                    for _ in range(10):
                        if self.stop_playback_event.is_set():
                            return
                        time.sleep(0.05)

        except Exception as e:
            print(f"播放错误: {e}")
        finally:
            if self.is_playing:
                self.window.after(0, self.stop_playback)

    def update_points_display(self):
        """更新显示的点列表"""
        self.points_listbox.delete(0, tk.END)
        for i, (x, y, delay) in enumerate(self.recorded_points):
            if i == 0:
                self.points_listbox.insert(tk.END, f"点 {i + 1}: ({x}, {y})")
            else:
                self.points_listbox.insert(tk.END, f"点 {i + 1}: ({x}, {y}) - 延迟: {delay:.2f}秒")

        self.count_label.config(text=f"记录的点数: {len(self.recorded_points)}")

        if self.recorded_points:
            last_index = len(self.recorded_points) - 1
            self.points_listbox.itemconfig(last_index, {'bg': 'lightblue'})
            self.points_listbox.see(last_index)

    def run(self):
        """运行程序"""
        try:
            self.window.mainloop()
        finally:
            if self.mouse_listener:
                self.mouse_listener.stop()
            if self.keyboard_listener:
                self.keyboard_listener.stop()


def check_dependencies():
    """检查依赖"""
    try:
        import pynput
        return True
    except ImportError:
        print("正在安装 pynput...")
        import subprocess
        import sys
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "pynput"])
            print("安装成功！")
            return True
        except:
            print("安装失败，请手动安装: pip install pynput")
            return False


if __name__ == "__main__":
    if check_dependencies():
        app = MouseRecorder()
        app.run()