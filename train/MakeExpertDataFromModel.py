import os
import json
from stable_baselines3.common.vec_env import DummyVecEnv
from sb3_contrib import MaskablePPO
from sb3_contrib.common.wrappers import ActionMasker
import sys
sys.path.append("..")
from envs.card_game_env_record import CardGameEnvRecord  # 确保路径正确
from envs.cal_function.make_envirnoment import get_action_mask  # 确保路径正确

# 1. 定义四个模型的路径 (请替换为你实际的文件路径)
MODEL_PATHS = [
    "../net/bc_checkpoints/bc_warmstart_new_500ep.zip",
    "../net//ppo_checkpoints_mymodel_S0_V1/ppo_iter_100_rl.zip",
    "../net/ppo_checkpoints_mymodelwithdc_startbc_S0_V1/ppo_iter_100_rl.zip",
    "../net/ppo_checkpoints_mymodelwithdc_startppo_S0_V1/ppo_iter_100_rl.zip",
    "../net/ppo_checkpoints_mymodelwithdc_startppo_S0_V2/ppo_iter_100_rl.zip"
]

# 2. 输出文件路径
OUTPUT_FILE = "../actionlist/best_actions_dataset_100000.jsonl"

# 3. 推理设置
START_SEED = 1
END_SEED = 100000  # 推理到 20000 (不包含)
STEP_SEED = 1  # 步长，例如 1000
DEVICE = "auto"  # "cpu" 或 "cuda"


# ==========================================
# 🛠️ 辅助函数
# ==========================================

def mask_fn(env):
    return env._get_action_mask()


def make_env(seed):
    def _init():
        env = CardGameEnvRecord(seed=seed)
        return ActionMasker(env, mask_fn)

    return _init


def run_inference(model, seed):
    """
    运行单个模型并返回动作列表和最终得分
    """
    env = DummyVecEnv([make_env(seed)])
    obs = env.reset()

    actions = []

    while True:
        # 获取掩码
        actual_env = env.envs[0]
        current_state = actual_env.unwrapped.Game_state
        action_mask = get_action_mask(current_state)

        # 预测动作
        action, _ = model.predict(observation=obs, action_masks=action_mask, deterministic=True)
        action = action[0]
        actions.append(int(action))

        # 执行动作
        obs, reward, terminated, info = env.step([action])

        if terminated:
            # 获取最终得分 (假设 record_list 最后一个元素是分数，或者根据实际 env 修改)
            # 根据你的 test_bc.py，score 似乎是 record_list 的最后一个元素
            final_score = env.envs[0].unwrapped.record_list[-1]
            env.close()
            return actions, final_score


# ==========================================
# 🚀 主程序
# ==========================================

def main():
    print(f"🚀 开始生成最优动作数据集...")
    print(f"📂 结果将保存至: {OUTPUT_FILE}")

    # 预加载所有模型 (避免在循环中反复加载，节省时间)
    print("🔄 正在加载模型...")
    models = []
    for path in MODEL_PATHS:
        if not os.path.exists(path):
            print(f"⚠️ 警告: 模型路径不存在 {path}")
            # 为了代码不崩溃，这里可以跳过或创建一个 dummy，但在实际运行中应确保路径正确
            continue
        # 注意：MaskablePPO.load 需要传入一个 env 实例，这里先传 None，稍后在推理时再绑定
        # 或者我们可以先创建一个临时环境来加载
        temp_env = DummyVecEnv([make_env(0)])
        model = MaskablePPO.load(path, env=temp_env, device=DEVICE)
        models.append(model)
        print(f"✅ 已加载: {path}")

    if len(models) == 0:
        print("❌ 没有加载到任何模型，请检查路径。")
        return



        # 遍历种子
    for seed in range(START_SEED, END_SEED, STEP_SEED):
        # 打开文件准备写入
        with open(OUTPUT_FILE, 'a+', encoding='utf-8') as f:
            exp_id_counter = 1
            best_score = -float('inf')
            best_actions = []
            best_model_idx = -1

            # print(f"\n--- 处理种子 Seed: {seed} ---")

            # 让每个模型跑一遍
            for idx, model in enumerate(models):

                try:
                    actions, score = run_inference(model, seed)
                    # print(f"模型 {idx + 1} 得分: {score} (长度: {len(actions)})")

                    if score > best_score:
                        best_score = score
                        best_actions = actions
                        best_model_idx = idx

                except Exception as e:
                    print(f"模型 {idx + 1} 运行出错: {e}")

            # 记录最优结果
            if best_score > -float('inf'):
                result = {
                    "id": f"exp_{exp_id_counter:03d}",
                    "seed": seed,
                    "actions": best_actions,
                    "score": best_score,
                    "length": len(best_actions)
                }
                # 写入 JSONL
                f.write(json.dumps(result, ensure_ascii=False) + "\n")
                print(f"🏆 种子 {seed} 最佳得分: {best_score} (来自模型 {best_model_idx + 1}) -> 已保存")
            else:
                print(f"❌ 种子 {seed} 所有模型均运行失败。")

            exp_id_counter += 1

    print(f"\n✅ 全部完成！数据已保存至 {OUTPUT_FILE}")


if __name__ == "__main__":
    main()