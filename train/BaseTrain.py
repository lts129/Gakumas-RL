import os
from new_ppo_trainer import run_ppo_iteration

mode=0
PPO_CHECKPOINT_DIR = "../net/ppo_checkpoints_mymodel_S%d_V0/"%mode
os.makedirs(PPO_CHECKPOINT_DIR, exist_ok=True)
#需要增加干扰和血量比例的判定


# --- 状态变量 ---
# 初始模型路径
current_model_path = "./ppo_checkpoints_mymodel_S%d_V1/ppo_iter_0_rl.zip"%mode
current_threshold = 120000
mean_score=0
print(f"🚀 开始迭代训练 (RL探索 + 监督提纯)...")
for iteration in range(0,100):
    print(f"\n{'=' * 60}")
    print(f"🔄 第 {iteration + 1} 轮迭代")
    print(f"{'=' * 60}")
    next_model_path = os.path.join(PPO_CHECKPOINT_DIR, f"ppo_iter_{iteration + 1}_rl.zip")
    mean_score=run_ppo_iteration(
        mode=mode,
        init_model_path=current_model_path,
        ppo_save_path=next_model_path,
        score_threshold=current_threshold,
        total_timesteps=10000,ent_coef=0.05,vf_coef=0.5#初始0.03 2.0
    )
    # 更新当前模型路径，指向刚才训练好的 RL 模型
    current_model_path = next_model_path
    current_threshold = max(min(int(current_threshold * 1.1),mean_score*1.5),current_threshold)
print(f"🏁 训练结束！最终模型: {current_model_path}")