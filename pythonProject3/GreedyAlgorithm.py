# 背包容量
W = 50
# 各个商品的重量
w = [10, 30, 20]
# 各个商品的价值
p = [60, 100, 120]


# 0-1背包问题动态规划解法
def zero_one_knapsack():
    n = len(w)  # 物品数量

    # 创建动态规划表 dp[i][j] 表示前i个物品，背包容量为j时的最大价值
    dp = [[0 for _ in range(W + 1)] for _ in range(n + 1)]

    # 填充动态规划表
    for i in range(1, n + 1):  # i表示考虑前i个物品
        for j in range(1, W + 1):  # j表示当前背包容量
            # 如果当前物品重量大于背包容量，不能装入
            if w[i - 1] > j:
                dp[i][j] = dp[i - 1][j]
            else:
                # 选择：不装入 或 装入当前物品
                dp[i][j] = max(dp[i - 1][j], dp[i - 1][j - w[i - 1]] + p[i - 1])

    # 回溯找出哪些物品被选中
    result = [0] * n  # 记录物品是否被选中（0或1）
    i, j = n, W

    while i > 0 and j > 0:
        # 如果当前值不等于上一行（说明装入了当前物品）
        if dp[i][j] != dp[i - 1][j]:
            result[i - 1] = 1  # 选中该物品
            j -= w[i - 1]  # 减去该物品的重量
        i -= 1

    return dp[n][W], result


# 计算并输出结果
max_value, selected_items = zero_one_knapsack()

# 输出结果
print("0-1背包问题（物品不可分割）")
print("背包容量：", W)
print("\n物品信息：")
for i in range(len(w)):
    print(f"物品{i + 1}: 重量={w[i]}, 价值={p[i]}")

print("\n选中的物品：")
for i in range(len(selected_items)):
    if selected_items[i] == 1:
        print(f"物品{i + 1}: 重量={w[i]}, 价值={p[i]}")

print("\n总重量：", sum(w[i] for i in range(len(selected_items)) if selected_items[i] == 1))
print("最大价值：", max_value)