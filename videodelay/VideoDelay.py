import cv2
import numpy as np
import pandas as pd
import os
import time
from datetime import datetime
from scipy import signal
from scipy.optimize import curve_fit
import matplotlib.pyplot as plt


class EndoscopeDelayAnalyzer:
    def __init__(self, video_fps=30):
        self.video_fps = video_fps
        self.region1 = None  # 手机秒表区域
        self.region2 = None  # 屏幕时间区域
        self.results = []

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
        cv2.putText(display_frame, "Phone Stopwatch", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        cv2.rectangle(display_frame, (x2, y2), (x2 + w2, y2 + h2), (0, 0, 255), 3)
        cv2.putText(display_frame, "Screen Time", (x2, y2 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        cv2.imshow("Region Selection", display_frame)
        cv2.imwrite("regions_selection.jpg", display_frame)
        print("区域选择完成！按任意键继续...")
        cv2.waitKey(0)
        cv2.destroyAllWindows()

    def extract_digit_change_features(self, video_path, frame_interval=1, max_frames=1000):
        """专门提取数字变化的特征"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            print("无法打开视频文件")
            return None, None, None

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        frames_to_process = min(total_frames, max_frames)

        # 多种特征序列
        features1 = []  # 区域1特征
        features2 = []  # 区域2特征
        timestamps = []

        frame_count = 0
        processed_count = 0

        print("开始提取数字变化特征...")
        start_time = time.time()

        # 用于保存变化检测的样本
        change_samples = []
        last_intensity1 = None
        last_intensity2 = None

        while frame_count < frames_to_process:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_count % frame_interval == 0:
                x1, y1, w1, h1 = [int(v) for v in self.region1]
                x2, y2, w2, h2 = [int(v) for v in self.region2]

                region1_img = frame[y1:y1 + h1, x1:x1 + w1]
                region2_img = frame[y2:y2 + h2, x2:x2 + w2]

                if region1_img.size > 0 and region2_img.size > 0:
                    # 方法1: 高对比度二值化（针对数字）
                    gray1 = cv2.cvtColor(region1_img, cv2.COLOR_BGR2GRAY)
                    gray2 = cv2.cvtColor(region2_img, cv2.COLOR_BGR2GRAY)

                    # 增强对比度
                    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
                    enhanced1 = clahe.apply(gray1)
                    enhanced2 = clahe.apply(gray2)

                    # 多种二值化方法
                    _, binary1_otsu = cv2.threshold(enhanced1, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                    _, binary2_otsu = cv2.threshold(enhanced2, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

                    # 自适应阈值（对光照变化更鲁棒）
                    binary1_adapt = cv2.adaptiveThreshold(enhanced1, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                                          cv2.THRESH_BINARY, 11, 2)
                    binary2_adapt = cv2.adaptiveThreshold(enhanced2, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                                          cv2.THRESH_BINARY, 11, 2)

                    # 计算多种特征
                    features_frame1 = []
                    features_frame2 = []

                    # 特征1: 白色像素比例（数字区域通常有特定比例）
                    white_ratio1_otsu = np.sum(binary1_otsu == 255) / binary1_otsu.size
                    white_ratio2_otsu = np.sum(binary2_otsu == 255) / binary2_otsu.size
                    white_ratio1_adapt = np.sum(binary1_adapt == 255) / binary1_adapt.size
                    white_ratio2_adapt = np.sum(binary2_adapt == 255) / binary2_adapt.size

                    features_frame1.extend([white_ratio1_otsu, white_ratio1_adapt])
                    features_frame2.extend([white_ratio2_otsu, white_ratio2_adapt])

                    # 特征2: 边缘密度（数字有丰富边缘）
                    edges1 = cv2.Canny(enhanced1, 50, 150)
                    edges2 = cv2.Canny(enhanced2, 50, 150)
                    edge_density1 = np.sum(edges1 > 0) / edges1.size
                    edge_density2 = np.sum(edges2 > 0) / edges2.size

                    features_frame1.append(edge_density1)
                    features_frame2.append(edge_density2)

                    # 特征3: 水平投影特征（数字的垂直分布）
                    horizontal_proj1 = np.sum(binary1_otsu == 255, axis=1)
                    horizontal_proj2 = np.sum(binary2_otsu == 255, axis=1)
                    proj_var1 = np.var(horizontal_proj1) if len(horizontal_proj1) > 0 else 0
                    proj_var2 = np.var(horizontal_proj2) if len(horizontal_proj2) > 0 else 0

                    features_frame1.append(proj_var1)
                    features_frame2.append(proj_var2)

                    # 特征4: 连通组件数量（数字通常有多个独立组件）
                    num_labels1, _, _, _ = cv2.connectedComponentsWithStats(binary1_otsu)
                    num_labels2, _, _, _ = cv2.connectedComponentsWithStats(binary2_otsu)
                    features_frame1.append(min(num_labels1 / 10, 1.0))  # 归一化
                    features_frame2.append(min(num_labels2 / 10, 1.0))

                    # 特征5: 亮度变化检测
                    current_intensity1 = np.mean(enhanced1)
                    current_intensity2 = np.mean(enhanced2)

                    if last_intensity1 is not None:
                        intensity_change1 = abs(current_intensity1 - last_intensity1)
                        intensity_change2 = abs(current_intensity2 - last_intensity2)
                        features_frame1.append(intensity_change1)
                        features_frame2.append(intensity_change2)
                    else:
                        features_frame1.append(0)
                        features_frame2.append(0)

                    last_intensity1 = current_intensity1
                    last_intensity2 = current_intensity2

                    features1.append(features_frame1)
                    features2.append(features_frame2)
                    timestamps.append(frame_count / self.video_fps)

                    processed_count += 1

                    # 检测显著变化并保存样本
                    if len(features1) > 1:
                        change_magnitude1 = np.linalg.norm(np.array(features1[-1]) - np.array(features1[-2]))
                        change_magnitude2 = np.linalg.norm(np.array(features2[-1]) - np.array(features2[-2]))

                        if change_magnitude1 > 0.1 or change_magnitude2 > 0.1:
                            change_samples.append({
                                'frame': frame_count,
                                'change1': change_magnitude1,
                                'change2': change_magnitude2,
                                'region1': region1_img.copy(),
                                'region2': region2_img.copy()
                            })

            frame_count += 1

            if frame_count % 100 == 0:
                elapsed = time.time() - start_time
                progress = (frame_count / frames_to_process) * 100
                print(f"进度: {progress:.1f}% - 已处理 {processed_count} 帧")

        cap.release()

        print(f"特征提取完成! 总共处理 {processed_count} 帧")
        print(f"检测到 {len(change_samples)} 个显著变化点")

        # 保存变化样本用于调试
        if change_samples:
            os.makedirs('change_detection', exist_ok=True)
            for i, sample in enumerate(change_samples[:20]):  # 保存前20个变化
                cv2.imwrite(f'change_detection/frame_{sample["frame"]}_phone.jpg', sample['region1'])
                cv2.imwrite(f'change_detection/frame_{sample["frame"]}_screen.jpg', sample['region2'])

        if processed_count == 0:
            return None, None, None

        return np.array(features1), np.array(features2), np.array(timestamps)

    def compute_feature_correlation(self, features1, features2):
        """计算特征序列的相关性"""
        # 对每个特征维度分别计算相关性，然后取平均
        correlations = []

        for i in range(features1.shape[1]):
            seq1 = features1[:, i]
            seq2 = features2[:, i]

            # 标准化
            seq1_norm = (seq1 - np.mean(seq1)) / (np.std(seq1) + 1e-8)
            seq2_norm = (seq2 - np.mean(seq2)) / (np.std(seq2) + 1e-8)

            # 计算互相关
            correlation = signal.correlate(seq1_norm, seq2_norm, mode='full', method='auto')
            correlations.append(correlation)

        # 平均所有特征维度的相关性
        avg_correlation = np.mean(correlations, axis=0)
        lags = signal.correlation_lags(len(features1), len(features2), mode='full')

        return avg_correlation, lags

    def find_digital_delay(self, correlation, lags, timestamps):
        """专门针对数字变化的延迟检测"""
        if len(correlation) == 0:
            return 0, 0, correlation, lags

        center_idx = len(correlation) // 2

        # 对于内窥镜延迟，通常在0.1-1秒范围内
        search_range_seconds = (0.05, 1.0)  # 50ms到1秒
        frame_interval = timestamps[1] - timestamps[0] if len(timestamps) > 1 else 1 / self.video_fps

        search_start_lag = int(search_range_seconds[0] / frame_interval)
        search_end_lag = int(search_range_seconds[1] / frame_interval)

        search_start = center_idx + search_start_lag
        search_end = center_idx + search_end_lag + 1

        # 确保索引有效
        search_start = max(center_idx + 1, search_start)
        search_end = min(len(correlation), search_end)

        if search_start >= search_end:
            return 0, 0, correlation, lags

        search_correlation = correlation[search_start:search_end]
        search_lags = lags[search_start:search_end]

        if len(search_correlation) == 0:
            return 0, 0, correlation, lags

        # 找到主要峰值
        peak_idx = np.argmax(search_correlation)
        main_delay_lag = search_lags[peak_idx]
        main_delay = main_delay_lag * frame_interval

        # 计算峰值显著性（置信度）
        peak_value = search_correlation[peak_idx]
        background_mean = np.mean(search_correlation)
        background_std = np.std(search_correlation)

        if background_std > 0:
            peak_significance = (peak_value - background_mean) / background_std
        else:
            peak_significance = 0

        # 转换为0-1的置信度
        confidence = min(1.0, max(0.0, peak_significance / 5.0))  # 假设5σ对应100%置信度

        return main_delay, confidence, correlation, lags

    def analyze_endoscope_delay(self, video_path, frame_interval=1, max_frames=600):
        """专门针对内窥镜延迟的分析"""
        print("开始内窥镜延迟分析...")

        # 1. 提取数字变化特征
        features1, features2, timestamps = self.extract_digit_change_features(
            video_path, frame_interval, max_frames
        )

        if features1 is None or len(features1) < 20:
            print("无法提取足够的特征数据")
            return None

        print(f"特征维度: {features1.shape[1]}")
        print(f"序列长度: {len(features1)} 帧")

        # 2. 计算特征相关性
        print("计算特征相关性...")
        correlation, lags = self.compute_feature_correlation(features1, features2)

        # 3. 找到数字变化延迟
        time_delay, confidence, correlation, lags = self.find_digital_delay(correlation, lags, timestamps)

        # 4. 可视化结果
        self.plot_endoscope_results(features1, features2, correlation, lags, time_delay, confidence, timestamps)

        return {
            'optimal_delay': time_delay,
            'confidence': confidence,
            'features1': features1,
            'features2': features2,
            'correlation': correlation,
            'lags': lags,
            'timestamps': timestamps
        }

    def plot_endoscope_results(self, features1, features2, correlation, lags, time_delay, confidence, timestamps):
        """绘制内窥镜延迟分析结果"""
        plt.figure(figsize=(16, 12))

        # 1. 主要特征序列对比
        plt.subplot(3, 2, 1)
        main_feature1 = features1[:, 0]  # 白色像素比例
        main_feature2 = features2[:, 0]
        plt.plot(timestamps, main_feature1, 'g-', alpha=0.8, linewidth=2, label='Phone (White Ratio)')
        plt.plot(timestamps, main_feature2, 'r-', alpha=0.8, linewidth=2, label='Screen (White Ratio)')
        plt.title('Main Feature: White Pixel Ratio')
        plt.xlabel('Time (seconds)')
        plt.ylabel('Feature Value')
        plt.legend()
        plt.grid(True, alpha=0.3)

        # 2. 边缘密度特征
        plt.subplot(3, 2, 2)
        edge_feature1 = features1[:, 2]  # 边缘密度
        edge_feature2 = features2[:, 2]
        plt.plot(timestamps, edge_feature1, 'g-', alpha=0.8, linewidth=2, label='Phone (Edge Density)')
        plt.plot(timestamps, edge_feature2, 'r-', alpha=0.8, linewidth=2, label='Screen (Edge Density)')
        plt.title('Feature: Edge Density')
        plt.xlabel('Time (seconds)')
        plt.ylabel('Feature Value')
        plt.legend()
        plt.grid(True, alpha=0.3)

        # 3. 互相关函数（聚焦在合理范围）
        plt.subplot(3, 2, 3)
        center_idx = len(correlation) // 2
        frame_interval = timestamps[1] - timestamps[0] if len(timestamps) > 1 else 1 / self.video_fps
        lag_seconds = lags * frame_interval

        # 显示0-1秒范围
        show_range = (0, 1.0)  # 秒
        start_idx = center_idx + int(show_range[0] / frame_interval)
        end_idx = center_idx + int(show_range[1] / frame_interval) + 1
        start_idx = max(center_idx, start_idx)
        end_idx = min(len(correlation), end_idx)

        plt.plot(lag_seconds[start_idx:end_idx], correlation[start_idx:end_idx], 'b-', linewidth=2)
        plt.axvline(x=time_delay, color='red', linestyle='--', linewidth=3,
                    label=f'Optimal Delay: {time_delay:.3f}s')
        plt.title('Cross-Correlation (0-1s range)')
        plt.xlabel('Delay (seconds)')
        plt.ylabel('Correlation')
        plt.legend()
        plt.grid(True, alpha=0.3)

        # 4. 特征变化幅度
        plt.subplot(3, 2, 4)
        changes1 = np.linalg.norm(np.diff(features1, axis=0), axis=1)
        changes2 = np.linalg.norm(np.diff(features2, axis=0), axis=1)
        change_timestamps = timestamps[1:]

        plt.plot(change_timestamps, changes1, 'g-', alpha=0.7, label='Phone Changes')
        plt.plot(change_timestamps, changes2, 'r-', alpha=0.7, label='Screen Changes')
        plt.title('Feature Change Magnitude')
        plt.xlabel('Time (seconds)')
        plt.ylabel('Change Magnitude')
        plt.legend()
        plt.grid(True, alpha=0.3)

        # 5. 所有特征的均值序列
        plt.subplot(3, 2, 5)
        mean_features1 = np.mean(features1, axis=1)
        mean_features2 = np.mean(features2, axis=1)

        plt.plot(timestamps, mean_features1, 'g-', alpha=0.8, linewidth=2, label='Phone (Mean Features)')
        plt.plot(timestamps, mean_features2, 'r-', alpha=0.8, linewidth=2, label='Screen (Mean Features)')
        plt.title('Average of All Features')
        plt.xlabel('Time (seconds)')
        plt.ylabel('Average Feature Value')
        plt.legend()
        plt.grid(True, alpha=0.3)

        # 6. 分析总结
        plt.subplot(3, 2, 6)
        plt.axis('off')

        summary_text = f"""
Endoscope Delay Analysis

Optimal Delay: {time_delay:.4f} s
Confidence: {confidence:.1%}
Delay in ms: {time_delay * 1000:.1f} ms
Equivalent Frames: {time_delay * self.video_fps:.1f}

Analysis Info:
Frames Analyzed: {len(features1)}
Duration: {timestamps[-1]:.1f} s
Features Used: {features1.shape[1]}
Frame Rate: {self.video_fps} fps

Confidence Levels:
> 80%: High reliability
40-80%: Moderate
< 40%: Low (suggest re-analysis)
        """
        plt.text(0.1, 0.9, summary_text, fontsize=11, verticalalignment='top',
                 bbox=dict(boxstyle="round", facecolor="lightyellow", alpha=0.8),
                 fontfamily='monospace')

        plt.tight_layout()
        plt.savefig('endoscope_delay_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()


def main():
    analyzer = EndoscopeDelayAnalyzer(video_fps=30)

    # 替换为你的视频路径
    video_path = "4k摄像头延迟.mp4"

    print("延迟分析V1.0.0")
    print("=" * 60)
    print("使用说明:")
    print("1. 选择手机秒表区域（参考时间）")
    print("2. 选择屏幕显示时间区域（摄像头时间）")
    print("3. 程序会自动分析数字变化的延迟")
    print("=" * 60)

    if not os.path.exists(video_path):
        print(f"错误: 视频文件 '{video_path}' 不存在!")
        return

    # 1. 选择区域
    if not analyzer.select_regions(video_path):
        return

    # 2. 运行专门的内窥镜延迟分析
    start_time = time.time()

    print("\n开始内窥镜专用延迟分析...")
    result = analyzer.analyze_endoscope_delay(video_path, frame_interval=1, max_frames=3000)

    analysis_time = time.time() - start_time

    # 3. 显示结果
    if result:
        delay = result['optimal_delay']
        confidence = result['confidence']

        print(f"\n" + "=" * 60)
        print("内窥镜延迟分析结果")
        print("=" * 60)
        print(f"最优延迟: {delay:.4f} 秒")
        print(f"置信度: {confidence:.1%}")
        print(f"毫秒: {delay * 1000:.1f} ms")
        print(f"帧数: {delay * analyzer.video_fps:.1f} 帧")
        print(f"分析耗时: {analysis_time:.1f} 秒")

        # 置信度评估
        if confidence > 0.8:
            print("✅ 结果可靠性: 高")
        elif confidence > 0.4:
            print("⚠️  结果可靠性: 中")
        else:
            print("❌ 结果可靠性: 低 - 建议重新分析或检查视频质量")

        # 保存结果
        import json
        results_dict = {
            'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'video_fps': analyzer.video_fps,
            'delay_seconds': float(delay),
            'delay_milliseconds': float(delay * 1000),
            'delay_frames': float(delay * analyzer.video_fps),
            'confidence': float(confidence),
            'analysis_duration': float(analysis_time),
            'reliability': 'High' if confidence > 0.8 else 'Medium' if confidence > 0.4 else 'Low'
        }

        with open('endoscope_delay_results.json', 'w') as f:
            json.dump(results_dict, f, indent=2, ensure_ascii=False)

        print(f"\n详细结果已保存到: endoscope_delay_results.json")

    else:
        print("分析失败，请检查视频文件和区域选择")


if __name__ == "__main__":
    main()