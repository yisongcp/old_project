from bs4 import BeautifulSoup
import  requests
import time
import re

headers={
     'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/73.0.3683.86 Safari/537.36"
}

findlink=re.compile(r'<a href="(.*?)" target="_blank">')

def get_info(url):
    wb_data = requests.get(url,headers=headers)
    soup = BeautifulSoup(wb_data.text,'lxml')
    comments = soup.select('div.t>h1')
    for comment in zip(comments,):
        data={
            'comment':comment.get_text(),
        }
        print(data)


if __name__ == '__main__':
    urls = ['https://www.mafengwo.cn/poi/6467497.html']
    for url in urls:
        get_info(url)
    time.sleep(1)