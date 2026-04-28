from bs4 import BeautifulSoup
import requests
import re
import urllib
import time
import  xlwt



def askURL(url):
    head = {
        "User-Agent": "Mozilla / 5.0(Windows NT 10.0; Win64; x64) AppleWebKit / 537.36(KHTML, like Gecko) Chrome / 80.0.3987.122  Safari / 537.36"
    }
#伪装为浏览器
    request = urllib.request.Request(url, headers=head)
    html = ""
    try:
        response = urllib.request.urlopen(request)
        html = response.read().decode("utf-8")#deconde处理格式问题，反正我是不想看乱码了
    except urllib.error.URLError as e:
        if hasattr(e, "code"):
            print(e.code)
        if hasattr(e, "reason"):
            print(e.reason)
    return html

find = re.compile(r'<div class="box-body nvl-content>(.*?)</div>')
for i in range(53022,53023):
    html = askURL("https://masiro.me/admin/novelReading?cid={}".format(i))  # 保存获取到的网页源码
        # 2.逐一解析数据
    soup = BeautifulSoup(html, "html.parser")

    soup=BeautifulSoup(html,'html.parser')

    getitem = soup.find_all('div', class_='property')
    getitem = str(getitem)
    neirong = re.findall(find, getitem)
    nei=neirong
    print(neirong)