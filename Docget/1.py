from openpyxl import Workbook

# 创建一个新的工作簿
wb = Workbook()
sheet = wb.active
wb.save('example.xlsx')