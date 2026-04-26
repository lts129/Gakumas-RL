import os
from ppo_trainer_record import run_ppo_iteration
import json


def save_expert_logic(seed, action_list, save_path="expert_seeds.jsonl", exp_id="exp_001"):
    """
    保存种子和动作序列，不包含具体状态
    """
    # 1. 数据清洗：分离动作和得分
    # 假设最后一位是得分，前面是动作
    actions = action_list[:-1]
    score = action_list[-1]

    record = {
        "id": exp_id,
        "seed": seed,
        "actions": actions,  # 纯动作列表
        "score": score,  # 用于后续筛选高质量数据
        "length": len(actions)  # 轨迹长度
    }

    # 2. 追加写入 JSONL 文件
    with open(save_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")




mode=0
current_model_path = "../net/ppo_checkpoints_mymodel_S0_V1/ppo_iter_100_rl.zip"
current_threshold = 120000
mean_score=0
print(f"🚀 开始构建专家数据")
for iteration in range(0,10000):
    #通过对每个种子环境重复5000次强化学习训练找到一个相对比较好的专家数据
    action_list=run_ppo_iteration(
        mode=mode,
        init_model_path=current_model_path,
        seed=iteration+1,
        total_timesteps=5000,
        ent_coef=0.05,vf_coef=0.5
    )
    seed = iteration+1
    save_expert_logic(seed, action_list,save_path="../actionlist/expert_seeds_10000.jsonl")
    print(f"✅ Seed{seed},Score{action_list[-1]},逻辑数据已保存")