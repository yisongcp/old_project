from bs4 import BeautifulSoup
import requests
import re
import urllib
def askURL(url):
    head = {  # 模拟浏览器头部信息，向豆瓣服务器发送消息
        "User-Agent": "Mozilla / 5.0(Windows NT 10.0; Win64; x64) AppleWebKit / 537.36(KHTML, like Gecko) Chrome / 80.0.3987.122  Safari / 537.36"
    }
    # 用户代理，表示告诉豆瓣服务器，我们是什么类型的机器、浏览器（本质上是告诉浏览器，我们可以接收什么水平的文件内容）

    request = urllib.request.Request(url, headers=head)
    html = ""
    try:
        response = urllib.request.urlopen(request)
        html = response.read().decode("utf-8")
    except urllib.error.URLError as e:
        if hasattr(e, "code"):
            print(e.code)
        if hasattr(e, "reason"):
            print(e.reason)
    return html

findname=re.compile(r'<h3 class="property-content-title-name" title="(.*?)">')

html = askURL("http://www.tiboo.cn/chushou/")  # 保存获取到的网页源码
        # 2.逐一解析数据
soup = BeautifulSoup(html, "html.parser")

soup=BeautifulSoup(html,'html.parser')

getitem=soup.find_all('div',class_='property')


print(getitem[0])
