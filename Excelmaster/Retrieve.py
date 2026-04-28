
import csv

# 写入文档信息，于所有获取信息完成后运行

def extract_columns_proper_format(input_file, output_file, target_columns, input_url):
    try:
        with open(input_file, 'r', encoding='gbk', newline='') as csvfile:
            # reader = csv.reader(csvfile, delimiter='\t')
            reader = csv.reader(csvfile)
            rows = list(reader)

        if not rows:
            print("文件为空")
            return

        header = rows[0]
        print("标题行:", header)

        # 找出目标列的索引
        column_indices = []
        selected_headers = []
        for target_col in target_columns:
            if target_col in header:
                idx = header.index(target_col)
                column_indices.append(idx)
                selected_headers.append(target_col)
                print(f"找到列: '{target_col}' -> 位置 {idx}")
            else:
                print(f"！！！！！！！！！！！未找到列 '{target_col}'")

        if not column_indices:
            print("没有找到列")
            return

        # 提取数据
        extracted_data = []
        # 想到更好的写法回来优化这行丑陋的代码
        url_data = -1
        for row in rows:
            extracted_row = []
            for col_idx in column_indices:
                if col_idx < len(row):
                    # 数据规范化
                    cell_content = str(row[col_idx]).replace('\t', ' ').replace('\n', ' ').strip()
                    extracted_row.append(cell_content)
                else:
                    extracted_row.append('')
            # 插入附件链接
            url_data += 1
            extracted_row.append(input_url[url_data])
            # 插入归属平台列
            extracted_row.insert(6, '归属平台')

            extracted_data.append(extracted_row)

        # 使用逗号分隔符写入标准CSV文件
        with open(output_file, 'w', encoding='utf-8-sig', newline='') as outfile:
            writer = csv.writer(outfile)
            writer.writerows(extracted_data)

        print(f"\n成功提取 {len(extracted_data)} 行数据")
        print(f"每行包含 {len(column_indices)} 列")
        print(f"输出文件: {output_file}")

        # 前三行预览
        print("\n前3行数据预览:")
        for i, row in enumerate(extracted_data[:3]):
            print(f"行 {i}: {row}")

    except Exception as e:
        print(f"发生错误：{e}")


if __name__ == "__main__":
    input_csv = "issues.csv"
    output_csv = "output.csv"

    # 定义你需要精确匹配的标题
    target_titles = ["#", "主题", "描述", "严重等级", "出现概率", "指派给", "目标版本", "状态", "创建于"]

    with open('results.csv', 'r', encoding='utf-8-sig') as file:
        data = list(csv.reader(file))
    url = [row[1] for row in data[1:]]

    extract_columns_proper_format(input_csv, output_csv, target_titles, url)