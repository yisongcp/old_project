import easyocr
import cv2
import numpy as np
from PIL import Image
import matplotlib.pyplot as plt
from typing import List, Tuple


class CaptchaRecognizer:
    def __init__(self, lang_list=['en'], gpu=False):
        """
        初始化EasyOCR阅读器
        Args:
            lang_list: 语言列表
            gpu: 是否使用GPU加速
        """
        self.reader = easyocr.Reader(lang_list, gpu=gpu)

    def preprocess_image(self, image_path: str) -> np.ndarray:
        """
        预处理验证码图片
        Args:
            image_path: 图片路径或numpy数组
        Returns:
            预处理后的图片
        """
        # 读取图片
        if isinstance(image_path, str):
            img = cv2.imread(image_path)
        else:
            img = image_path.copy()

        if img is None:
            raise ValueError(f"无法读取图片: {image_path}")

        # 转换为灰度图
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # 方法1: 使用阈值处理去除浅灰色横线
        _, thresh1 = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)

        # 方法2: 使用自适应阈值（对光照不均匀的图片效果更好）
        thresh2 = cv2.adaptiveThreshold(gray, 255,
                                        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                        cv2.THRESH_BINARY, 11, 2)

        # 方法3: 形态学操作去除细线
        kernel_horizontal = np.array([[1, 1, 1, 1, 1],
                                      [1, 1, 1, 1, 1],
                                      [1, 1, 1, 1, 1],
                                      [1, 1, 1, 1, 1],
                                      [1, 1, 1, 1, 1]], dtype=np.uint8)

        kernel_vertical = np.array([[1, 1, 1, 1, 1],
                                    [1, 1, 1, 1, 1],
                                    [1, 1, 1, 1, 1],
                                    [1, 1, 1, 1, 1],
                                    [1, 1, 1, 1, 1]], dtype=np.uint8)

        # 开运算去除横线
        opened = cv2.morphologyEx(thresh1, cv2.MORPH_OPEN, kernel_horizontal)

        # 闭运算连接字符
        closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel_vertical)

        # 方法4: 根据颜色分离（针对您的特定颜色要求）
        if isinstance(image_path, str):
            color_img = cv2.imread(image_path)
        else:
            color_img = image_path.copy()

        # 将BGR转换为RGB
        color_img_rgb = cv2.cvtColor(color_img, cv2.COLOR_BGR2RGB)

        # 定义颜色范围（您可以根据实际情况调整）
        # 蓝色（第一位）
        lower_blue = np.array([100, 0, 0])
        upper_blue = np.array([255, 100, 100])
        mask_blue = cv2.inRange(color_img_rgb, lower_blue, upper_blue)

        # 蓝紫色（第二位）
        lower_purple = np.array([100, 0, 100])
        upper_purple = np.array([200, 100, 200])
        mask_purple = cv2.inRange(color_img_rgb, lower_purple, upper_purple)

        # 黑色（第三位）
        lower_black = np.array([0, 0, 0])
        upper_black = np.array([50, 50, 50])
        mask_black = cv2.inRange(color_img_rgb, lower_black, upper_black)

        # 棕色（第四位）
        lower_brown = np.array([100, 50, 0])
        upper_brown = np.array([200, 150, 100])
        mask_brown = cv2.inRange(color_img_rgb, lower_brown, upper_brown)

        # 合并所有颜色掩码
        color_mask = cv2.bitwise_or(mask_blue, mask_purple)
        color_mask = cv2.bitwise_or(color_mask, mask_black)
        color_mask = cv2.bitwise_or(color_mask, mask_brown)

        # 应用颜色掩码
        color_filtered = cv2.bitwise_and(gray, gray, mask=color_mask)

        # 增强对比度
        alpha = 2.0  # 对比度增强系数
        beta = 0  # 亮度调整
        enhanced = cv2.convertScaleAbs(color_filtered, alpha=alpha, beta=beta)

        # 使用CLAHE增强局部对比度
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        clahe_img = clahe.apply(enhanced)

        # 最终阈值处理
        _, final_thresh = cv2.threshold(clahe_img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # 反色（如果需要）
        final_thresh = cv2.bitwise_not(final_thresh)

        return final_thresh

    def recognize_captcha(self, image_path: str, use_color_info: bool = True) -> Tuple[str, List]:
        """
        识别验证码
        Args:
            image_path: 图片路径或numpy数组
            use_color_info: 是否使用颜色信息进行后处理
        Returns:
            (识别结果, 详细信息列表)
        """
        # 预处理图片
        processed_img = self.preprocess_image(image_path)

        # 使用EasyOCR识别
        results = self.reader.readtext(processed_img,
                                       detail=1,
                                       allowlist='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
                                       paragraph=False)

        # 按照x坐标排序（从左到右）
        results.sort(key=lambda x: x[0][0][0])

        # 提取文本
        captcha_text = ''.join([result[1] for result in results])

        # 如果使用颜色信息且验证码长度已知为4位
        if use_color_info and len(captcha_text) >= 4:
            captcha_text = captcha_text[:4]  # 只取前4位
            # 这里可以添加基于颜色的后处理逻辑
            # 例如：根据颜色特征调整识别结果

        return captcha_text, results

    def recognize_with_confidence(self, image_path: str, confidence_threshold: float = 0.5) -> dict:
        """
        带置信度的验证码识别
        Args:
            image_path: 图片路径
            confidence_threshold: 置信度阈值
        Returns:
            包含识别结果和置信度的字典
        """
        # 预处理图片
        processed_img = self.preprocess_image(image_path)

        # 多次识别以提高准确率
        all_results = []
        for _ in range(3):  # 尝试3次
            results = self.reader.readtext(processed_img,
                                           detail=1,
                                           allowlist='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz')
            all_results.extend(results)

        # 按照x坐标排序并过滤低置信度的结果
        filtered_results = [r for r in all_results if r[2] > confidence_threshold]

        if filtered_results:
            # 按x坐标分组（处理同一个字符被多次识别的情况）
            groups = {}
            for result in filtered_results:
                x_center = (result[0][0][0] + result[0][2][0]) / 2
                found_group = False
                for group_key in groups.keys():
                    if abs(x_center - group_key) < 10:  # 10像素内的认为是同一个字符
                        groups[group_key].append(result)
                        found_group = True
                        break
                if not found_group:
                    groups[x_center] = [result]

            # 在每个组中选择置信度最高的结果
            final_results = []
            for x_center in sorted(groups.keys()):
                group_results = groups[x_center]
                best_result = max(group_results, key=lambda x: x[2])
                final_results.append(best_result)

            # 组合最终结果
            captcha_text = ''.join([r[1] for r in final_results])

            # 限制长度为4（根据您的描述）
            if len(captcha_text) > 4:
                captcha_text = captcha_text[:4]

            avg_confidence = np.mean([r[2] for r in final_results])

            return {
                'text': captcha_text,
                'confidence': avg_confidence,
                'details': final_results
            }
        else:
            return {
                'text': '',
                'confidence': 0.0,
                'details': []
            }

    def visualize_results(self, image_path: str, save_path: str = None):
        """
        可视化识别结果
        Args:
            image_path: 图片路径
            save_path: 保存路径（可选）
        """
        # 识别验证码
        result_dict = self.recognize_with_confidence(image_path)

        # 读取并显示原图
        if isinstance(image_path, str):
            original_img = cv2.imread(image_path)
            original_img = cv2.cvtColor(original_img, cv2.COLOR_BGR2RGB)
        else:
            original_img = image_path.copy()

        # 获取预处理后的图片
        processed_img = self.preprocess_image(image_path)

        # 创建子图
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))

        # 显示原图
        axes[0].imshow(original_img)
        axes[0].set_title('Original Image')
        axes[0].axis('off')

        # 显示预处理后的图片
        axes[1].imshow(processed_img, cmap='gray')
        axes[1].set_title('Preprocessed Image')
        axes[1].axis('off')

        # 显示识别结果
        axes[2].imshow(original_img)
        axes[2].set_title(f'Recognition Result: {result_dict["text"]}\nConfidence: {result_dict["confidence"]:.2f}')
        axes[2].axis('off')

        # 在第三个图上绘制识别框
        for detail in result_dict['details']:
            box = detail[0]
            text = detail[1]
            confidence = detail[2]

            # 绘制边界框
            box_np = np.array(box, dtype=np.int32)
            axes[2].plot([box_np[0][0], box_np[1][0], box_np[2][0], box_np[3][0], box_np[0][0]],
                         [box_np[0][1], box_np[1][1], box_np[2][1], box_np[3][1], box_np[0][1]],
                         'r-', linewidth=2)

            # 添加文本标签
            axes[2].text(box_np[0][0], box_np[0][1] - 10,
                         f'{text} ({confidence:.2f})',
                         color='red', fontsize=10, fontweight='bold')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"结果已保存到: {save_path}")

        plt.show()

        return result_dict


