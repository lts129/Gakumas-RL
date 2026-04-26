import pyautogui
import time
from sb3_contrib import MaskablePPO
from sb3_contrib.common.wrappers import ActionMasker
from stable_baselines3.common.vec_env import DummyVecEnv
import sys
sys.path.append("..")

from envs.cal_function.define_card import load_cards_from_excel
from envs.cal_function.make_envirnoment import get_action_mask
from envs.cal_function.utils import print_state
from envs.card_game_env_use import CardGameEnvUse
from utils.get_window import get_window_physical_rect
from utils.move_ocr import load_whitelist, get_base_information, get_envi_information, if_action, get_hand_information

WINDOW_NAME = "gakumas"


def mask_fn(env):
    return env._get_action_mask()


def make_env(seed=10001):
    def _init():
        env = CardGameEnvUse(seed=seed)
        return ActionMasker(env, mask_fn)

    return _init


def do_action(action, actual_env):
    action_location_list1 = [5, 3.5, 2, 1.5, 1.25]
    action_location_list2 = [3, 3, 3, 2.25, 1.75]
    left, top, right, bottom, width, height = get_window_physical_rect(WINDOW_NAME)
    if action == 0:
        print("🤖 决策结果: 休息 (Pass)")
        pyautogui.click(left + width / 80 * 73, top + height / 80 * 51, duration=0.5)
    else:
        card_name = actual_env.Game_state["手牌区"][action - 1].name
        print(f"🤖 决策结果{action}: 打出 {card_name}")
        num = len(actual_env.Game_state["手牌区"])-1

        pyautogui.click(left + width / 10 * (action_location_list1[num] +
                                              action_location_list2[num] * (action - 1)), top + height / 10 * 8,
                         duration=0.5)
        pyautogui.click(left + width / 10 * (action_location_list1[num] +
                                             action_location_list2[num] * (action - 1)), top + height / 10 * 8,
                        duration=0.5)
    actual_env.step(action)
    return actual_env


def draw_card(actual_env,allcards,Cards):
    allcards = [card.name for card  in actual_env.Game_state['手牌区']]
    allcards.extend([card.name for card in actual_env.Game_state['牌山区']])
    allcards.extend([card.name for card in actual_env.Game_state['保留区']])
    print(allcards)

    if (actual_env.Game_state['抽卡标识'] > 0):
        cards_inhand = get_hand_information(allcards)
        if (actual_env.Game_state['抽卡标识'] == 2):
            while (len(cards_inhand) < actual_env.Game_state['抽卡数量列表'][actual_env.Game_state['当前回合']]):
                if (len(cards_inhand) == len(actual_env.Game_state["手牌区"]) + len(
                    actual_env.Game_state["牌山区"]) + len(actual_env.Game_state["弃牌区"])): break
                print(f"OCR数量不全{cards_inhand}")
                print(len(actual_env.Game_state["手牌区"]) + len(
                    actual_env.Game_state["牌山区"]) + len(actual_env.Game_state["弃牌区"]))
                time.sleep(1)
                cards_inhand = get_hand_information(allcards)
                print(cards_inhand)
            actual_env.Game_state['抽卡标识']=0
        matched_cards = [
            card for name in cards_inhand
            for card in Cards
            if card.name == name
        ]
        actual_env.update_state_from_ocr(matched_cards, "hand")
    return actual_env

def main():
    # 读取数据库
    excel_path = r'../卡牌属性.xlsx'  # Excel 文件路径
    sheet_name = '全部卡牌属性'  # 工作表名称
    sheet_name1 = '道具'  # 工作表名称
    cards_keywords = load_whitelist(excel_path, sheet_name)
    tools_keywords = load_whitelist(excel_path, sheet_name1)
    Cards, _, _ = load_cards_from_excel(excel_path, sheet_name)
    _, Tools, Fields = load_cards_from_excel(excel_path, sheet_name1)

    # OCR识别环境信息
    remain_turns, hp, color_rate, color_list = get_base_information()
    allcards, alltools = get_envi_information(cards_keywords, tools_keywords)
    print(alltools)
    # 建立强化学习环境
    #最新监督学习版
    MODEL_PATH = "../net/bc_checkpoints/bc_warmstart_new_500ep.zip"
    #最新强化学习+监督学习版
    # MODEL_PATH = "../net/ppo_checkpoints_mymodelwithdc_startppo_S0_V2/ppo_iter_100_rl.zip"
    #上一版强化学习+监督学习版
    # MODEL_PATH = "../net/ppo_checkpoints_mymodelwithdc_startppo_S0_V1/ppo_iter_100_rl.zip"
    #最早的强化学习版
    # MODEL_PATH = "../net/ppo_checkpoints_mymodel_S0_V1/ppo_iter_100_rl.zip"
    env = DummyVecEnv([make_env(1)])
    model = MaskablePPO.load(MODEL_PATH, env=env, device="auto")
    obs = env.reset()
    actual_env = env.envs[0].unwrapped

    # 将识别到的信息载入环境
    matched_cards = [card for card in Cards if card.name in allcards]
    # print(matched_cards)
    all_cards = sorted(matched_cards, key=lambda card: card.name)
    actual_env.update_state_from_ocr(all_cards, "allcards")
    matched_tools = [card for card in Tools if card.name in alltools]
    actual_env.update_state_from_ocr(matched_tools, "alltools")
    allcards.append("睡意")
    actual_env.update_state_from_ocr(remain_turns, "remainturns")
    actual_env.update_state_from_ocr(hp, "hp")
    actual_env.update_state_from_ocr(color_rate, "colorrate")
    actual_env.update_state_from_ocr(color_list, "colorlist")



    # 开始进入动作循环
    for i in range(100):
        if_action()
        # 抽卡识别
        actual_env=draw_card(actual_env,allcards,Cards)
        time.sleep(0.5)
        # 计算动作
        obs = actual_env.get_obs()
        action_mask=get_action_mask(actual_env.Game_state)
        print_state(actual_env.Game_state,short=True)
        action, _ = model.predict(
            observation=obs,
            action_masks=action_mask,
            deterministic=True
        )
        # z=input("")
        time.sleep(1.5)
        # 执行动作
        actual_env = do_action(action, actual_env)
        if (actual_env.Game_state['抽卡标识'] > 0):
            time.sleep(4)
        else:
            time.sleep(3)
        if (actual_env.Game_state['剩余回合'] == 0):
            print(f"最终得分：{actual_env.Game_state['得分']}")
            break


if __name__ == "__main__":
    main()
