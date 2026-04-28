import requests
import re
import urllib
from lxml import html
import csv
import urllib.parse
 #用于爬取下载视频的连接

def askURL(url):
    head = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.122 Safari/537.36"
    }
    # 伪装为浏览器
    request = urllib.request.Request(url, headers=head)
    html_content = ""
    try:
        response = urllib.request.urlopen(request)
        html_content = response.read().decode("utf-8")
    except urllib.error.URLError as e:
        if hasattr(e, "code"):
            print(e.code)
        if hasattr(e, "reason"):
            print(e.reason)
    return html_content


# 读取CSV文件
with open('issues.csv', 'r', encoding='gbk') as file:
    data = list(csv.reader(file))
second_column_data = [row[0] for row in data]

datalist = []
count = 0

for i in second_column_data:
    url = "http://192.168.140.108/redmine/issues/{}".format(i)
    html_content = askURL(url)  # 保存获取到的网页源码
    print("----获取问题{}----".format(i))
    # print(html_content)

    # xpath
    try:
        tree = html.fromstring(html_content)

        # 排除带有download的链接，并且只提取附件链接
        href_xpath = '//div[@class="attachments"]//table//a[contains(@href, "/redmine/attachments/") and not(contains(@class, "download"))]/@href'
        hrefs = tree.xpath(href_xpath)

        if hrefs:
            decoded_urls = []
            for href in hrefs:
                try:
                    # 解码URL编码
                    decoded_href = urllib.parse.unquote(href, encoding='utf-8')

                    # 检查MP4文件
                    if decoded_href.lower().endswith('.mp4'):
                        # 在/attachments后面插入/download
                        modified_href = decoded_href.replace('/redmine/attachments/', '/redmine/attachments/download/',
                                                             1)
                        full_url = 'http://192.168.140.108' + modified_href
                        print(f"MP4文件 - 修改后URL: {modified_href}")
                    else:
                        full_url = 'http://192.168.140.108' + decoded_href
                        print(f"非MP4文件 - 原始URL: {decoded_href}")

                    decoded_urls.append(full_url)
                    print(f"完整URL: {full_url}")

                except Exception as decode_error:
                    print(f"解码出错，使用原始URL: {decode_error}")
                    full_url = 'http://192.168.140.108' + href
                    decoded_urls.append(full_url)

            # 去重（避免重复的链接）
            unique_urls = list(set(decoded_urls))
            print(f"去重后的URL列表: {unique_urls}")

            datalist.append({'issue': i, 'href': '\n'.join(unique_urls)})
        else:
            print("未找到匹配的href")
            datalist.append({'issue': i, 'href': 'null'})

    except Exception as e:
        print(f"解析HTML时出错: {e}")
        datalist.append({'issue': i, 'href': 'error'})

    count += 1
    print(f"已处理 {count} 个问题")

# 保存结果到CSV文件
if datalist:
    with open('results.csv', 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['issue', 'href'])
        writer.writeheader()
        writer.writerows(datalist)
    print("结果已保存到 results.csv")