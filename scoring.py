from collections import Counter

def score_subset(dice):
    """计算一组骰子（列表）的得分，返回整数分数。"""
    n = len(dice)
    cnt = Counter(dice)

    # 123456 顺子
    if n == 6 and set(dice) == set(range(1,7)):
        return 1500
    # 12345 顺子
    if n == 5 and set(dice) == {1,2,3,4,5}:
        return 500
    # 23456 顺子
    if n == 5 and set(dice) == {2,3,4,5,6}:
        return 750

    total = 0

    # 处理刻子（三个或以上相同）以及更高数量
    for val, c in cnt.items():
        if c >= 3:
            base = 1000 if val == 1 else val * 100
            total += base * (2 ** (c - 3))

    # 处理单个1和5（不属于三连及以上）
    # 单个1得100，单个5得50
    # 注意：对成对的两个相同数字（且<3）不计分
    for val, c in cnt.items():
        if c < 3:
            if val == 1:
                total += 100 * c
            elif val == 5:
                total += 50 * c
    return total


def score_for_selection(roll, indices):
    """给定原始掷骰子结果 `roll`（列表），和玩家选择保留的骰子索引列表，
    返回该选择的分数；索引使用0-based。"""
    if not indices:
        return 0
    try:
        subset = [roll[i] for i in indices]
    except Exception:
        return 0
    return score_subset(subset)


def find_scoring_indices(roll):
    """返回一个集合，表示哪些单个骰子参与任何可能的得分（用于提示玩家）。
    此函数仅用于提示哪些位置可能有得分（比如1或5或属于三连）。"""
    cnt = Counter(roll)
    scoring_pos = set()
    # 如果存在三连或以上，标记这些位置
    for val, c in cnt.items():
        if c >= 3:
            for i, d in enumerate(roll):
                if d == val:
                    scoring_pos.add(i)
    # 标记单个1和5位置（即便它们也在三连中，已经标记）
    for i, d in enumerate(roll):
        if d == 1 or d == 5:
            scoring_pos.add(i)
    # 标记顺子整组（如果出现顺子则全标记）
    if len(roll) >= 5:
        s = set(roll)
        if {1,2,3,4,5}.issubset(s):
            for i,d in enumerate(roll):
                if d in {1,2,3,4,5}:
                    scoring_pos.add(i)
        if {2,3,4,5,6}.issubset(s):
            for i,d in enumerate(roll):
                if d in {2,3,4,5,6}:
                    scoring_pos.add(i)
        if set(range(1,7)).issubset(s):
            scoring_pos.update(range(len(roll)))
    return scoring_pos


if __name__ == '__main__':
    # 简单手动测试
    print(score_subset([1]))
    print(score_subset([5]))
    print(score_subset([1,1,1]))
    print(score_subset([2,2,2,2]))
    print(score_subset([1,2,3,4,5]))
