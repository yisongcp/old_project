
from collections import Counter

nums = [1,1,2,3,2,1,2]
result = []
count = Counter(nums)
for item, ferq in count.items():
    if ferq == 3:
        result.append(item)
print(result)
