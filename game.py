import random
import itertools
from scoring import score_for_selection, find_scoring_indices, score_subset


class Player:
    def __init__(self, name, is_dealer=False):
        self.name = name
        self.total = 0
        self.is_dealer = is_dealer


def roll(n):
    return [random.randint(1, 6) for _ in range(n)]


def choose_order(p1, p2):
    # 用单骰比大小决定先后
    while True:
        r1 = random.randint(1, 6)
        r2 = random.randint(1, 6)
        if r1 != r2:
            return (p1, p2) if r1 > r2 else (p2, p1)


# 缓存计算：对于每个 dice_count 计算 bust 概率和平均可取分
_prob_cache = {}


def compute_bust_and_expected(dice_count):
    """枚举所有掷骰结果，返回 (p_bust, expected_best_score)
    p_bust = 没有任何可计分子集的概率
    expected_best_score = 每个掷骰结果下玩家能从该掷骰选择到的最大得分的均值
    由于 dice_count<=6，枚举可接受并缓存"""
    if dice_count in _prob_cache:
        return _prob_cache[dice_count]

    outcomes = itertools.product(range(1, 7), repeat=dice_count)
    total = 0
    busts = 0
    sum_best = 0
    total_cases = 6 ** dice_count

    for out in outcomes:
        roll_list = list(out)
        # 计算该结果下能获得的最大分（遍历所有非空子集）
        best = 0
        # 子集遍历
        for mask in range(1, 1 << dice_count):
            subset = [roll_list[i] for i in range(dice_count) if (mask >> i) & 1]
            s = score_subset(subset)
            if s > best:
                best = s
                if best == 1500:  # 已是最大可能，提前退出
                    break
        if best == 0:
            busts += 1
        sum_best += best
        total += 1

    p_bust = busts / total_cases
    expected_best = sum_best / total_cases
    _prob_cache[dice_count] = (p_bust, expected_best)
    return p_bust, expected_best


def human_choose_indices(roll):
    # 显示掷骰并提示可得分位置
    print('掷出：', ' '.join(f'[{i}]{v}' for i, v in enumerate(roll)))
    scoring_pos = find_scoring_indices(roll)
    if not scoring_pos:
        print('本次掷骰无任何可计分组合（busted）。')
        return []
    print('可能计分的骰子索引（提示，具体选择仍可自由组合）:', sorted(list(scoring_pos)))
    while True:
        s = input('输入要保留的索引列表，用空格分隔（回车表示不保留）：').strip()
        if s == '':
            return []
        try:
            idxs = sorted(set(int(x) for x in s.split()))
        except Exception:
            print('输入无效，请重试。')
            continue
        # 验证索引合法
        if any(i < 0 or i >= len(roll) for i in idxs):
            print('包含越界索引，请重试。')
            continue
        sc = score_for_selection(roll, idxs)
        if sc <= 0:
            print('所选组合不产生分数，请重新选择。')
            continue
        return idxs


def dealer_choose_indices(roll):
    # 简单策略：保留本次掷骰中所有可以计分的骰子
    scoring_pos = find_scoring_indices(roll)
    if not scoring_pos:
        return []
    idxs = sorted(list(scoring_pos))
    return idxs


def should_continue_dealer(own_total, opp_total, turn_total, dice_left):
    # 基于单次再掷的 bust 概率与预期增益做决策
    if dice_left <= 0:
        return False
    p_bust, expected_add = compute_bust_and_expected(dice_left)
    # 如果成功率太低则停止
    if p_bust >= 0.95:
        return False

    # 若停则保证获得 turn_total；若掷一次并停止，预期值为 (1-p_bust)*(turn_total + expected_add)
    # 继续当 (1-p_bust)*(turn_total + E) > turn_total
    # 重排得 E > turn_total * p_bust / (1-p_bust)
    # 若落后（opp_total>own_total），则更激进：降低所需 E
    diff = max(0, opp_total - own_total)
    aggressiveness = 1 + diff / 1000.0
    required_E = 0.0
    if p_bust < 1.0:
        required_E = (turn_total * p_bust / (1 - p_bust)) / aggressiveness

    # 额外考虑：若停能立即赢（到达2000）则停
    if own_total + turn_total >= 2000:
        return False

    return expected_add > required_E


def play_turn(player, opponent_total):
    print(f"\n{player.name} 开始本轮（总分 {player.total}）。")
    dice_left = 6
    turn_total = 0
    extra_final = False  # 如果触发热骰（全部6枚可计分），给一次额外最终掷骰机会

    while True:
        print(f'剩余骰子数：{dice_left}')
        roll_vals = roll(dice_left)
        print('本次掷骰结果：', ' '.join(str(v) for v in roll_vals))

        # 玩家/庄家选择保留
        if player.is_dealer:
            idxs = dealer_choose_indices(roll_vals)
            print('庄家选择保留索引：', idxs)
        else:
            idxs = human_choose_indices(roll_vals)

        if not idxs:
            print('本轮得分归零，回合结束（busted或弃掉）。')
            return 0

        sc = score_for_selection(roll_vals, idxs)
        turn_total += sc
        used = len(idxs)
        print(f'本次保留得分：{sc}，本回合累计：{turn_total}')

        # 热骰：如果保留的用于结算的骰子为本次掷出的所有骰子（即用光），可以再扔一次，但该额外掷骰为最终一次
        if used == dice_left and dice_left == 6:
            dice_left = 6
            extra_final = True
            print('触发热骰：获得一次额外最终掷骰机会。')
        else:
            dice_left -= used

        # 如果没有骰子剩下，则结束回合（将点数计入总分）
        if dice_left == 0:
            print('本轮已用尽骰子，结算本回合得分。')
            return turn_total

        # 如果触发了额外最终掷骰并已进行一次额外掷骰，则最终结算，不再让玩家继续
        if extra_final and dice_left < 6:
            print('额外掷骰后直接结算（不能再继续）。')
            return turn_total

        # 询问玩家是否继续（庄家使用概率与差距评估）
        if player.is_dealer:
            cont = should_continue_dealer(player.total, opponent_total, turn_total, dice_left)
            if cont:
                print('庄家决定继续。')
                continue
            else:
                print('庄家决定停止并结算本回合。')
                return turn_total
        else:
            resp = input('是否继续用剩下的骰子再掷？(y/n): ').strip().lower()
            if resp == 'y' or resp == 'yes':
                continue
            else:
                print('玩家决定停止并结算本回合。')
                return turn_total


def game_loop(mode='pva'):
    # mode: 'pva' 玩家 vs AI, 'pvp' 玩家 vs 玩家
    p = Player('玩家')
    if mode == 'pvp':
        d = Player('玩家2')
    else:
        d = Player('庄家', is_dealer=True)

    # 决定先后
    first, second = choose_order(p, d)
    print(f'先手：{first.name}；后手：{second.name}')
    target = 2000

    while True:
        for player in (first, second):
            opponent = second if player is first else first
            gained = play_turn(player, opponent.total)
            player.total += gained
            print(f"{player.name} 本回合结束，获得 {gained}，总分现在 {player.total}\n")
            if player.total >= target:
                print(f"{player.name} 达到 {player.total} 分，获胜！")
                return player.name


if __name__ == '__main__':
    game_loop()
