import os
import sys
sys.path.append("..")
import warnings
from stable_baselines3.common.vec_env import DummyVecEnv
from sb3_contrib import MaskablePPO
from sb3_contrib.common.wrappers import ActionMasker
from envs.card_game_env_record import CardGameEnvRecord
warnings.filterwarnings("ignore", message=".*env.episode_scores_buffer.*")

# --- 保持不变：mask_fn, make_env, ScoreTrackerCallback ---
def mask_fn(env):
    return env._get_action_mask()

def make_env(seed):
    def _init():
        env = CardGameEnvRecord(seed=seed)
        return ActionMasker(env, mask_fn)
    return _init

def run_ppo_iteration(
        init_model_path,
        total_timesteps=5000,
        seed=1,
        ent_coef=0.05,
        vf_coef=2.0,mode=0
):
    if(mode==0):
        from models.model import CustomMaskablePolicy
    elif mode==1:
        from models.model_S1 import CustomMaskablePolicy
    elif mode==2:
        from models.model_S2 import CustomMaskablePolicy
    env = DummyVecEnv([make_env(seed)])

    # ⭐ 核心逻辑：判断传入的模型路径是什么类型
    if os.path.exists(init_model_path):
        # 直接加载整个模型（包含策略、优化器状态、环境归一化参数等） (上一轮的 .zip)
        model = MaskablePPO.load(init_model_path, env=env, device="auto")
        model.verbose=0
        model.ent_coef=ent_coef
        model.vf_coef=vf_coef
        model.n_epochs=2
        model.tensorboard_log=None
    else:
        # ⭐ 容错：文件不存在，从头开始
        print(f"🆕 未找到模型，从头创建新模型")
        model = MaskablePPO(
            CustomMaskablePolicy,  # 传入自定义策略类
            env,verbose=0,
            tensorboard_log="./logs/", device="auto",
            ent_coef=ent_coef, vf_coef=vf_coef,n_epochs=2
        )
    callbacks = []#tracker
    # 5. 开始学习
    model.learn(
        total_timesteps=total_timesteps,  # 你可以根据 total_games_per_iter 调整这个值
        callback=callbacks,
        use_masking=True
    )
    return env.envs[0].unwrapped.record_list