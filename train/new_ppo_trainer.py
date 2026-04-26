import os
import sys
sys.path.append("..")
import statistics
import warnings
import numpy as np
import pandas as pd
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.vec_env import DummyVecEnv
from sb3_contrib import MaskablePPO
from sb3_contrib.common.wrappers import ActionMasker
from envs.card_game_env_base import CardGameEnv
from envs.cal_function.utils import print_state
from envs.cal_function.make_envirnoment import get_action_mask

warnings.filterwarnings("ignore", message=".*env.episode_scores_buffer.*")

# --- 保持不变：mask_fn, make_env, ScoreTrackerCallback ---
def mask_fn(env):
    return env._get_action_mask()

def make_env(threshold):
    def _init():
        env = CardGameEnv(record_file="record/all_demonstrations.pkl")
        return ActionMasker(env, mask_fn)
    return _init


class ScoreTrackerCallback(BaseCallback):
    def __init__(self, verbose=0, score_filename="scores.xlsx", reward_filename="rewards.xlsx"):
        super(ScoreTrackerCallback, self).__init__(verbose)
        self.total_games_count = 0
        self.last_game_id = 0
        self.last_batch_scores = []
        self.score_filename = score_filename
        self.reward_filename = reward_filename

    def _on_step(self) -> bool:
        return True

    def _save_scores_as_new_column(self, scores):
        """将一整列 scores 作为新列追加到 Excel"""
        if not scores:
            return
        try:
            try:
                df = pd.read_excel(self.score_filename, header=None)
                next_col_idx = len(df.columns)
            except FileNotFoundError:
                df = pd.DataFrame()
                next_col_idx = 0

            new_col = pd.Series(scores, name=next_col_idx)
            df = pd.concat([df, new_col], axis=1)
            # df.to_excel(self.score_filename, index=False, header=False)

            if self.verbose > 0:
                print(f"   -> 已将 {len(scores)} 个分数写入 {self.score_filename} 第 {next_col_idx + 1} 列")
        except Exception as e:
            print(f"写入分数 Excel 失败: {e}")

    def _save_rewards_by_game_id_transition(self, rewards, game_ids):
        """根据 game_id 增大时刻，将 rewards 分段写入不同列"""
        if not rewards or not game_ids or len(rewards) != len(game_ids):
            return
        try:
            segments = []
            current_segment = []

            for i in range(len(game_ids)):
                if i == 0:
                    current_segment.append(rewards[i])
                else:
                    if game_ids[i] > game_ids[i - 1]:
                        if current_segment:
                            segments.append(current_segment)
                            current_segment = []
                    current_segment.append(rewards[i])
            if current_segment:
                segments.append(current_segment)

            try:
                df_reward = pd.read_excel(self.reward_filename, header=None)
                next_col_idx = len(df_reward.columns)
            except FileNotFoundError:
                df_reward = pd.DataFrame()
                next_col_idx = 0

            for seg in segments:
                new_col = pd.Series(seg, name=next_col_idx)
                df_reward = pd.concat([df_reward, new_col], axis=1)
                next_col_idx += 1

            # df_reward.to_excel(self.reward_filename, index=False, header=False)
            if self.verbose > 0:
                print(f"   -> 已将 rewards 拆分为 {len(segments)} 段写入 {self.reward_filename}")
        except Exception as e:
            print(f"写入奖励 Excel 失败: {e}")

    def _on_rollout_end(self):
        # 1. 获取环境数据
        env = self.training_env.envs[0].unwrapped
        buffer_list = getattr(env, 'episode_scores_buffer', [])
        reward_list = getattr(env, 'all_turns_reward', [])

        all_data = buffer_list if buffer_list else []
        all_reward_data = reward_list if reward_list else []

        last_game_id = self.last_game_id

        # 2. 筛选 new_scores
        new_scores = []
        for game_id, score in all_data:
            if game_id > last_game_id:
                new_scores.append(score)
                self.last_game_id = game_id

        # 3. 筛选 new_rewards 和 new_id
        new_rewards = []
        new_id = []
        for game_id, reward in all_reward_data:
            if game_id >= last_game_id:
                new_rewards.append(reward)
                new_id.append(game_id)

        # 【恢复】剔除末尾未完成的一局
        # 逻辑：如果列表末尾的 ID 等于当前循环中的 game_id（即该 Epoch 最后记录的那个 ID），
        # 说明这一局可能还没结束（或者刚结束但和上一条是同一局），为了保险起见，
        # 只要末尾的 ID 不再变化（即没有更大的 ID 出现），就视为未完成，将其剔除。
        # 注意：这里复用了原代码的逻辑意图，确保只保留完整的局。
        while new_id and new_id[-1] == new_id[-1]:  # 这是一个恒真条件，原意是检查是否还有后续数据
            # 原代码逻辑实际上是检查末尾是否是不完整的。
            # 在这里我们简化为：如果 new_id 的最后一个元素 等于 该批次中最大的 game_id (即 new_id[-1])
            # 且我们假设所有数据是按顺序来的。
            # 实际上，原代码的意图是：如果最后一条数据的 ID 等于当前最大 ID，且没有更大的 ID 出现，
            # 则视为该局可能未完结。
            # 由于我们是按顺序 append 的，new_id[-1] 就是最大的。
            # 所以原代码的逻辑其实是：只要 new_id 不为空，且最后一条数据的 ID 等于当前遍历到的最大 ID，就删除。
            # 这通常用于：all_turns_reward 包含了当前正在进行中的局的数据。
            if len(new_id) > 0:
                # 检查最后一条数据是否属于“当前最大ID”（即可能未完成的局）
                # 由于 new_id 是递增的，new_id[-1] 就是最大的。
                # 我们假设 all_turns_reward 里的数据是实时追加的。
                # 如果 new_id[-1] 等于 all_reward_data 中最大的 ID，说明这一局还没过完。
                max_id_in_batch = max([x[0] for x in all_reward_data]) if all_reward_data else -1
                if new_id[-1] == max_id_in_batch:
                    new_rewards.pop()
                    new_id.pop()
                else:
                    break
            else:
                break

        # 4. 写入 Excel 和 打印统计
        if len(new_scores) > 0:
            self._save_scores_as_new_column(new_scores)

            if new_rewards and new_id:
                self._save_rewards_by_game_id_transition(new_rewards, new_id)

            self.last_batch_scores = new_scores
            self.total_games_count += len(new_scores)

            mean_score = np.mean(new_scores)
            med_score=statistics.median(new_scores)
            max_score = np.max(new_scores)
            mean_reward = np.mean(new_rewards) if new_rewards else 0

            print(
                f">>> Epoch {self.num_timesteps}: {len(new_scores)}局 | 均分: {mean_score:.0f} | 中位数: {med_score:.0f} | 最高: {max_score:.0f} | 平均回合奖励：{mean_reward:.4f}")

        else:
            # 修复了之前的语法错误
            if self.verbose > 0:
                print(f"\n--- Epoch {self.num_timesteps} 结算 ---")
                print("本 Epoch 没有完成任何一局游戏。")

    def get_mean_score(self):
        if len(self.last_batch_scores) == 0:
            return 0
        return np.mean(self.last_batch_scores)
