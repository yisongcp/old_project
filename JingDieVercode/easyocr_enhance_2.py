import easyocr
import cv2
import numpy as np
from typing import List, Optional, Tuple
from collections import Counter
import re
import logging
import warnings

warnings.filterwarnings('ignore')

# 设置日志
logging.basicConfig(level=logging.WARNING)  # 降低日志级别，只显示警告和错误
logger = logging.getLogger(__name__)


class EnhancedCaptchaRecognizer:
    def __init__(self, languages: List[str] = ['en']):
        """
        增强版验证码识别器

        Args:
            languages: 语言列表
        """
        # 初始化EasyOCR阅读器
        self.reader = easyocr.Reader(
            languages,
            gpu=False,
            recog_network='english_g2',
            download_enabled=True
        )

        # 小写字母和大写字母分开处理
        self.lowercase_chars = 'abcdefghijklmnopqrstuvwxyz'
        self.uppercase_chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        self.digits = '0123456789'
        self.allowed_chars = self.lowercase_chars + self.uppercase_chars + self.digits

        # 修正字符映射 - 移除 z->2 和 Z->2 的错误映射
        self.char_mapping = {
            # 常见误识别映射
            '1': 'i', 'l': 'i', '|': 'i',
            '0': 'o',
            '5': 's',
            # 注意：这里移除了 z->2 和 Z->2 的映射！
            # 'z': '2', 'Z': '2',  # 这行被删除了
            '8': 'B',
            '9': 'g',
            # 大小写混淆
            'V': 'v', 'U': 'u', 'W': 'w', 'X': 'x', 'Y': 'y', 'Z': 'z',
            'v': 'V', 'u': 'U', 'w': 'W', 'x': 'X', 'y': 'Y', 'z': 'Z'
        }

        # 保留特定字符的原始形式（根据你的验证码特点）
        self.preserve_case_for = ['V', 'P', 'T']  # 这些保持大写

    def clean_text(self, text: str) -> str:
        """
        清理识别文本，去除明显错误的字符

        Args:
            text: 原始识别文本

        Returns:
            清理后的文本
        """
        if not text:
            return ""

        # 只保留允许的字符
        cleaned = ''.join([c for c in text if c in self.allowed_chars])

        # 如果包含常见错误模式，进行修正
        # 例如：连续大写字母可能正确
        # 单独的小写i可能被识别为大写I

        return cleaned

    def recognize_with_different_orientations(self, image_path: str) -> List[Tuple[str, float]]:
        """
        尝试不同图像方向和参数进行识别

        Returns:
            识别结果列表 [(text, confidence), ...]
        """
        all_results = []

        # 读取原始图像
        img = cv2.imread(image_path)
        if img is None:
            logger.error(f"无法读取图像: {image_path}")
            return all_results

        # 尝试不同的图像处理（轻微调整）
        image_variants = [
            ("original", img),
            ("bright", self.adjust_brightness(img, 1.2)),
            ("dark", self.adjust_brightness(img, 0.8)),
            ("contrast", self.adjust_contrast(img, 1.3)),
        ]

        # 不同的OCR参数组合
        param_combinations = [
            # 组合1：宽松设置，尽量识别所有字符
            {
                'text_threshold': 0.2,
                'low_text': 0.1,
                'link_threshold': 0.1,
                'width_ths': 0.3,
                'decoder': 'greedy',
                'beamWidth': 15,
                'contrast_ths': 0.05,
                'adjust_contrast': 0.8,
                'detail': 0,
                'allowlist': self.allowed_chars,
                'paragraph': False,
                'batch_size': 1
            },
            # 组合2：严格设置，减少误识别
            {
                'text_threshold': 0.7,
                'low_text': 0.5,
                'link_threshold': 0.5,
                'width_ths': 0.7,
                'decoder': 'beamsearch',
                'beamWidth': 3,
                'detail': 0,
                'allowlist': self.allowed_chars,
                'paragraph': False,
                'batch_size': 1
            },
            # 组合3：中等设置
            {
                'text_threshold': 0.5,
                'low_text': 0.3,
                'link_threshold': 0.3,
                'width_ths': 0.5,
                'decoder': 'greedy',
                'beamWidth': 10,
                'mag_ratio': 1.5,
                'detail': 0,
                'allowlist': self.allowed_chars,
                'paragraph': False,
                'batch_size': 1
            }
        ]

        for variant_name, variant_img in image_variants:
            # 保存临时图像
            temp_path = f"temp_{variant_name}.png"
            cv2.imwrite(temp_path, variant_img)

            for params in param_combinations:
                try:
                    results = self.reader.readtext(temp_path, **params)

                    # 处理识别结果
                    for result in results:
                        if isinstance(result, tuple) and len(result) >= 2:
                            text, bbox, confidence = result[0], result[1], result[2] if len(result) > 2 else 0.5
                        else:
                            text, confidence = result, 0.5

                        # 清理文本
                        cleaned_text = self.clean_text(text)

                        if cleaned_text:
                            # 根据图像变体和参数组合调整置信度
                            adjusted_confidence = confidence
                            if variant_name != "original":
                                adjusted_confidence *= 0.9  # 非原始图像置信度稍低

                            all_results.append((cleaned_text, adjusted_confidence))
                            logger.debug(
                                f"变体 '{variant_name}', 参数组合识别到: {cleaned_text} (置信度: {adjusted_confidence:.2f})")

                except Exception as e:
                    logger.debug(f"识别失败: {e}")

            # 清理临时文件
            import os
            if os.path.exists(temp_path):
                os.remove(temp_path)

        return all_results

    def adjust_brightness(self, img: np.ndarray, factor: float) -> np.ndarray:
        """调整图像亮度"""
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        hsv = np.array(hsv, dtype=np.float64)
        hsv[:, :, 2] = hsv[:, :, 2] * factor
        hsv[:, :, 2][hsv[:, :, 2] > 255] = 255
        hsv = np.array(hsv, dtype=np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

    def adjust_contrast(self, img: np.ndarray, factor: float) -> np.ndarray:
        """调整图像对比度"""
        mean = np.mean(img)
        return np.clip((img - mean) * factor + mean, 0, 255).astype(np.uint8)

    def analyze_results_pattern(self, results: List[Tuple[str, float]], expected_length: int = 4) -> dict:
        """
        分析识别结果的模式

        Args:
            results: 识别结果列表
            expected_length: 期望长度

        Returns:
            分析结果
        """
        analysis = {
            'all_texts': [text for text, _ in results],
            'text_counter': Counter([text for text, _ in results]),
            'length_counter': Counter([len(text) for text, _ in results]),
            'char_frequency': Counter(),
            'position_chars': [Counter() for _ in range(expected_length)],
            'z2_conflicts': []  # 新增：记录z和2的冲突位置
        }

        # 统计字符频率
        for text, _ in results:
            analysis['char_frequency'].update(text)
            for i, char in enumerate(text[:expected_length]):
                if i < expected_length:
                    analysis['position_chars'][i].update(char)

        # 分析z和2的冲突
        for i in range(expected_length):
            if i < len(analysis['position_chars']):
                pos_chars = analysis['position_chars'][i]
                has_z = any(c in pos_chars for c in ['z', 'Z'])
                has_2 = '2' in pos_chars
                if has_z and has_2:
                    analysis['z2_conflicts'].append(i)

        logger.info(f"所有识别结果: {set(analysis['all_texts'])}")
        logger.info(f"结果统计: {analysis['text_counter'].most_common(10)}")
        logger.info(f"长度分布: {dict(analysis['length_counter'])}")
        if analysis['z2_conflicts']:
            logger.info(f"z/2冲突位置: {analysis['z2_conflicts']}")

        return analysis

    def reconstruct_from_pattern(self, analysis: dict, expected_length: int = 4) -> str:
        """
        根据模式分析重构验证码

        Args:
            analysis: 分析结果
            expected_length: 期望长度

        Returns:
            重构的验证码
        """
        # 优先选择出现次数最多的完整文本
        most_common_texts = analysis['text_counter'].most_common()

        # 首先尝试找长度符合期望的
        for text, count in most_common_texts:
            if len(text) == expected_length and count >= 2:  # 至少出现2次
                logger.info(f"选择完整匹配: {text} (出现{count}次)")
                return text

        # 如果没有完美匹配，尝试根据字符位置频率重构
        logger.info("尝试根据字符位置频率重构...")

        reconstructed = ""
        for i in range(expected_length):
            if i < len(analysis['position_chars']):
                position_counter = analysis['position_chars'][i]
                if position_counter:
                    # 如果是z/2冲突位置，智能选择
                    if i in analysis['z2_conflicts']:
                        # 统计z/Z和2的出现次数
                        z_count = position_counter.get('z', 0) + position_counter.get('Z', 0)
                        two_count = position_counter.get('2', 0)

                        # 选择出现次数更多的
                        if z_count > two_count:
                            # 选择出现更多的z或Z
                            if position_counter.get('z', 0) >= position_counter.get('Z', 0):
                                selected_char = 'z'
                            else:
                                selected_char = 'Z'
                        elif two_count > z_count:
                            selected_char = '2'
                        else:
                            # 次数相等，从最常见文本中选择
                            for text, _ in most_common_texts:
                                if len(text) > i:
                                    selected_char = text[i]
                                    break
                            else:
                                selected_char = position_counter.most_common(1)[0][0]

                        reconstructed += selected_char
                        logger.info(f"位置{i}[z/2冲突]: 选择 '{selected_char}' (z/Z:{z_count}, 2:{two_count})")
                    else:
                        most_common_char = position_counter.most_common(1)[0][0]
                        reconstructed += most_common_char
                        logger.info(f"位置{i}: 选择字符 '{most_common_char}'")
                else:
                    # 如果该位置没有字符数据，尝试从完整文本中获取
                    for text, _ in most_common_texts:
                        if len(text) > i:
                            reconstructed += text[i]
                            logger.info(f"位置{i}: 从完整文本借用字符 '{text[i]}'")
                            break
                    else:
                        reconstructed += "?"  # 未知字符

        return reconstructed

    def apply_char_mapping(self, text: str) -> str:
        """
        应用字符映射修正（处理除了z/2之外的其他映射）

        Args:
            text: 原始文本

        Returns:
            修正后的文本
        """
        if not text:
            return text

        mapped = []
        for char in text:
            if char in self.char_mapping:
                mapped.append(self.char_mapping[char])
            else:
                mapped.append(char)

        return ''.join(mapped)

    def apply_smart_corrections(self, text: str, analysis: dict) -> str:
        """
        应用智能修正
        Args:
            text: 原始文本
            analysis: 分析结果
        Returns:
            修正后的文本
        """
        if not text or len(text) < 2:
            return text

        # 先应用基础字符映射（除了z/2）
        text = self.apply_char_mapping(text)

        corrected = list(text)

        # 根据你的例子修正特定模式
        # 规则1：如果以小写i开头，但被识别为其他字符
        if len(text) >= 2:
            # 检查第一个字符是否应该是小写i
            first_char_freq = analysis['position_chars'][0] if len(analysis['position_chars']) > 0 else Counter()
            if first_char_freq:
                most_common_first = first_char_freq.most_common(1)[0][0]
                if most_common_first in ['i', '1', 'l', 'I']:
                    corrected[0] = 'i'
                    logger.info(f"修正第一个字符为 'i'")

            # 规则2：检查常见的大小写模式
            # 在验证码中，经常是大小写混合，如 iVpt

            # # 规则3：如果字符在 preserve_case_for 中，确保大写
            # for i, char in enumerate(corrected):
            #     if char.upper() in self.preserve_case_for:
            #         corrected[i] = char.upper()

        result = ''.join(corrected)

        # 确保长度不超过期望
        expected_length = len(analysis['position_chars'])
        if expected_length > 0 and len(result) > expected_length:
            result = result[:expected_length]

        return result

    def recognize_captcha(self, image_path: str, expected_length: int = 4) -> str:
        """
        主识别函数

        Args:
            image_path: 图像路径
            expected_length: 期望长度

        Returns:
            识别结果
        """
        try:
            # 1. 多次不同参数识别
            logger.info(f"开始识别验证码: {image_path}")
            all_results = self.recognize_with_different_orientations(image_path)

            if not all_results:
                logger.warning("所有识别尝试均未返回结果，尝试原始图像识别...")
                # 最后尝试原始图像
                results = self.reader.readtext(
                    image_path,
                    detail=0,
                    allowlist=self.allowed_chars,
                    text_threshold=0.1,
                    low_text=0.05
                )
                if results:
                    text = self.clean_text(''.join(results))
                    if text:
                        all_results.append((text, 0.3))

            if not all_results:
                logger.error("完全无法识别验证码")
                return ""

            # 2. 分析识别结果
            analysis = self.analyze_results_pattern(all_results, expected_length)

            # 3. 重构验证码
            reconstructed = self.reconstruct_from_pattern(analysis, expected_length)

            # 4. 应用智能修正
            final_result = self.apply_smart_corrections(reconstructed, analysis)

            # 5. 验证结果
            if len(final_result) != expected_length:
                logger.warning(f"结果长度不符: {final_result} (期望: {expected_length})")
                # 尝试从最常见的完整结果中选择
                most_common = analysis['text_counter'].most_common(1)
                if most_common:
                    alt_result = most_common[0][0]
                    if len(alt_result) == expected_length:
                        final_result = alt_result
                        logger.info(f"改用完整匹配结果: {final_result}")

            logger.info(f"最终识别结果: {final_result}")
            return final_result

        except Exception as e:
            logger.error(f"验证码识别异常: {e}", exc_info=True)
            return ""

    def batch_test(self, image_paths: List[str], expected_results: List[str] = None) -> dict:
        """
        批量测试识别准确率

        Args:
            image_paths: 图像路径列表
            expected_results: 期望结果列表（可选）

        Returns:
            测试结果
        """
        test_results = {
            'total': len(image_paths),
            'correct': 0,
            'incorrect': 0,
            'failed': 0,
            'details': []
        }

        for i, img_path in enumerate(image_paths):
            try:
                expected = expected_results[i] if expected_results and i < len(expected_results) else None
                result = self.recognize_captcha(img_path)

                is_correct = (expected is not None and result == expected)

                test_results['details'].append({
                    'image': img_path,
                    'result': result,
                    'expected': expected,
                    'correct': is_correct
                })

                if is_correct:
                    test_results['correct'] += 1
                    print(f"✓ {img_path}: {result} (期望: {expected})")
                else:
                    test_results['incorrect'] += 1
                    if expected:
                        print(f"✗ {img_path}: {result} (期望: {expected})")
                    else:
                        print(f"？ {img_path}: {result}")

            except Exception as e:
                test_results['failed'] += 1
                test_results['details'].append({
                    'image': img_path,
                    'error': str(e)
                })
                print(f"⚠ {img_path}: 识别失败 - {e}")

        if expected_results:
            accuracy = test_results['correct'] / test_results['total'] * 100
            print(f"\n准确率: {accuracy:.1f}% ({test_results['correct']}/{test_results['total']})")

        return test_results


# 兼容原版的函数
def recognize_captcha(image_path: str) -> str:
    """
    与原版兼容的识别函数

    Args:
        image_path: 图像路径

    Returns:
        识别结果
    """
    recognizer = EnhancedCaptchaRecognizer()
    return recognizer.recognize_captcha(image_path)


# 使用示例
if __name__ == "__main__":
    # 单张图片识别
    # captcha_text = recognize_captcha('images/1.jpg')
    # print(f"识别结果: {captcha_text}")

    # 批量测试（如果有多个样本）
    images = ['images/1.jpg', 'images/2.jpg', 'images/3.jpg', 'images/4.jpg', 'images/5.jpg', 'images/6.jpg',
              'images/7.jpg', 'images/8.jpg', 'images/9.jpg', 'images/10.jpg']
    expected = ['fiBi', 'TSqa', 'qZRn', '4Yvh', 'zvsf', 'XLjR', 'jwAZ', 'EcEj', '8pMN', 'yj35']  # 对应的正确结果
    recognizer = EnhancedCaptchaRecognizer()
    results = recognizer.batch_test(images, expected)