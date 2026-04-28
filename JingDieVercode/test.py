import easyocr
import cv2

# 初始化OCR阅读器（英文）
reader = easyocr.Reader(['en'])

def recognize_captcha(image_path):

    result = reader.readtext(image_path, detail=0,
                             allowlist='0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')

    # 合并所有识别结果并取前4位
    captcha_text = ''.join(result)[:4]
    return captcha_text


# 使用示例
captcha_text = recognize_captcha('images/2.jpg')
print(f"识别结果: {captcha_text}")