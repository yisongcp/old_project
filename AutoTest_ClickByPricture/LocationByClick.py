import tkinter as tk
from tkinter import ttk
import pyautogui
import time


class SimpleMousePosition:
    def __init__(self, root):
        self.root = root
        self.root.title("鼠标坐标获取器")
        self.root.geometry("400x300")

        # 使窗口置顶
        self.root.attributes('-topmost', True)

        self.create_widgets()

        # 开始实时更新
        self.update_position()

    def create_widgets(self):
        # 标题
        title = tk.Label(self.root, text="鼠标坐标获取",
                         font=("Arial", 16, "bold"))
        title.pack(pady=10)

        # 坐标显示框
        self.position_label = tk.Label(self.root, text="X: 0, Y: 0",
                                       font=("Arial", 20), fg="blue",
                                       bg="white", relief=tk.SUNKEN,
                                       width=20, height=2)
        self.position_label.pack(pady=20)

        # 相对位置显示
        self.relative_label = tk.Label(self.root, text="相对位置: 0%, 0%")
        self.relative_label.pack()

        # 屏幕分辨率显示
        screen_width, screen_height = pyautogui.size()
        screen_label = tk.Label(self.root,
                                text=f"屏幕分辨率: {screen_width} × {screen_height}")
        screen_label.pack(pady=5)

        # 按钮框架
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=20)

        # 获取按钮
        get_btn = tk.Button(button_frame, text="获取当前坐标",
                            command=self.get_position, width=15)
        get_btn.grid(row=0, column=0, padx=5)

        # 延时获取按钮
        delay_btn = tk.Button(button_frame, text="延时3秒获取",
                              command=self.delayed_get, width=15)
        delay_btn.grid(row=0, column=1, padx=5)

        # 复制按钮
        copy_btn = tk.Button(button_frame, text="复制坐标",
                             command=self.copy_to_clipboard, width=15)
        copy_btn.grid(row=1, column=0, padx=5, pady=5)

        # 退出按钮
        exit_btn = tk.Button(button_frame, text="退出",
                             command=self.root.quit, width=15)
        exit_btn.grid(row=1, column=1, padx=5, pady=5)

        # 状态标签
        self.status_label = tk.Label(self.root, text="就绪", fg="green")
        self.status_label.pack(pady=5)

    def update_position(self):
        """实时更新鼠标位置"""
        if self.root.winfo_exists():  # 确保窗口仍然存在
            x, y = pyautogui.position()
            screen_width, screen_height = pyautogui.size()

            # 更新显示
            self.position_label.config(text=f"X: {x}, Y: {y}")

            # 计算相对位置
            x_percent = round(x / screen_width * 100, 1)
            y_percent = round(y / screen_height * 100, 1)
            self.relative_label.config(text=f"相对位置: {x_percent}%, {y_percent}%")

            # 每100ms更新一次
            self.root.after(100, self.update_position)

    def get_position(self):
        """获取并显示当前位置"""
        x, y = pyautogui.position()
        self.position_label.config(text=f"X: {x}, Y: {y}")
        self.status_label.config(text=f"已获取: ({x}, {y})")

    def delayed_get(self):
        """延时3秒获取"""
        self.status_label.config(text="3秒后将获取坐标...", fg="orange")

        def countdown():
            for i in range(3, 0, -1):
                self.status_label.config(text=f"{i}秒后获取...")
                time.sleep(1)

            # 回到主线程更新GUI
            self.root.after(0, self.get_position)

        # 在新线程中执行倒计时
        import threading
        threading.Thread(target=countdown, daemon=True).start()

    def copy_to_clipboard(self):
        """复制坐标到剪贴板"""
        text = self.position_label.cget("text")
        coords = text.replace("X: ", "").replace("Y: ", "")

        self.root.clipboard_clear()
        self.root.clipboard_append(coords)
        self.status_label.config(text="坐标已复制到剪贴板", fg="green")


def main():
    root = tk.Tk()
    app = SimpleMousePosition(root)
    root.mainloop()


if __name__ == "__main__":
    main()