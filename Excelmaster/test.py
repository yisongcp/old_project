import pandas as pd
import csv

with open('results.csv', 'r', encoding='utf-8-sig') as file:
    data = list(csv.reader(file))
url = [row[1] for row in data[1:]]
print(url)