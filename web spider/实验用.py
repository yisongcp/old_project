from bs4 import BeautifulSoup
import  requests
import time
import re
import urllib
import  xlwt


def main():
    urls="https://www.mafengwo.cn/"
    datalist=getData(urls)
    askURL
    #爬取网页
    #savepath="保存信息文件.xls"
    #saveData(datalist,savepath)#保存数据

findname=re.compile(r'<h3 title="(.*?)" class="property-content-title-name">(.*?)</h3>')

def getData(urls):
    datalist = []#用于逐一解析数据
    url = ['http://www.tiboo.cn/chushou/'.format(str(i)) for i in range(1, 3)]
    for urls in url:
        html = askURL(urls)
        soup = BeautifulSoup(html, "lxml")#功能：正则表达提取店铺网页url

        for name in soup.find_all('div', class_="property"):
            name = str(name)  # 定义为字符串后可以使用正则表达式进行索引
            names = re.findall(findname, name)
            print(names)
    return datalist

def askURL(url):
    headers = {
        'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/73.0.3683.86 Safari/537.36"
    }

    requests = urllib.request.Request(url,headers=headers)
    html=""
    try:
        requests = urllib.request.urlopen(requests)
        html = requests.read().decode("utf-8")#deconde处理格式问题，反正我是不想看乱码了
        #print(html) 检查整个网页
    except urllib.error.URLError as e:
        if hasattr(e,"code"):
            print(e.code)
        if hasattr(e,"reason"):
            print(e.reason)
    #如果出现错误的话返回错误情况
    return html

if __name__ ==  "__main__":#主程序入口就像是回到家开始炖起了猪脚一样
    main()
    print("爬取完毕")