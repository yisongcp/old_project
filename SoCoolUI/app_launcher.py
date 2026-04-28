import sys
import math
import random
import time
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *


class MinimalStarTrail(QWidget):
    def __init__(self):
        super().__init__()
        self.stars = []
        self.rotation_angle = 0
        self.rotation_speed = 2.0
        self.opacity = 255
        self.is_fading = False

        # 创建星星
        self.create_stars(1000)

        # 纯黑背景
        self.setStyleSheet("background-color: transparent")

        # 动画定时器
        self.timer = QTimer()
        self.timer.timeout.connect(self.animate)
        self.timer.start(16)

        # 3秒后开始淡入背景
        QTimer.singleShot(3000, self.begin_fade)

    def create_stars(self, count):
        """创建星星"""
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            radius = random.uniform(30, 1800)

            x = radius * math.cos(angle)
            y = radius * math.sin(angle)

            star = {
                'x': x,
                'y': y,
                'orig_x': x,
                'orig_y': y,
                'size': random.uniform(1.0, 3.5),
                'speed': random.uniform(0.8, 1.2),
                'trail': [],
                'max_trail': random.randint(8, 20),
                'color': self.random_star_color()
            }
            self.stars.append(star)

    def random_star_color(self):
        """随机星星颜色"""
        if random.random() < 0.7:
            return (220, 230, 255)  # 白色偏蓝
        elif random.random() < 0.9:
            return (220, 210, 255)  # 淡蓝色
        else:
            return (200, 180, 255)  # 淡紫色

    def begin_fade(self):
        """开始淡出"""
        self.is_fading = True

    def animate(self):
        """动画更新"""
        self.rotation_angle += self.rotation_speed

        if self.is_fading:
            if self.rotation_speed > 0.1:
                self.rotation_speed *= 0.994

            if self.opacity > 180:
                self.opacity -= 1

        angle_rad = math.radians(self.rotation_angle)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)

        for star in self.stars:
            # 旋转
            x = star['orig_x'] * cos_a - star['orig_y'] * sin_a
            y = star['orig_x'] * sin_a + star['orig_y'] * cos_a

            # 添加轨迹点
            star['trail'].append((x, y))
            if len(star['trail']) > star['max_trail']:
                star['trail'].pop(0)

            star['x'] = x
            star['y'] = y

        self.update()

    def paintEvent(self, event):
        """绘制"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2
        cy = h

        # 绘制轨迹
        for star in self.stars:
            trail = star['trail']
            if len(trail) > 1:
                for i in range(len(trail) - 1):
                    x1, y1 = trail[i]
                    x2, y2 = trail[i + 1]

                    alpha = int(self.opacity * (1.0 - i / len(trail)))
                    if alpha > 10:
                        r, g, b = star['color']
                        color = QColor(r, g, b, alpha // 2)

                        pen = QPen(color)
                        pen.setWidthF(star['size'] * 0.5)
                        painter.setPen(pen)

                        painter.drawLine(
                            int(cx + x1), int(cy + y1),
                            int(cx + x2), int(cy + y2)
                        )

        # 绘制星星
        for star in self.stars:
            alpha = self.opacity
            if alpha > 10:
                r, g, b = star['color']
                color = QColor(r, g, b, alpha)

                painter.setBrush(QBrush(color))
                painter.setPen(Qt.NoPen)

                x = int(cx + star['x'])
                y = int(cy + star['y'])
                size = int(star['size'])

                painter.drawEllipse(x - size // 2, y - size // 2, size, size)


class SimpleApp(QMainWindow):
    """简单应用"""

    def __init__(self):
        super().__init__()

        self.setWindowTitle("星空")
        self.setGeometry(100, 100, 1200, 800)
        # ============ 改为暗蓝色渐变背景 ============
        self.setStyleSheet("""
            background: qlineargradient(
                x1:0, y1:0, x2:0, y2:1,
                stop:0 #0a1a3a,
                stop:1 #050a1a
            );
        """)
        # ===========================================
        # 星空效果
        self.stars = MinimalStarTrail()
        self.setCentralWidget(self.stars)

        # 5秒后添加简单文字
        # QTimer.singleShot(5000, self.add_text)

    def add_text(self):
        """添加文字"""
        label = QLabel("星空")
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 48px;
                font-weight: bold;
                background: transparent;
            }
        """)

        # 创建叠加布局
        overlay = QWidget()
        overlay.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(overlay)
        layout.addWidget(label, 0, Qt.AlignCenter)

        # 添加到窗口
        self.stars.setLayout(QVBoxLayout())
        self.stars.layout().addWidget(overlay)


def main():
    app = QApplication(sys.argv)

    # 高DPI支持
    app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    window = SimpleApp()
    window.showMaximized()

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()