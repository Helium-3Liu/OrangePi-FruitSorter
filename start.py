#!/usr/bin/env python3
from tools.eyehand_calib import run_eyehand_calib
from tools.calib_camera_auto import run_camera_calib
from tools.calib_arm import run_arm_calib
from control.gripper_pwm import open_gripper, close_gripper
import csv
import time
import os

def main():
    print("[SYSTEM] 系统启动中...")
    
    # 检查手眼矩阵
    if not os.path.exists("data/config_relation_matrix.csv"):
        print("[ERROR] 未找到手眼标定矩阵！")
        print("请先执行：")
        print("  1. '摄像头标定'")
        print("  2. '机械臂标定'")
        print("  3. '手眼标定'")
        return

    # 硬件初始化
    try:
        from control.gripper_pwm import init_gripper
        from control.jaka_arm import JakaArm
        
        print("[SYSTEM] 初始化夹爪...")
        init_gripper()
        
        print("[SYSTEM] 初始化机械臂...")
        arm = JakaArm()  # 这会自动移动到HOME位置(0,0,200mm)并关闭夹爪
            
    except Exception as e:
        print(f"[ERROR] 硬件初始化失败: {e}")
        return

    # 感知模块
    try:
        from perception.camera import Camera
        from perception.yolo_detector import YoloDetector
        
        print("[SYSTEM] 初始化摄像头...")
        camera = Camera()
        
        print("[SYSTEM] 初始化YOLO检测器...")
        detector = YoloDetector()
        
    except Exception as e:
        print(f"[ERROR] 感知模块初始化失败: {e}")
        return

    # 语音模块
    try:
        from speech.asr_baidu import BaiduASR
        from speech.llm_parser import LLMParser
        
        print("[SYSTEM] 初始化语音识别...")
        asr = BaiduASR()
        llm = LLMParser()
        
    except Exception as e:
        print(f"[ERROR] 语音模块初始化失败: {e}")
        return

    # 任务代理
    try:
        from agent.task_agent import TaskAgent
        print("[SYSTEM] 初始化任务代理...")
        agent = TaskAgent(
            camera=camera,
            detector=detector,
            arm=arm,
            gripper=None
        )
        
    except Exception as e:
        print(f"[ERROR] 任务代理初始化失败: {e}")
        return

    print("\n" + "="*50)
    print("[SYSTEM] 系统准备就绪！")
    print(f"机械臂已在初始位置 (0, 0, 200mm)")
    print("夹爪已闭合")
    print("="*50)
    print("\n支持指令:")
    print("  '抓个苹果' - 抓取苹果到第1个篮子")
    print("  '抓个石榴' - 抓取石榴到第1个篮子")
    print("  '抓个柿子' - 抓取柿子到第1个篮子")
    print("  '抓个橘子' - 抓取橘子到第1个篮子")
    print("  '抓个柠檬' - 抓取柠檬到第2个篮子")
    print("  '抓个牛油果' - 抓取牛油果到第2个篮子")
    print("  '抓个草莓' - 抓取草莓到第3个篮子")
    print("  '抓个芒果' - 抓取芒果到第4个篮子")
    print("  '抓个鸭梨' - 抓取鸭梨到第4个篮子")
    print("  '抓个香蕉' - 抓取香蕉到用户指定篮子")
    print("\n校准指令:")
    print("  '目标区域标定' - 标定4个篮子位置")
    print("  '摄像头标定' - 摄像头九点标定")
    print("  '机械臂标定' - 机械臂九点标定")
    print("  '手眼标定' - 计算手眼矩阵")
    print("="*50)
    print("\n[SYSTEM] 等待语音指令...")

    while True:
        try:
            # 监听语音
            text = asr.listen()
            if not text:
                continue
            
            print(f"[ASR] 识别结果: {text}")
            
            # 解析意图
            intent = llm.parse(text)
            print(f"[LLM] 解析意图: {intent}")
            
            # 执行任务
            agent.handle_intent(intent, asr_obj=asr)
            
            print("\n[SYSTEM] 任务完成，等待下一个指令...")
            print("-" * 40)
            
        except KeyboardInterrupt:
            print("\n[SYSTEM] 用户退出程序")
            asr.cleanup()
            break
        except Exception as e:
            print(f"[ERROR] 执行错误: {e}")
            time.sleep(1)

if __name__ == "__main__":
    main()