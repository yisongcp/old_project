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


class OrganizedDelayAnalyzer:
    def __init__(self, video_fps=30):
        self.video_fps = video_fps
        self.region1 = None
        self.region2 = None
        self.results = []
        self.output_dir = None

    def setup_output_directory(self, video_name):
        """设置输出目录"""
        # 创建基于时间戳的文件夹
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = os.path.splitext(os.path.basename(video_name))[0]
        self.output_dir = f"delay_analysis_{base_name}_{timestamp}"

        # 创建主目录和子目录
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

    def select_regions(self, video_path):
        """选择两个区域"""
        cap = cv2.VideoCapture(video_path)
        ret, frame = cap.read()
        cap.release()

        if not ret:
            print("无法读取视频帧")
            return False

        print("请选择手机秒表区域（参考时间）")
        self.region1 = cv2.selectROI("选择手机秒表区域", frame)
        cv2.destroyAllWindows()

        print("请选择屏幕显示时间区域（摄像头时间）")
        self.region2 = cv2.selectROI("选择屏幕时间区域", frame)
        cv2.destroyAllWindows()

        self.display_final_selection(frame)
        return True

    def display_final_selection(self, frame):
        """显示最终的区域选择"""
        display_frame = frame.copy()
        x1, y1, w1, h1 = [int(v) for v in self.region1]
        x2, y2, w2, h2 = [int(v) for v in self.region2]

        cv2.rectangle(display_frame, (x1, y1), (x1 + w1, y1 + h1), (0, 255, 0), 3)
        cv2.putText(display_frame, "Phone", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        cv2.rectangle(display_frame, (x2, y2), (x2 + w2, y2 + h2), (0, 0, 255), 3)
        cv2.putText(display_frame, "Screen", (x2, y2 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        cv2.imshow("Region Selection", display_frame)

        # 保存到输出目录
        regions_path = f"{self.output_dir}/regions_selection.jpg"
        cv2.imwrite(regions_path, display_frame)

        print("区域选择完成！按任意键继续...")
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        print(f"区域选择图已保存: {regions_path}")

    def debug_frame_analysis(self, video_path, sample_frames=[0, 100, 200, 300]):
        """调试分析：检查单个帧的特征"""
        cap = cv2.VideoCapture(video_path)

        print("\n=== 调试分析 ===")
        for frame_pos in sample_frames:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_pos)
            ret, frame = cap.read()

            if ret:
                x1, y1, w1, h1 = [int(v) for v in self.region1]
                x2, y2, w2, h2 = [int(v) for v in self.region2]

                region1 = frame[y1:y1 + h1, x1:x1 + w1]
                region2 = frame[y2:y2 + h2, x2:x2 + w2]

                # 分析两个区域
                stats1 = self.analyze_region(region1, f"phone_frame_{frame_pos}")
                stats2 = self.analyze_region(region2, f"screen_frame_{frame_pos}")

                print(f"\n帧 {frame_pos}:")
                print(f"  手机区域 - 亮度: {stats1['mean_intensity']:.1f}, 对比度: {stats1['contrast']:.1f}")
                print(f"  屏幕区域 - 亮度: {stats2['mean_intensity']:.1f}, 对比度: {stats2['contrast']:.1f}")
                print(f"  亮度差异: {abs(stats1['mean_intensity'] - stats2['mean_intensity']):.1f}")

        cap.release()

    def analyze_region(self, region, name):
        """分析单个区域的特征"""
        gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)

        stats = {
            'mean_intensity': np.mean(gray),
            'contrast': np.std(gray),
            'min_intensity': np.min(gray),
            'max_intensity': np.max(gray)
        }

        # 保存调试图像到debug目录
        debug_dir = f"{self.output_dir}/debug_images"
        cv2.imwrite(f"{debug_dir}/{name}.jpg", region)
        cv2.imwrite(f"{debug_dir}/{name}_gray.jpg", gray)

        return stats

    def extract_simple_intensity(self, video_path, max_frames=1000):
        """使用最简单的强度特征"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None, None, None

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        frames_to_process = min(total_frames, max_frames)

        intensities1 = []
        intensities2 = []
        timestamps = []

        print("提取简单强度特征...")

        frame_count = 0
        while frame_count < frames_to_process:
            ret, frame = cap.read()
            if not ret:
                break

            x1, y1, w1, h1 = [int(v) for v in self.region1]
            x2, y2, w2, h2 = [int(v) for v in self.region2]

            region1 = frame[y1:y1 + h1, x1:x1 + w1]
            region2 = frame[y2:y2 + h2, x2:x2 + w2]

            if region1.size > 0 and region2.size > 0:
                # 最简单的方法：直接计算平均亮度
                gray1 = cv2.cvtColor(region1, cv2.COLOR_BGR2GRAY)
                gray2 = cv2.cvtColor(region2, cv2.COLOR_BGR2GRAY)

                intensity1 = np.mean(gray1)
                intensity2 = np.mean(gray2)

                intensities1.append(intensity1)
                intensities2.append(intensity2)
                timestamps.append(frame_count / self.video_fps)

            frame_count += 1

            if frame_count % 100 == 0:
                print(f"已处理 {frame_count} 帧")

        cap.release()

        print(f"提取完成: {len(intensities1)} 帧")

        # 保存原始数据
        raw_data = {
            'intensities1': intensities1,
            'intensities2': intensities2,
            'timestamps': timestamps,
            'video_fps': self.video_fps
        }

        raw_data_path = f"{self.output_dir}/raw_data/intensity_data.json"
        with open(raw_data_path, 'w') as f:
            json.dump(raw_data, f, indent=2)
        print(f"原始数据已保存: {raw_data_path}")

        return np.array(intensities1), np.array(intensities2), np.array(timestamps)

    def find_delay_direct_correlation(self, seq1, seq2, timestamps):
        """直接互相关分析"""
        if len(seq1) < 10:
            return 0, 0, np.array([]), np.array([])

        # 简单的标准化
        seq1_norm = (seq1 - np.mean(seq1)) / (np.std(seq1) + 1e-8)
        seq2_norm = (seq2 - np.mean(seq2)) / (np.std(seq2) + 1e-8)

        # 计算互相关
        correlation = signal.correlate(seq1_norm, seq2_norm, mode='full')
        lags = signal.correlation_lags(len(seq1_norm), len(seq2_norm), mode='full')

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

    def analyze_with_difference_method(self, seq1, seq2, timestamps):
        """使用差分方法分析延迟"""
        if len(seq1) < 20:
            return 0, 0

        # 计算差分（变化量）
        diff1 = np.diff(seq1)
        diff2 = np.diff(seq2)

        # 找到显著变化的点
        threshold = np.std(diff1) * 2
        change_points1 = np.where(np.abs(diff1) > threshold)[0]
        change_points2 = np.where(np.abs(diff2) > threshold)[0]

        print(f"找到变化点: 手机 {len(change_points1)} 个, 屏幕 {len(change_points2)} 个")

        if len(change_points1) == 0 or len(change_points2) == 0:
            return 0, 0

        # 计算变化点之间的时间差
        delays = []
        for cp1 in change_points1[:10]:  # 只分析前10个变化点
            for cp2 in change_points2[:10]:
                if abs(cp1 - cp2) < 100:  # 合理的时间窗口
                    time_diff = (cp2 - cp1) * (timestamps[1] - timestamps[0])
                    if 0 < time_diff < 2.0:  # 合理的延迟范围
                        delays.append(time_diff)

        if len(delays) == 0:
            return 0, 0

        # 使用最常见的时间差
        delay_hist, bin_edges = np.histogram(delays, bins=50, range=(0, 2.0))
        most_common_bin = np.argmax(delay_hist)
        estimated_delay = (bin_edges[most_common_bin] + bin_edges[most_common_bin + 1]) / 2

        confidence = len(delays) / min(len(change_points1), len(change_points2))

        return estimated_delay, confidence

    def analyze_with_moving_window(self, seq1, seq2, timestamps):
        """移动窗口分析"""
        if len(seq1) < 50:
            return 0, 0

        window_size = min(100, len(seq1) // 4)
        delays = []
        correlations = []

        for start in range(0, len(seq1) - window_size, window_size // 2):
            end = start + window_size
            window_seq1 = seq1[start:end]
            window_seq2 = seq2[start:end]

            if len(window_seq1) < 10:
                continue

            # 标准化
            w1_norm = (window_seq1 - np.mean(window_seq1)) / (np.std(window_seq1) + 1e-8)
            w2_norm = (window_seq2 - np.mean(window_seq2)) / (np.std(window_seq2) + 1e-8)

            # 计算互相关
            corr = signal.correlate(w1_norm, w2_norm, mode='full')
            lags = signal.correlation_lags(len(w1_norm), len(w2_norm), mode='full')

            center = len(corr) // 2
            search_end = min(len(corr), center + 100)  # 搜索1秒内的延迟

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

        confidence = len(delays) / (len(seq1) // window_size)

        return weighted_delay, confidence

    def plot_multiple_methods(self, results, intensities1, intensities2, timestamps, correlation, lags):
        """绘制多方法分析结果"""
        plt.figure(figsize=(15, 10))

        # 1. 强度序列
        plt.subplot(2, 3, 1)
        plt.plot(timestamps, intensities1, 'g-', alpha=0.7, label='Phone')
        plt.plot(timestamps, intensities2, 'r-', alpha=0.7, label='Screen')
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

        # 显示0-2秒范围
        show_start = center_idx
        show_end = center_idx + int(2.0 / frame_interval) + 1
        show_end = min(show_end, len(correlation))

        plt.plot(lag_seconds[show_start:show_end], correlation[show_start:show_end], 'b-')
        plt.axvline(x=results['correlation']['delay'], color='red', linestyle='--',
                    label=f"Delay: {results['correlation']['delay']:.3f}s")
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
        # 根据置信度设置颜色
        for i, (bar, conf) in enumerate(zip(bars, confidences)):
            if conf > 0.7:
                bar.set_color('green')
            elif conf > 0.4:
                bar.set_color('orange')
            else:
                bar.set_color('red')

            # 在柱子上方显示置信度
            plt.text(i, delays[i] + 0.02, f'{conf:.1%}', ha='center', va='bottom')

        plt.title('Method Comparison')
        plt.ylabel('Delay (s)')
        plt.grid(True, alpha=0.3)

        # 4. 序列差分
        plt.subplot(2, 3, 4)
        diff1 = np.diff(intensities1)
        diff2 = np.diff(intensities2)
        diff_times = timestamps[1:]

        plt.plot(diff_times, diff1, 'g-', alpha=0.7, label='Phone Diff')
        plt.plot(diff_times, diff2, 'r-', alpha=0.7, label='Screen Diff')
        plt.title('Intensity Differences')
        plt.xlabel('Time (s)')
        plt.ylabel('Difference')
        plt.legend()
        plt.grid(True, alpha=0.3)

        # 5. 统计分析
        plt.subplot(2, 3, 5)
        stats_data = [
            np.mean(intensities1), np.std(intensities1),
            np.mean(intensities2), np.std(intensities2),
            np.mean(np.abs(diff1)), np.mean(np.abs(diff2))
        ]
        stats_labels = ['Mean1', 'Std1', 'Mean2', 'Std2', 'MeanDiff1', 'MeanDiff2']

        plt.bar(stats_labels, stats_data, alpha=0.7)
        plt.title('Statistical Properties')
        plt.xticks(rotation=45)
        plt.grid(True, alpha=0.3)

        # 6. 结果总结
        plt.subplot(2, 3, 6)
        plt.axis('off')

        summary_text = "Multiple Method Analysis\n\n"
        for method, result in results.items():
            summary_text += f"{method}:\n"
            summary_text += f"  Delay: {result['delay']:.4f}s\n"
            summary_text += f"  Confidence: {result['confidence']:.1%}\n\n"

        best_method = max(results.items(), key=lambda x: x[1]['confidence'])[0]
        best_delay = results[best_method]['delay']
        best_conf = results[best_method]['confidence']

        summary_text += f"Best Result:\n"
        summary_text += f"  Method: {best_method}\n"
        summary_text += f"  Delay: {best_delay:.4f}s\n"
        summary_text += f"  Confidence: {best_conf:.1%}\n"
        summary_text += f"  Frames: {best_delay * self.video_fps:.1f}\n"
        summary_text += f"  Milliseconds: {best_delay * 1000:.1f}ms"

        plt.text(0.1, 0.9, summary_text, fontsize=10, verticalalignment='top',
                 bbox=dict(boxstyle="round", facecolor="lightblue", alpha=0.8),
                 fontfamily='monospace')

        plt.tight_layout()

        # 保存到plots目录
        plot_path = f"{self.output_dir}/plots/multiple_methods_analysis.png"
        plt.savefig(plot_path, dpi=300, bbox_inches='tight')
        plt.show()
        print(f"分析图表已保存: {plot_path}")

    def analyze_with_multiple_methods(self, video_path, max_frames=1000):
        """使用多种方法分析，比较结果"""
        print("开始多方法延迟分析...")

        # 方法1: 简单强度互相关
        print("\n方法1: 简单强度互相关")
        intensities1, intensities2, timestamps = self.extract_simple_intensity(video_path, max_frames)

        if intensities1 is None or len(intensities1) < 20:
            print("数据不足")
            return None

        delay1, conf1, corr1, lags1 = self.find_delay_direct_correlation(intensities1, intensities2, timestamps)

        # 方法2: 差分方法
        print("\n方法2: 差分方法")
        delay2, conf2 = self.analyze_with_difference_method(intensities1, intensities2, timestamps)

        # 方法3: 移动窗口分析
        print("\n方法3: 移动窗口分析")
        delay3, conf3 = self.analyze_with_moving_window(intensities1, intensities2, timestamps)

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
        self.plot_multiple_methods(results, intensities1, intensities2, timestamps, corr1, lags1)

        return {
            'best_delay': best_delay,
            'best_confidence': best_confidence,
            'best_method': best_method,
            'all_results': results,
            'intensities1': intensities1,
            'intensities2': intensities2,
            'timestamps': timestamps
        }

    def generate_final_report(self, result, video_path):
        """生成最终报告"""
        if not result:
            return

        report_data = {
            'analysis_info': {
                'video_file': os.path.basename(video_path),
                'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'video_fps': self.video_fps,
                'output_directory': self.output_dir
            },
            'best_result': {
                'method': result['best_method'],
                'delay_seconds': result['best_delay'],
                'delay_milliseconds': result['best_delay'] * 1000,
                'delay_frames': result['best_delay'] * self.video_fps,
                'confidence': result['best_confidence']
            },
            'all_methods': result['all_results'],
            'data_summary': {
                'frames_analyzed': len(result['intensities1']),
                'duration_seconds': result['timestamps'][-1] if len(result['timestamps']) > 0 else 0,
                'mean_intensity_phone': float(np.mean(result['intensities1'])),
                'mean_intensity_screen': float(np.mean(result['intensities2']))
            }
        }

        # 保存详细报告
        report_path = f"{self.output_dir}/results/detailed_report.json"
        with open(report_path, 'w') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)

        # 生成简明的文本报告
        text_report = f"""
延迟分析报告
============

分析时间: {report_data['analysis_info']['analysis_time']}
视频文件: {report_data['analysis_info']['video_file']}
输出目录: {report_data['analysis_info']['output_directory']}

最佳结果:
--------
分析方法: {report_data['best_result']['method']}
延迟: {report_data['best_result']['delay_seconds']:.4f} 秒
    = {report_data['best_result']['delay_milliseconds']:.1f} 毫秒
    = {report_data['best_result']['delay_frames']:.1f} 帧
置信度: {report_data['best_result']['confidence']:.1%}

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
            text_report += f"{method}: {res['delay']:.4f}s (置信度: {res['confidence']:.1%})\n"

        text_report_path = f"{self.output_dir}/results/summary_report.txt"
        with open(text_report_path, 'w', encoding='utf-8') as f:
            f.write(text_report)

        print(f"详细报告已保存: {report_path}")
        print(f"简明报告已保存: {text_report_path}")

        return report_data


def main():
    analyzer = OrganizedDelayAnalyzer(video_fps=30)

    video_path = "4k摄像头延迟.mp4"

    print("组织化延迟分析系统")
    print("=" * 60)

    if not os.path.exists(video_path):
        print(f"错误: 视频文件 '{video_path}' 不存在!")
        return

    # 设置输出目录
    output_dir = analyzer.setup_output_directory(video_path)
    print(f"所有结果将保存到: {output_dir}")

    # 选择区域
    if not analyzer.select_regions(video_path):
        return

    # 先运行调试分析
    print("\n运行调试分析...")
    analyzer.debug_frame_analysis(video_path)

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

        # 生成最终报告
        print(f"\n生成报告...")
        report_data = analyzer.generate_final_report(result, video_path)

        print(f"\n分析完成!")
        print(f"所有文件已整理保存到: {output_dir}")
        print(f"目录结构:")
        print(f"  {output_dir}/")
        print(f"  ├── regions_selection.jpg")
        print(f"  ├── debug_images/")
        print(f"  ├── plots/")
        print(f"  ├── results/")
        print(f"  └── raw_data/")


if __name__ == "__main__":
    main()