# file: calib_arm.py
import sys
import os
import time
import csv

def run_arm_calib(arm):
    """
    机械臂九点标定
    arm: JakaArm对象
    """
    print("[ARM_CALIB] Starting arm 9-point calibration")
    print("=" * 60)
    
    # 确保在项目根目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    try:
        import jkrc
    except ImportError as e:
        print(f"[ERROR] Failed to import jkrc: {e}")
        print("Please install jkrc library")
        return
    
    # 使用传入的arm对象获取IP
    arm_ip = arm.ip if hasattr(arm, 'ip') else "10.5.5.100"
    
    print("=== 机械臂九点标定坐标采集 ===")
    print("操作说明：")
    print("1. 将机械臂切换到 [Free Drive] 模式（自由拖动）")
    print("2. 用末端工具尖精确对准标定板上第1个圆点中心")
    print("3. 切换到 [Point] 模式（或按下示教器记录点按钮）")
    print("4. 程序会自动记录当前TCP位置的 X, Y")
    print("5. 重复9次，按摄像头九点顺序！！")
    print("按 Ctrl+C 退出")
    print()

    points = []
    recorded_count = 0
    
    try:
        # 使用传入的arm对象（已经初始化）
        robot = arm.robot
        
        print("等待机械臂记录点...")
        print("每记录一个点后，程序会自动检测并保存")
        print("开始记录:")
        
        while recorded_count < 9:
            try:
                # 获取机械臂状态
                ret = robot.get_robot_status()
                if ret[0] != 0:
                    print(f"获取状态失败: {ret[0]}")
                    time.sleep(1)
                    continue
                
                status = ret[1]
                
                # 根据杰控机械臂API，检测是否记录了新点
                # 常见方法：检查某个状态位或等待用户输入
                # 这里我们简化：让用户按Enter键确认
                
                input(f"将机械臂移动到第{recorded_count+1}个点，然后按Enter记录...")
                
                # 获取当前位置
                ret1 = robot.get_tcp_position()
                if ret1[0] == 0:
                    x, y = ret1[1][0], ret1[1][1]
                    print(f"第 {recorded_count+1} 点: [{x:.3f}, {y:.3f}]")
                    points.append([x, y])
                    recorded_count += 1
                    
                    # 显示进度
                    print(f"进度: {recorded_count}/9")
                    
                    # 给用户时间准备下一个点
                    if recorded_count < 9:
                        print(f"准备第{recorded_count+1}个点...")
                        time.sleep(1)
                else:
                    print("获取TCP位置失败")
                    
            except KeyboardInterrupt:
                print("\n用户中断标定")
                break
            except Exception as e:
                print(f"记录点错误: {e}")
                time.sleep(1)
        
    except Exception as e:
        print(f"机械臂连接错误: {e}")
        return
    
    if len(points) == 9:
        # 确保data目录存在
        os.makedirs("data", exist_ok=True)
        
        # 保存到CSV
        csv_path = "data/arm_point.csv"
        with open(csv_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(points)
        
        print(f"\n[SUCCESS] 机械臂九点坐标已保存到 {csv_path}")
        print("点坐标:")
        for i, (x, y) in enumerate(points):
            print(f"  Point {i+1}: [{x:.3f}, {y:.3f}]")
        
        # 验证文件
        if os.path.exists(csv_path):
            print(f"文件验证: {csv_path} 存在，大小: {os.path.getsize(csv_path)} bytes")
        else:
            print("警告: 文件保存失败")
            
    else:
        print(f"\n[WARNING] 只采集了 {len(points)} 个点，未完成标定！")
        if len(points) > 0:
            # 保存已有的点
            os.makedirs("data", exist_ok=True)
            csv_path = "data/arm_point_partial.csv"
            with open(csv_path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerows(points)
            print(f"部分坐标已保存到 {csv_path}")
    
    print("=" * 60)
    print("机械臂标定程序结束")