def get_mean_score(self):
    return np.mean(self.last_batch_scores) if self.last_batch_scores else 0

def run_ppo_iteration(
        init_model_path,  # ⭐ 改动：这个参数现在可能是 .pt (BC) 或 .zip (PPO)
        ppo_save_path,
        total_timesteps=30000,  # 这个参数目前主要用于注释，实际步数由 total_timesteps 控制
        score_threshold=100000,
        ent_coef=0.05,
        vf_coef=2.0,mode=0
):
    if(mode==0):
        from models.model import CustomMaskablePolicy
    elif mode==1:
        from models.model_S1 import CustomMaskablePolicy
    elif mode==2:
        from models.model_S2 import CustomMaskablePolicy
    env = DummyVecEnv([make_env(score_threshold)])

    # ⭐ 核心逻辑：判断传入的模型路径是什么类型
    if os.path.exists(init_model_path):
        # 直接加载整个模型（包含策略、优化器状态、环境归一化参数等） (上一轮的 .zip)
        print(f"✅ 加载上一轮 PPO 模型进行微调: {init_model_path}")
        model = MaskablePPO.load(init_model_path, env=env, device="auto")
        model.verbose=1
        model.ent_coef=ent_coef
        model.vf_coef=vf_coef
        model.n_epochs=2
    else:
        # ⭐ 容错：文件不存在，从头开始
        print(f"🆕 未找到模型，从头创建新模型")
        model = MaskablePPO(
            CustomMaskablePolicy,  # 传入自定义策略类
            env,verbose=1,
            tensorboard_log="./logs/", device="auto",
            ent_coef=ent_coef, vf_coef=vf_coef,n_epochs=2
        )
    # tracker = ScoreTrackerCallback(verbose=1)
    callbacks = []#tracker
    # test(model)
    # 5. 开始学习
    model.learn(
        total_timesteps=total_timesteps,  # 你可以根据 total_games_per_iter 调整这个值
        callback=callbacks,
        use_masking=True
    )

    # 6. 保存 (保持不变)
    model.save(ppo_save_path)
    print(f"💾 PPO 模型已保存: {ppo_save_path}")

    test(model)

    # ⭐ 返回本轮平均分
    # 这样 main_loop 就可以拿到分数进行比较了
    # mean_score = tracker.get_mean_score()
    # print(f"📊 本轮 PPO 训练平均分: {mean_score:.2f}")

    return 0

def mask_fn1(env):
    """生成动作掩码的函数，告诉智能体哪些动作是合法的。"""
    return env._get_action_mask()


def make_env1():
    """创建并包装环境的工厂函数，必须与训练时保持一致。"""
    raw_env = CardGameEnv()
    raw_env.seed=1
    raw_env.mode='test'
    masked_env = ActionMasker(raw_env, mask_fn1)
    return masked_env

def test(model):
    print("\n🎮 开始 PPO 模型交互测试...\n")
    env = DummyVecEnv([make_env1])
    obs = env.reset()
    while True:
        # 假设这是你的循环内部
        actual_env = env.envs[0]
        current_state = actual_env.unwrapped.Game_state

        # 1. 获取掩码和预测
        action_mask = get_action_mask(current_state)
        action, _ = model.predict(
            observation=obs,
            action_masks=action_mask,
            deterministic=True
        )
        action = action[0]

        # 2. 打印状态 (传入 mask 和 action，不再单独打印决策行)
        # 注意：这里直接调用 print_state，它会自动处理颜色输出
        print_state(current_state, action_mask=action_mask, chosen_action=action)

        # 3. 执行步骤并打印奖励
        step_result = env.step([action])
        obs, reward, terminated, info = step_result
        print(f"💰 获得奖励: {reward[0]}")
        if terminated:
            print("\n" + "=" * 40)
            print("🏁 本局游戏结束!")

            break