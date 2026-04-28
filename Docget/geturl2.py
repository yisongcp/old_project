from bs4 import BeautifulSoup
import requests
import re
import urllib
import time
import xlrd
import xlwt
import pandas
from lxml import html
import csv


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
with open('test.csv', 'r', encoding='utf-8') as file:
    data = list(csv.reader(file))
second_column_data = [row[0] for row in data]

datalist = []
count = 0

for i in second_column_data:
    url = "http://192.168.140.108/redmine/issues/{}".format(i)
    html_content = askURL(url)  # 保存获取到的网页源码
    print("----获取问题{}----".format(i))


    # beautifulsoup
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        # 使用CSS选择器模拟XPath
        target_element = soup.select_one('#content > div:nth-of-type(2) > div:nth-of-type(6) table tbody tr td:first-child a')
        if target_element and target_element.has_attr('href'):
            href = target_element['href']
            print(f"找到的href: {href}")
            datalist.append({'issue': i, 'href': href})
        else:
            print("未找到匹配的href")
            datalist.append({'issue': i, 'href': '未找到'})
    except Exception as e:
        print(f"BeautifulSoup解析错误: {e}")
        datalist.append({'issue': i, 'href': '解析错误'})

    count += 1
    print(f"已处理 {count} 个问题")

# 保存结果到CSV文件
if datalist:
    with open('results.csv', 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['issue', 'href'])
        writer.writeheader()
        writer.writerows(datalist)
    print("结果已保存到 results.csv")