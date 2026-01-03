#!/usr/bin/env python3
from game import game_loop


def main():
    print('六骰计分游戏（目标 2000 分)')
    print('选择模式：1) 玩家 vs AI  2) 玩家 vs 玩家')
    choice = input('输入 1 或 2（回车默认 1）: ').strip()
    mode = 'pva' if choice != '2' else 'pvp'
    game_loop(mode=mode)


if __name__ == '__main__':
    main()