def batch_recognize(image_paths: List[str], recognizer: CaptchaRecognizer) -> List[dict]:
    """
    批量识别验证码
    Args:
        image_paths: 图片路径列表
        recognizer: 识别器实例
    Returns:
        识别结果列表
    """
    results = []
    for img_path in image_paths:
        try:
            result = recognizer.recognize_with_confidence(img_path)
            result['file'] = img_path
            results.append(result)
            print(f"文件: {img_path} - 识别结果: {result['text']} - 置信度: {result['confidence']:.2f}")
        except Exception as e:
            print(f"处理文件 {img_path} 时出错: {str(e)}")
            results.append({
                'file': img_path,
                'text': '',
                'confidence': 0.0,
                'error': str(e)
            })

    return results


# 使用示例
if __name__ == "__main__":
    # 1. 创建识别器实例
    recognizer = CaptchaRecognizer(gpu=False)  # 如果使用GPU，设置为True

    # 2. 单张图片识别
    image_path = 'images/5.jpg'  # 替换为您的验证码图片路径

    # 方法1: 简单识别
    captcha_text, details = recognizer.recognize_captcha(image_path)
    print(f"识别结果: {captcha_text}")
    print(f"详细信息: {details}")

    # 方法2: 带置信度的识别
    result = recognizer.recognize_with_confidence(image_path)
    print(f"\n带置信度的结果:")
    print(f"文本: {result['text']}")
    print(f"平均置信度: {result['confidence']:.2f}")

    # 3. 可视化结果
    recognizer.visualize_results(image_path, save_path="captcha_result.png")

    # 4. 批量识别（如果有多个验证码图片）
    # image_list = ["captcha1.png", "captcha2.png", "captcha3.png"]
    # batch_results = batch_recognize(image_list, recognizer)