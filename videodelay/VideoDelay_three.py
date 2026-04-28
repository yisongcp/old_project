import cv2
import numpy as np
import pandas as pd
import os
import time
from datetime import datetime
from scipy import signal
from scipy.optimize import curve_fit
import matplotlib.pyplot as plt
import json
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox


class OrganizedDelayAnalyzer:
    def __init__(self, video_fps=30):
        self.video_fps = video_fps
        self.phone_region = None
        self.screen_region = None
        self.results = []
        self.output_dir = None
        self.video_path = None

    def select_video_file(self):
        """选择视频文件"""
        # 隐藏主窗口
        root = tk.Tk()
        root.withdraw()

        print("请选择视频文件...")

        # 设置文件类型过滤器
        filetypes = [
            ("视频文件", "*.mp4 *.avi *.mov *.mkv *.wmv"),
            ("MP4文件", "*.mp4"),
            ("AVI文件", "*.avi"),
            ("所有文件", "*.*")
        ]

        # 打开文件选择对话框
        video_path = filedialog.askopenfilename(
            title="选择视频文件",
            filetypes=filetypes,
            initialdir=os.getcwd()  # 从当前目录开始
        )

        if not video_path:
            print("未选择文件，程序退出")
            return None

        # 检查文件是否存在
        if not os.path.exists(video_path):
            messagebox.showerror("错误", f"文件不存在: {video_path}")
            return None

        print(f"已选择文件: {video_path}")
        print(f"文件大小: {os.path.getsize(video_path) / (1024 * 1024):.1f} MB")

        # 验证视频文件
        if not self.verify_video_file(video_path):
            return None

        return video_path

    def verify_video_file(self, video_path):
        """验证视频文件是否可以打开"""
        print("验证视频文件...")
        cap = cv2.VideoCapture(video_path)

        if not cap.isOpened():
            messagebox.showerror("错误", "无法打开视频文件，请检查文件格式")
            return False

        # 获取视频信息
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        duration = total_frames / fps if fps > 0 else 0

        print(f"视频信息:")
        print(f"  总帧数: {total_frames}")
        print(f"  帧率: {fps:.2f} FPS")
        print(f"  时长: {duration:.1f} 秒")

        # 读取第一帧测试
        ret, frame = cap.read()
        if not ret:
            messagebox.showerror("错误", "无法读取视频帧")
            cap.release()
            return False

        print(f"  分辨率: {frame.shape[1]} x {frame.shape[0]}")

        cap.release()

        if duration < 5:
            response = messagebox.askyesno("警告", f"视频时长较短 ({duration:.1f}秒)，可能影响分析精度。是否继续？")
            if not response:
                return False

        return True

    def setup_output_directory(self, video_name):
        """设置输出目录"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = os.path.splitext(os.path.basename(video_name))[0]
        self.output_dir = f"delay_analysis_{base_name}_{timestamp}"

        directories = [
            self.output_dir,
            f"{self.output_dir}/debug_images",
            f"{self.output_dir}/results",
            f"{self.output_dir}/plots",
            f"{self.output_dir}/raw_data"
        ]

        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            print(f"创建目录: {directory}")

        return self.output_dir

    def select_regions_with_confirmation(self, video_path):
        """选择区域并确认是否正确"""
        cap = cv2.VideoCapture(video_path)
        ret, frame = cap.read()
        cap.release()

        if not ret:
            print("无法读取视频帧")
            return False

        print("\n=== 区域选择说明 ===")
        print("1. 手机秒表区域: 实际的手机屏幕，显示准确时间（参考时间）")
        print("2. 屏幕显示区域: 内窥镜摄像头拍摄后在屏幕上显示的时间（待测延迟时间）")
        print("=" * 50)

        print("\n第一步：请选择手机秒表区域（参考时间源）")
        self.phone_region = cv2.selectROI("选择手机秒表区域（参考时间）", frame)
        cv2.destroyAllWindows()

        print("\n第二步：请选择屏幕显示区域（摄像头拍摄的时间）")
        self.screen_region = cv2.selectROI("选择屏幕时间区域（摄像头时间）", frame)
        cv2.destroyAllWindows()

        # 显示选择结果并确认
        return self.confirm_regions(frame)

    def confirm_regions(self, frame):
        """确认区域选择是否正确"""
        display_frame = frame.copy()
        x1, y1, w1, h1 = [int(v) for v in self.phone_region]
        x2, y2, w2, h2 = [int(v) for v in self.screen_region]

        # 绘制区域
        cv2.rectangle(display_frame, (x1, y1), (x1 + w1, y1 + h1), (0, 255, 0), 3)
        cv2.putText(display_frame, "PHONE (Reference)", (x1, y1 - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        cv2.rectangle(display_frame, (x2, y2), (x2 + w2, y2 + h2), (0, 0, 255), 3)
        cv2.putText(display_frame, "SCREEN (Camera)", (x2, y2 - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        # 添加说明文字
        cv2.putText(display_frame, "绿色: 手机秒表 (参考时间)", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(display_frame, "红色: 屏幕显示 (摄像头时间)", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        cv2.putText(display_frame, "按 'y' 确认, 's' 交换区域, 'r' 重新选择", (10, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.imshow("确认区域选择", display_frame)

        while True:
            key = cv2.waitKey(0) & 0xFF
            if key == ord('y') or key == ord('Y'):
                # 确认选择
                cv2.destroyAllWindows()
                regions_path = f"{self.output_dir}/regions_confirmed.jpg"
                cv2.imwrite(regions_path, display_frame)
                print("区域选择已确认！")
                print(f"手机区域: {self.phone_region}")
                print(f"屏幕区域: {self.screen_region}")
                return True
            elif key == ord('s') or key == ord('S'):
                # 交换区域
                self.phone_region, self.screen_region = self.screen_region, self.phone_region
                print("已交换手机和屏幕区域！")
                cv2.destroyAllWindows()
                return self.confirm_regions(frame)
            elif key == ord('r') or key == ord('R'):
                # 重新选择
                cv2.destroyAllWindows()
                print("重新选择区域...")
                return self.select_regions_with_confirmation(self.video_path)
            else:
                print("请按 'y' 确认, 's' 交换区域, 或 'r' 重新选择")

    def extract_simple_intensity(self, video_path, max_frames=1000):
        """使用最简单的强度特征"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None, None, None

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        frames_to_process = min(total_frames, max_frames)

        phone_intensities = []
        screen_intensities = []
        timestamps = []

        print("提取简单强度特征...")
        print(f"手机区域: {self.phone_region}")
        print(f"屏幕区域: {self.screen_region}")

        frame_count = 0
        while frame_count < frames_to_process:
            ret, frame = cap.read()
            if not ret:
                break

            x1, y1, w1, h1 = [int(v) for v in self.phone_region]
            x2, y2, w2, h2 = [int(v) for v in self.screen_region]

            phone_region = frame[y1:y1 + h1, x1:x1 + w1]
            screen_region = frame[y2:y2 + h2, x2:x2 + w2]

            if phone_region.size > 0 and screen_region.size > 0:
                # 最简单的方法：直接计算平均亮度
                phone_gray = cv2.cvtColor(phone_region, cv2.COLOR_BGR2GRAY)
                screen_gray = cv2.cvtColor(screen_region, cv2.COLOR_BGR2GRAY)

                phone_intensity = np.mean(phone_gray)
                screen_intensity = np.mean(screen_gray)

                phone_intensities.append(phone_intensity)
                screen_intensities.append(screen_intensity)
                timestamps.append(frame_count / self.video_fps)

            frame_count += 1

            if frame_count % 100 == 0:
                print(f"已处理 {frame_count} 帧")

        cap.release()

        print(f"提取完成: {len(phone_intensities)} 帧")

        # 保存原始数据
        raw_data = {
            'phone_intensities': phone_intensities,
            'screen_intensities': screen_intensities,
            'timestamps': timestamps,
            'video_fps': self.video_fps,
            'regions': {
                'phone': self.phone_region,
                'screen': self.screen_region
            }
        }

        raw_data_path = f"{self.output_dir}/raw_data/intensity_data.json"
        with open(raw_data_path, 'w') as f:
            json.dump(raw_data, f, indent=2)
        print(f"原始数据已保存: {raw_data_path}")

        return np.array(phone_intensities), np.array(screen_intensities), np.array(timestamps)

    def find_delay_direct_correlation(self, phone_seq, screen_seq, timestamps):
        """直接互相关分析"""
        if len(phone_seq) < 10:
            return 0, 0, np.array([]), np.array([])

        # 简单的标准化
        phone_norm = (phone_seq - np.mean(phone_seq)) / (np.std(phone_seq) + 1e-8)
        screen_norm = (screen_seq - np.mean(screen_seq)) / (np.std(screen_seq) + 1e-8)

        # 计算互相关
        correlation = signal.correlate(phone_norm, screen_norm, mode='full')
        lags = signal.correlation_lags(len(phone_norm), len(screen_norm), mode='full')

        # 找到中心点
        center_idx = len(correlation) // 2

        # 在合理范围内搜索 (0-2秒)
        max_delay_seconds = 2.0
        frame_interval = timestamps[1] - timestamps[0] if len(timestamps) > 1 else 1 / self.video_fps
        max_lag = int(max_delay_seconds / frame_interval)

        search_start = center_idx
        search_end = center_idx + max_lag + 1
        search_end = min(search_end, len(correlation))

        if search_start >= search_end:
            return 0, 0, correlation, lags

        search_corr = correlation[search_start:search_end]
        search_lags = lags[search_start:search_end]

        # 找到所有局部峰值
        peaks, properties = signal.find_peaks(search_corr, height=0.1, distance=10)

        if len(peaks) == 0:
            # 没有找到峰值，使用全局最大值
            peak_idx = np.argmax(search_corr)
            delay_lag = search_lags[peak_idx]
        else:
            # 使用最高的峰值
            peak_heights = properties['peak_heights']
            best_peak_idx = peaks[np.argmax(peak_heights)]
            delay_lag = search_lags[best_peak_idx]

        delay_seconds = delay_lag * frame_interval

        # 计算简单的置信度
        if len(search_corr) > 0:
            peak_value = search_corr[np.argmax(search_corr)]
            mean_corr = np.mean(search_corr)
            confidence = min(1.0, (peak_value - mean_corr) / (1 - mean_corr + 1e-8))
        else:
            confidence = 0

        return delay_seconds, confidence, correlation, lags

    def analyze_with_difference_method(self, phone_seq, screen_seq, timestamps):
        """使用差分方法分析延迟"""
        if len(phone_seq) < 20:
            return 0, 0

        # 计算差分（变化量）
        phone_diff = np.diff(phone_seq)
        screen_diff = np.diff(screen_seq)

        # 找到显著变化的点
        threshold = np.std(phone_diff) * 2
        phone_changes = np.where(np.abs(phone_diff) > threshold)[0]
        screen_changes = np.where(np.abs(screen_diff) > threshold)[0]

        print(f"找到变化点: 手机 {len(phone_changes)} 个, 屏幕 {len(screen_changes)} 个")

        if len(phone_changes) == 0 or len(screen_changes) == 0:
            return 0, 0

        # 计算变化点之间的时间差
        delays = []
        for phone_cp in phone_changes[:10]:
            for screen_cp in screen_changes[:10]:
                if abs(phone_cp - screen_cp) < 100:
                    time_diff = (screen_cp - phone_cp) * (timestamps[1] - timestamps[0])
                    if 0 < time_diff < 2.0:
                        delays.append(time_diff)

        if len(delays) == 0:
            return 0, 0

        # 使用最常见的时间差
        delay_hist, bin_edges = np.histogram(delays, bins=50, range=(0, 2.0))
        most_common_bin = np.argmax(delay_hist)
        estimated_delay = (bin_edges[most_common_bin] + bin_edges[most_common_bin + 1]) / 2

        confidence = len(delays) / min(len(phone_changes), len(screen_changes))

        return estimated_delay, confidence

    def analyze_with_moving_window(self, phone_seq, screen_seq, timestamps):
        """移动窗口分析"""
        if len(phone_seq) < 50:
            return 0, 0

        window_size = min(100, len(phone_seq) // 4)
        delays = []
        correlations = []

        for start in range(0, len(phone_seq) - window_size, window_size // 2):
            end = start + window_size
            window_phone = phone_seq[start:end]
            window_screen = screen_seq[start:end]

            if len(window_phone) < 10:
                continue

            # 标准化
            phone_norm = (window_phone - np.mean(window_phone)) / (np.std(window_phone) + 1e-8)
            screen_norm = (window_screen - np.mean(window_screen)) / (np.std(window_screen) + 1e-8)

            # 计算互相关
            corr = signal.correlate(phone_norm, screen_norm, mode='full')
            lags = signal.correlation_lags(len(phone_norm), len(screen_norm), mode='full')

            center = len(corr) // 2
            search_end = min(len(corr), center + 100)

            if center < search_end:
                window_corr = corr[center:search_end]
                if len(window_corr) > 0:
                    peak_idx = np.argmax(window_corr)
                    delay = lags[center + peak_idx] * (timestamps[1] - timestamps[0])
                    if 0 < delay < 2.0:
                        delays.append(delay)
                        correlations.append(window_corr[peak_idx])

        if len(delays) == 0:
            return 0, 0

        # 使用加权平均
        weights = np.array(correlations)
        weights = weights / np.sum(weights)
        weighted_delay = np.sum(np.array(delays) * weights)

        confidence = len(delays) / (len(phone_seq) // window_size)

        return weighted_delay, confidence

    def plot_multiple_methods(self, results, phone_intensities, screen_intensities, timestamps, correlation, lags):
        """绘制多方法分析结果"""
        plt.figure(figsize=(15, 10))

        # 1. 强度序列
        plt.subplot(2, 3, 1)
        plt.plot(timestamps, phone_intensities, 'g-', alpha=0.7, label='Phone (Reference)')
        plt.plot(timestamps, screen_intensities, 'r-', alpha=0.7, label='Screen (Camera)')
        plt.title('Intensity Sequences')
        plt.xlabel('Time (s)')
        plt.ylabel('Intensity')
        plt.legend()
        plt.grid(True, alpha=0.3)

        # 2. 互相关函数
        plt.subplot(2, 3, 2)
        center_idx = len(correlation) // 2
        frame_interval = timestamps[1] - timestamps[0] if len(timestamps) > 1 else 1 / self.video_fps
        lag_seconds = lags * frame_interval

        show_start = center_idx
        show_end = center_idx + int(2.0 / frame_interval) + 1
        show_end = min(show_end, len(correlation))

        plt.plot(lag_seconds[show_start:show_end], correlation[show_start:show_end], 'b-')
        best_delay = results['correlation']['delay']
        plt.axvline(x=best_delay, color='red', linestyle='--',
                    label=f"Delay: {best_delay:.3f}s")
        plt.title('Cross-Correlation')
        plt.xlabel('Delay (s)')
        plt.ylabel('Correlation')
        plt.legend()
        plt.grid(True, alpha=0.3)

        # 3. 方法比较
        plt.subplot(2, 3, 3)
        methods = list(results.keys())
        delays = [results[m]['delay'] for m in methods]
        confidences = [results[m]['confidence'] for m in methods]

        bars = plt.bar(methods, delays, alpha=0.7)
        for i, (bar, conf) in enumerate(zip(bars, confidences)):
            if conf > 0.7:
                bar.set_color('green')
            elif conf > 0.4:
                bar.set_color('orange')
            else:
                bar.set_color('red')

            plt.text(i, delays[i] + 0.02, f'{conf:.1%}', ha='center', va='bottom')

        plt.title('Method Comparison')
        plt.ylabel('Delay (s)')
        plt.grid(True, alpha=0.3)

        # 4. 序列差分
        plt.subplot(2, 3, 4)
        phone_diff = np.diff(phone_intensities)
        screen_diff = np.diff(screen_intensities)
        diff_times = timestamps[1:]

        plt.plot(diff_times, phone_diff, 'g-', alpha=0.7, label='Phone Diff')
        plt.plot(diff_times, screen_diff, 'r-', alpha=0.7, label='Screen Diff')
        plt.title('Intensity Differences')
        plt.xlabel('Time (s)')
        plt.ylabel('Difference')
        plt.legend()
        plt.grid(True, alpha=0.3)

        # 5. 延迟方向说明
        plt.subplot(2, 3, 5)
        plt.axis('off')

        direction_text = """
延迟方向说明:

正延迟 (+):
屏幕时间比手机时间晚
→ 摄像头有处理延迟

负延迟 (-):
屏幕时间比手机时间早  
→ 区域选择可能反了

期望结果:
正延迟，通常在
100-500毫秒范围内
        """
        plt.text(0.1, 0.9, direction_text, fontsize=11, verticalalignment='top',
                 bbox=dict(boxstyle="round", facecolor="lightyellow", alpha=0.8),
                 fontfamily='monospace')

        # 6. 结果总结
        plt.subplot(2, 3, 6)
        plt.axis('off')

        best_method = max(results.items(), key=lambda x: x[1]['confidence'])[0]
        best_delay = results[best_method]['delay']
        best_conf = results[best_method]['confidence']

        summary_text = f"""
Multiple Method Analysis

Best Result:
Method: {best_method}
Delay: {best_delay:.4f}s
Confidence: {best_conf:.1%}
Milliseconds: {best_delay * 1000:.1f}ms
Frames: {best_delay * self.video_fps:.1f}

All Methods:
"""
        for method, result in results.items():
            marker = "★" if method == best_method else " "
            summary_text += f"{marker} {method}: {result['delay']:.4f}s ({result['confidence']:.1%})\n"

        if best_delay > 0:
            direction = "✅ 正延迟 (正常)"
        else:
            direction = "⚠️  负延迟 (可能区域选择反了)"

        summary_text += f"\nDirection: {direction}"

        plt.text(0.1, 0.9, summary_text, fontsize=10, verticalalignment='top',
                 bbox=dict(boxstyle="round", facecolor="lightblue", alpha=0.8),
                 fontfamily='monospace')

        plt.tight_layout()

        plot_path = f"{self.output_dir}/plots/multiple_methods_analysis.png"
        plt.savefig(plot_path, dpi=300, bbox_inches='tight')
        plt.show()
        print(f"分析图表已保存: {plot_path}")

    def analyze_with_multiple_methods(self, video_path, max_frames=1000):
        """使用多种方法分析，比较结果"""
        print("开始多方法延迟分析...")

        # 方法1: 简单强度互相关
        print("\n方法1: 简单强度互相关")
        phone_intensities, screen_intensities, timestamps = self.extract_simple_intensity(video_path, max_frames)

        if phone_intensities is None or len(phone_intensities) < 20:
            print("数据不足")
            return None

        delay1, conf1, corr1, lags1 = self.find_delay_direct_correlation(phone_intensities, screen_intensities,
                                                                         timestamps)

        # 方法2: 差分方法
        print("\n方法2: 差分方法")
        delay2, conf2 = self.analyze_with_difference_method(phone_intensities, screen_intensities, timestamps)

        # 方法3: 移动窗口分析
        print("\n方法3: 移动窗口分析")
        delay3, conf3 = self.analyze_with_moving_window(phone_intensities, screen_intensities, timestamps)

        # 比较结果
        results = {
            'correlation': {'delay': delay1, 'confidence': conf1},
            'difference': {'delay': delay2, 'confidence': conf2},
            'moving_window': {'delay': delay3, 'confidence': conf3}
        }

        # 选择最佳结果
        best_method = None
        best_delay = 0
        best_confidence = 0

        for method, result in results.items():
            if result['confidence'] > best_confidence:
                best_method = method
                best_delay = result['delay']
                best_confidence = result['confidence']

        # 可视化所有方法
        self.plot_multiple_methods(results, phone_intensities, screen_intensities, timestamps, corr1, lags1)

        return {
            'best_delay': best_delay,
            'best_confidence': best_confidence,
            'best_method': best_method,
            'all_results': results,
            'phone_intensities': phone_intensities,
            'screen_intensities': screen_intensities,
            'timestamps': timestamps
        }

    def generate_final_report(self, result, video_path):
        """生成最终报告"""
        if not result:
            return

        best_delay = result['best_delay']

        report_data = {
            'analysis_info': {
                'video_file': os.path.basename(video_path),
                'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'video_fps': self.video_fps,
                'output_directory': self.output_dir,
                'regions': {
                    'phone': self.phone_region,
                    'screen': self.screen_region
                }
            },
            'best_result': {
                'method': result['best_method'],
                'delay_seconds': best_delay,
                'delay_milliseconds': best_delay * 1000,
                'delay_frames': best_delay * self.video_fps,
                'confidence': result['best_confidence'],
                'direction': 'positive' if best_delay > 0 else 'negative'
            },
            'all_methods': result['all_results'],
            'data_summary': {
                'frames_analyzed': len(result['phone_intensities']),
                'duration_seconds': result['timestamps'][-1] if len(result['timestamps']) > 0 else 0,
                'mean_intensity_phone': float(np.mean(result['phone_intensities'])),
                'mean_intensity_screen': float(np.mean(result['screen_intensities']))
            }
        }

        # 保存详细报告
        report_path = f"{self.output_dir}/results/detailed_report.json"
        with open(report_path, 'w') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)

        # 生成简明的文本报告
        direction_note = "✅ 正延迟 (正常)" if best_delay > 0 else "⚠️  负延迟 (可能区域选择反了)"

        text_report = f"""
延迟分析报告
============

分析时间: {report_data['analysis_info']['analysis_time']}
视频文件: {report_data['analysis_info']['video_file']}
输出目录: {report_data['analysis_info']['output_directory']}

区域信息:
--------
手机区域: {report_data['analysis_info']['regions']['phone']}
屏幕区域: {report_data['analysis_info']['regions']['screen']}

最佳结果:
--------
分析方法: {report_data['best_result']['method']}
延迟: {report_data['best_result']['delay_seconds']:.4f} 秒
    = {report_data['best_result']['delay_milliseconds']:.1f} 毫秒
    = {report_data['best_result']['delay_frames']:.1f} 帧
置信度: {report_data['best_result']['confidence']:.1%}
延迟方向: {direction_note}

数据统计:
--------
分析帧数: {report_data['data_summary']['frames_analyzed']}
视频时长: {report_data['data_summary']['duration_seconds']:.1f} 秒
平均亮度(手机): {report_data['data_summary']['mean_intensity_phone']:.1f}
平均亮度(屏幕): {report_data['data_summary']['mean_intensity_screen']:.1f}

所有方法结果:
------------
"""
        for method, res in report_data['all_methods'].items():
            marker = "★" if method == report_data['best_result']['method'] else " "
            text_report += f"{marker} {method}: {res['delay']:.4f}s (置信度: {res['confidence']:.1%})\n"

        if best_delay < 0:
            text_report += f"\n建议:\n"
            text_report += f"- 检测到负延迟，可能区域选择反了\n"
            text_report += f"- 建议重新运行程序并交换区域选择\n"

        text_report_path = f"{self.output_dir}/results/summary_report.txt"
        with open(text_report_path, 'w', encoding='utf-8') as f:
            f.write(text_report)

        print(f"详细报告已保存: {report_path}")
        print(f"简明报告已保存: {text_report_path}")

        return report_data


def main():
    analyzer = OrganizedDelayAnalyzer(video_fps=30)

    print("内窥镜摄像头延迟分析系统")
    print("=" * 60)
    print("本程序用于分析内窥镜摄像头的处理延迟")
    print("通过比较手机秒表和屏幕显示的时间差异来计算延迟")
    print("=" * 60)

    # 选择视频文件
    video_path = analyzer.select_video_file()
    if not video_path:
        print("程序退出")
        return

    analyzer.video_path = video_path

    # 设置输出目录
    output_dir = analyzer.setup_output_directory(video_path)
    print(f"所有结果将保存到: {output_dir}")

    # 选择区域（带确认）
    if not analyzer.select_regions_with_confirmation(video_path):
        return

    # 运行多方法分析
    print("\n开始多方法延迟分析...")
    result = analyzer.analyze_with_multiple_methods(video_path, max_frames=800)

    if result:
        best_delay = result['best_delay']
        best_confidence = result['best_confidence']
        best_method = result['best_method']

        print(f"\n" + "=" * 60)
        print("最终分析结果")
        print("=" * 60)

        # 显示所有方法的结果
        for method, res in result['all_results'].items():
            marker = "★" if method == best_method else " "
            print(f"{marker} {method:15} : {res['delay']:.4f}s (置信度: {res['confidence']:.1%})")

        print(f"\n最佳结果: {best_method}")
        print(f"延迟: {best_delay:.4f} 秒")
        print(f"置信度: {best_confidence:.1%}")
        print(f"毫秒: {best_delay * 1000:.1f} ms")
        print(f"帧数: {best_delay * analyzer.video_fps:.1f} 帧")

        # 延迟方向判断
        if best_delay > 0:
            print("✅ 正延迟 - 结果正常")
        else:
            print("⚠️  负延迟 - 可能区域选择反了")

        # 生成最终报告
        print(f"\n生成报告...")
        report_data = analyzer.generate_final_report(result, video_path)

        print(f"\n分析完成!")
        print(f"所有文件已整理保存到: {output_dir}")

        # 显示最终提示
        print(f"\n" + "=" * 60)
        print("使用说明:")
        print(f"- 查看 {output_dir}/plots/ 目录下的分析图表")
        print(f"- 查看 {output_dir}/results/ 目录下的详细报告")
        print(f"- 如果结果是负延迟，建议重新运行并交换区域选择")
        print("=" * 60)


if __name__ == "__main__":
    main()