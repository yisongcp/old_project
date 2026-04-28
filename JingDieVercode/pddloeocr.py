# paddleocr_test_fixed.py
from paddleocr import PaddleOCR

# 删除 use_gpu 参数
ocr = PaddleOCR(lang='en')


def recognize_captcha(image_path):
    try:
        result = ocr.ocr(image_path, cls=True)

        if result and result[0]:
            texts = [line[1][0] for line in result[0]]
            captcha_text = ''.join(texts)

            # 清理并取前4位
            captcha_text = ''.join(filter(str.isalnum, captcha_text))[:4]
            return captcha_text
        return None
    except Exception as e:
        print(f"识别错误: {e}")
        return None


# 使用
result = recognize_captcha('images/1.jpg')
print(f"识别结果: {result}")