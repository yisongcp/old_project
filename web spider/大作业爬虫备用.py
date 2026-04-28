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
    names = soup.select('div.title>h3')
    scores = soup.select('div.grade>em')
    comments = soup.select('div.grade>p')
    for name,score,comment in zip(names,scores,comments,):
        data={
            'name':name.get_text().strip(),
            'score':score.get_text().strip(),
            'comment':comment.get_text().strip(),
        }
        print(data)


if __name__ == '__main__':
    urls = ['https://www.mafengwo.cn/cy/11754/0-0-0-0-0-{}.html'.format(str(i)) for i in range(1,2)]
    for url in urls:
        get_info(url)
    time.sleep(1)