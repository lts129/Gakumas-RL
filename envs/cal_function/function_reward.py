import os
import csv
import math
from .function_keyword import handle_keyword_0ht, handle_keyword_0jz
from .define_card import Card


def cal_reward(game_state_old, game_state_new, card: Card, log_file_path: str=None ):#= 'reward.csv'):
    # 终局得分在外部计算，公式是8*math.log10(总分)
    # 回合结束的自动触发加分也在外部计算，公式是0.5*math.log10(总分)
    # 乘区惩罚前期必须减轻
    multi_rate = 1

    # # 单轮分数奖励
    # if game_state_new['得分'] >= 70000:
    #     final_score_bonus = 17.5  # 超巨额奖励！
    # elif game_state_new['得分'] >= 45000:
    #     final_score_bonus = 7.5  # 巨额奖励！
    # elif game_state_new['得分'] >= 20000:
    #     final_score_bonus = 2.5  # 大奖励
    # elif game_state_new['得分'] >= 10000:
    #     final_score_bonus = 0.5  # 小奖励
    # else:
    #     final_score_bonus=0.0
    # final_score_bonus+
    reward_total = 0.5 * math.log10(game_state_new['得分'] + 1) - (game_state_new['当前回合'] * 0.03)
    # 单轮分数 预期在10-100000
    score_turn = game_state_new['得分'] - game_state_old['得分'] + 1
    reward_score = 1 * math.log10(score_turn)
    # 白嫖行动奖励
    if game_state_new['当前可用卡牌数'] - game_state_old['当前可用卡牌数'] >= 0:
        if len(game_state_new['手牌区']) > 0:
            reward_anotherchance = 0.5 * (game_state_new['当前可用卡牌数'] - game_state_old['当前可用卡牌数'] + 1)
        else:
            reward_anotherchance = 0.0
    else:
        # 非再动前期低buff尽量不要输出
        if (game_state_new['当前回合'] < 3) & (score_turn < 500):
            reward_anotherchance = -0.3
        else:
            reward_anotherchance = 0.0
    # 双倍buff奖励、惩罚
    if len(game_state_new['技能卡追加发动']) > len(game_state_old['技能卡追加发动']):
        # 开了双倍却无牌可用，严惩
        if len(game_state_new['手牌区']) == 0:
            reward_double = -2.0
        else:
            max_potential_value = 0
            for card in game_state_new['手牌区']:
                max_potential_value = max(max_potential_value, card.potential_value)
            if max_potential_value > 1:
                reward_double = 2.0
            elif max_potential_value > 0.5:
                reward_double = 0.5
            else:
                reward_double = -0.5
    else:
        reward_double = 0.0

    # 压缩牌库奖励
    if card.reusable != "是":
        reward_remove = 0.5
    else:
        reward_remove = 0.0
    # 过牌奖励

    if len(game_state_new['手牌区']) >= len(game_state_old['手牌区']):
        reward_resource = 0.2
    else:
        reward_resource = 0.0
    # 潜在价值奖励 叠buff
    if game_state_new['剩余回合'] > 3:
        reward_potential = 0.8 * math.log10(game_state_new['集中'] * game_state_new['好调'] + 1)
    else:
        reward_potential = 0.0
    # 乘区伤害奖励 鼓励堆叠乘区的buff
    if len(game_state_old["技能卡追加发动"]) > 0:
        num = game_state_old["技能卡追加发动"].pop(0)
        state_0ht = card.execute(game_state_old, handle_keyword_0ht)
        score_0jz = card.execute(game_state_old, handle_keyword_0jz)
        for _ in range(num):
            state_0ht = card.execute(state_0ht, handle_keyword_0ht)
            score_0jz = card.execute(score_0jz, handle_keyword_0jz)
    else:
        state_0ht = card.execute(game_state_old, handle_keyword_0ht)
        score_0jz = card.execute(game_state_old, handle_keyword_0jz)
    score_jz = state_0ht['得分'] - game_state_old['得分']
    score_ht = score_0jz['得分'] - game_state_old['得分']
    reward_multi = 0.8 * math.log10(max(multi_rate * (score_turn - (score_jz + score_ht) / 2), 1))
    # 乘区平衡奖励 鼓励好调和集中均衡
    if (game_state_new['集中'] * game_state_new['好调'] > 0.4 * (
            game_state_new['集中'] ** 2 + game_state_new['好调'] ** 2)):
        rewardrate = 0.5
    else:
        rewardrate = 0.0
    # 绝好调奖励
    if (game_state_new['绝好调'] > 0) & (game_state_new['好调'] > 0) & (
            game_state_new['剩余回合'] < game_state_new['当前回合'] / 2):
        reward_buff = 0.3
    else:
        reward_buff = 0.0
    if card.cal_elements()['特殊'] > 0:
        reward_buff += 0.3

    if card.cal_elements()['绝好调'] > 0:
        if game_state_new['好调'] < 10:
            reward_buff -= 0.5
        diff = game_state_new['绝好调'] > game_state_new['剩余回合'] - game_state_new['剩余绝好调']
        reward_buff += (0.5 * min(max(diff, diff * 4), 1))
    # 浪费惩罚
    if (score_turn == 0) & (game_state_new['集中'] * game_state_new['好调'] > 5000):
        reward_waste = -2.0
    else:
        reward_waste = 0.0
    if (game_state_new["剩余回合"] <= 1) & (game_state_new["当前可用卡牌数"] == 0):
        if (card.card_type == "干扰") | (card.card_type == "辅助"):
            reward_waste += (-5.0)

    # reward=reward_score+reward_anotherchance+reward_remove+reward_buff+reward_waste

    reward = reward_score * (
            1 + rewardrate) + reward_buff + reward_total + reward_double + reward_anotherchance + reward_remove + reward_resource + reward_potential + reward_multi + reward_waste
    # --- 新增：日志记录功能 ---
    if log_file_path:
        # 准备写入的数据行
        log_data = {
            '当前回合': game_state_new.get('当前回合', 0),  # 假设新状态包含当前回合数
            '总分': game_state_new['得分'],
            '单轮得分': score_turn,
            'reward_total': reward_total,
            'reward_score': reward_score,
            'reward_anotherchance': reward_anotherchance,
            'reward_double': reward_double,
            'reward_remove': reward_remove,
            'reward_resource': reward_resource,
            'reward_potential': reward_potential,
            'reward_multi': reward_multi,
            'reward_buff': reward_buff,
            'reward_waste': reward_waste,
            '最终奖励': reward
        }

        # 检查文件是否存在以决定是否需要写入表头
        file_exists = os.path.isfile(log_file_path)

        with open(log_file_path, mode='a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=log_data.keys())

            # 如果文件不存在（或为空），写入表头
            if not file_exists:
                writer.writeheader()

            writer.writerow(log_data)

    return reward
