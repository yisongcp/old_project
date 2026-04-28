# ['激活', '已解决', '挂起', '不解决', '已关闭']
# ['致命', '严重', '一般', '提示']
#encoding=utf-8-sig
import pandas as pd
import argparse


def multi_column_custom_sort(input_file, output_file, sort_specs):
    """
    对CSV文件多列按照自定义顺序进行排序

    参数:
    input_file: 输入CSV文件路径
    output_file: 输出CSV文件路径
    sort_specs: 排序规格列表，每个元素是元组(列名, 自定义顺序列表)
    """
    try:
        # 读取CSV文件
        df = pd.read_csv(input_file, encoding='utf-8-sig')

        # 为每个排序列创建临时列
        temp_columns = []
        for i, (column, custom_order) in enumerate(sort_specs):
            # 检查列名是否存在
            if column not in df.columns:
                raise ValueError(f"列 '{column}' 不存在于CSV文件中")

            # 创建自定义排序映射
            order_mapping = {value: index for index, value in enumerate(custom_order)}

            # 为DataFrame添加临时排序列
            temp_col = f'_custom_sort_order_{i}'
            df[temp_col] = df[column].map(order_mapping)

            # 处理不在自定义顺序中的值（将它们放在最后）
            df[temp_col] = df[temp_col].fillna(len(custom_order))

            temp_columns.append(temp_col)

        # 执行排序
        df_sorted = df.sort_values(by=temp_columns)

        # 删除临时列
        df_sorted = df_sorted.drop(temp_columns, axis=1)

        # 保存排序后的CSV文件
        df_sorted.to_csv(output_file, index=False)

        print(f"文件已成功按照自定义顺序排序并保存到: {output_file}")
        for column, custom_order in sort_specs:
            print(f"排序列 '{column}': {custom_order}")

        return True

    except Exception as e:
        print(f"处理过程中出现错误: {str(e)}")
        return False


# 使用示例
if __name__ == "__main__":
    # 对产品先按类别排序，再按价格排序（高到低）
    multi_column_custom_sort(
        input_file="output.csv",
        output_file="finally.csv",
        sort_specs=[
            ("状态", ["激活", "已解决", "挂起", "不解决", "已关闭"]),
            ("严重等级", ["致命", "严重", "一般", "提示"])
        ]
    )