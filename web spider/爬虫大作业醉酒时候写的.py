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
    savepath="保存信息文件.xls"
    saveData(datalist,savepath)#保存数据

findlinkandname=re.compile(r'<a href="(.*?)" target="_blank">(.*?)</a>')
findlink=re.compile(r'<a href="(.*?)" target="_blank">')
findscore=re.compile(r'<em>(.*?)</em>')
findcomment=re.compile(r'<em>(.*?)</em>')

def getData(urls):
    datalist = []#用于逐一解析数据
    url = ['https://www.mafengwo.cn/cy/11754/0-0-0-0-0-{}.html'.format(str(i)) for i in range(1, 3)]
    for urls in url:
        html = askURL(urls)
        soup = BeautifulSoup(html, "lxml")#功能：正则表达提取店铺网页url

        for title in soup.find_all('div', class_="title"):
            title = str(title)  # 定义为字符串后可以使用正则表达式进行索引
            link = re.findall(findlinkandname, title)[0]
            print(link)
            datalist.append(link)#链接


        for grade in soup.find_all('div',class_="grade"):
            grade = str(grade)
            score = re.findall(findscore,grade)[0]
            print(score)
            datalist.append(score)#评分

            comment = re.findall(findcomment,grade)[1]
            print(comment)
            datalist.append(comment)#评论数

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

def saveData(datalist,savepath):
    workbook = xlwt.Workbook(encoding="utf-8",style_compression=0)#创建workbook对象
    worksheet = workbook.add_sheet('店铺信息',cell_overwrite_ok=True)#cell:True:允许单元内容覆盖
    title=("店铺链接与名称","店铺评分","店铺评论数")
    for i in range(0,3):
        worksheet.write(0,i,title[i])
    for i in range(0,150):
        print("第%d条"%i)#检查条数
        data = datalist[i]
        for j in range(0,3):
            worksheet.write(i+1,j,data[j])
    #worksheet.write(0,0,'hello')#0行0列，写入数据
    workbook.save('保存信息文件.xls')

if __name__ ==  "__main__":#主程序入口就像是回到家开始炖起了猪脚一样
    main()
    print("爬取完毕")