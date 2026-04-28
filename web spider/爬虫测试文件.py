from bs4 import BeautifulSoup
import  requests
import time
import re

headers={
     'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/73.0.3683.86 Safari/537.36"
}

findname=re.compile(r'<h3 class="property-content-title-name" title="(.*?)">')

def get_info(url):
    wb_data = requests.get(url,headers=headers)
    soup = BeautifulSoup(wb_data.text,'lxml')
    names = soup.select('div.list>div.property>div.property-content-title cc>h3')
    print(names)


if __name__ == '__main__':
    urls = ['http://www.tiboo.cn/chushou/']
    for url in urls:
        get_info(url)
    time.sleep(1)