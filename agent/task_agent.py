# agent/task_agent.py
from tools.eyehand_calib import run_eyehand_calib
from tools.calib_camera_auto import run_camera_calib
from tools.calib_arm import run_arm_calib
from control.gripper_pwm import open_gripper, close_gripper
import csv
import time
import os

def ask_yolo_confidence():
    """询问用户设置YOLO置信度"""
    print("\n" + "="*50)
    print("YOLO检测器置信度设置")
    print("="*50)
    print("建议值:")
    print("  0.3-0.4: 低阈值（检测更多，可能有误检）")
    print("  0.5-0.6: 中阈值（平衡准确率和召回率）")
    print("  0.7-0.8: 高阈值（只检测确信的目标）")
    print("  0.9: 非常高阈值（极少误检，可能漏检）")
    
    while True:
        try:
            confidence = float(input("\n请输入置信度阈值 (0.1-0.9, 推荐0.5): "))
            if 0.1 <= confidence <= 0.9:
                return confidence
            else:
                print("错误：请输入0.1到0.9之间的数值")
        except ValueError:
            print("错误：请输入有效的数字")

def ask_banana_basket():
    """询问用户香蕉要放第几个篮子"""
    print("\n" + "="*50)
    print("香蕉目标篮子设置")
    print("="*50)
    print("香蕉需要单独指定放置的篮子编号")
    
    while True:
        try:
            basket_num = int(input("\n请输入香蕉要放第几个篮子 (1-4): "))
            if 1 <= basket_num <= 4:
                return basket_num
            else:
                print("错误：请输入1-4之间的整数")
        except ValueError:
            print("错误：请输入有效的数字")

class TaskAgent:
    def __init__(self, camera, detector, arm, gripper=None):
        self.camera = camera
        self.detector = detector
        self.arm = arm
        self.gripper = gripper
        
        # 询问YOLO置信度
        self.yolo_confidence = ask_yolo_confidence()
        if hasattr(self.detector, 'set_confidence_threshold'):
            self.detector.set_confidence_threshold(self.yolo_confidence)
        
        # 询问香蕉篮子编号
        self.banana_basket = ask_banana_basket()
        print(f"[AGENT] 香蕉将放置到第 {self.banana_basket} 个篮子")
        
        # 水果分类映射
        self.fruit_category_map = {
            # 第一类：苹果、石榴、柿子、橘子 -> 第1个篮子
            "apple": 1,
            "pomegranate": 1,
            "persimmon": 1,
            "mandarin": 1,
            
            # 第二类：柠檬、牛油果 -> 第2个篮子
            "lemon": 2,
            "avocado": 2,
            
            # 第三类：草莓 -> 第3个篮子
            "strawberry": 3,
            
            # 第四类：芒果、鸭梨 -> 第4个篮子
            "mango": 4,
            "pear": 4,
            
            # 第五类：香蕉 -> 用户指定的篮子
            "banana": self.banana_basket  # 使用用户指定的篮子编号
        }
        
        # 抓取参数
        self.safe_z = 250           # 安全高度
        self.grasp_height = 150     # 抓取高度
        self.approach_height = 250  # 接近高度
        self.place_height = 250     # 放置高度
        self.low_grasp_height = 180 # 低抓取高度（用于香蕉、牛油果等）
        
        # 目标区域坐标
        self.target_area = self._load_target_area()
        
        print(f"[AGENT] 初始化完成")
        print(f"[AGENT] YOLO置信度: {self.yolo_confidence}")
        print(f"[AGENT] 抓取高度: {self.grasp_height}mm")
        print(f"[AGENT] 安全高度: {self.safe_z}mm")
        print(f"[AGENT] 放置高度: {self.place_height}mm")
        print(f"[AGENT] 目标区域数量: {len(self.target_area)}")
        print(f"[AGENT] 水果分类规则:")
        for fruit, category in self.fruit_category_map.items():
            if fruit == "banana":
                print(f"  {fruit}: 第{category}个篮子（用户指定）")
            else:
                print(f"  {fruit}: 第{category}个篮子")

    def _load_target_area(self):
        path = "data/target_area.csv"
        if os.path.exists(path):
            with open(path, "r") as f:
                reader = csv.reader(f)
                positions = [[float(x) for x in row] for row in reader]
                if len(positions) != 4:
                    print("[AGENT] 警告：target_area.csv 格式异常，将使用默认值")
                    return self._default_target_area()
                return positions
        else:
            print("[AGENT] 警告：未找到目标区域文件，使用默认值")
            return self._default_target_area()

    def _default_target_area(self):
        """默认目标区域（4个篮子位置）"""
        return [
            [100, 100, 20],   # 第1个篮子
            [200, 100, 250],   # 第2个篮子
            [100, 200, 250],   # 第3个篮子
            [200, 200, 250]    # 第4个篮子
        ]

    def handle_intent(self, intent: dict, asr_obj=None):
        """
        处理意图
        asr_obj: 语音识别对象，用于控制录音状态
        """
        print(f"[AGENT] 收到意图: {intent}")
        
        if intent["intent"] == "pick":
            fruit_name = intent["fruit"]
            print(f"[AGENT] 开始执行 {fruit_name} 的抓取-放置-复位流程")
            self.execute_pick_and_place(fruit_name)
    
        elif intent["intent"] == "camera_calib":
            print("[AGENT] Camera calibration - release camera first...")
            
            # 先释放摄像头
            if self.camera and hasattr(self.camera, 'release'):
                self.camera.release()
                print("[AGENT] Main camera released")
                time.sleep(3)
            
            try:
                # 强制清理设备锁
                import os
                os.system('fuser -k /dev/video0 2>/dev/null || true')
                time.sleep(2)
                
                # 运行标定
                print("[AGENT] Starting camera calibration...")
                run_camera_calib()
            except Exception as e:
                print(f"[AGENT] Calibration failed: {e}")
            
            # 标定完成后重新初始化摄像头
            print("[AGENT] Calibration done, re-initializing camera...")
            try:
                from perception.camera import Camera
                self.camera = Camera()
                print("[AGENT] Camera re-initialized successfully")
            except Exception as e:
                print(f"[AGENT] Camera re-initialization failed: {e}")
    
        elif intent["intent"] == "arm_calib":
            print("[AGENT] Starting arm calibration...")
            
            # 如果有语音识别对象，暂停录音
            if asr_obj and hasattr(asr_obj, 'pause_listening'):
                asr_obj.pause_listening()
                print("[AGENT] 语音识别已暂停")
            
            try:
                run_arm_calib(self.arm)
                print("[AGENT] Arm calibration completed")
            except Exception as e:
                print(f"[AGENT] Arm calibration failed: {e}")
            finally:
                # 恢复语音识别
                if asr_obj and hasattr(asr_obj, 'resume_listening'):
                    asr_obj.resume_listening()
                    print("[AGENT] 语音识别已恢复")
    
        elif intent["intent"] == "eyehand_calib":
            print("[AGENT] Starting eye-hand calibration...")
            
            # 暂停语音识别
            if asr_obj and hasattr(asr_obj, 'pause_listening'):
                asr_obj.pause_listening()
            
            try:
                run_eyehand_calib()
            except Exception as e:
                print(f"[AGENT] Eye-hand calibration failed: {e}")
            finally:
                # 恢复语音识别
                if asr_obj and hasattr(asr_obj, 'resume_listening'):
                    asr_obj.resume_listening()
    
        elif intent["intent"] == "calib_target_area":
            print("[AGENT] 开始标定目标区域")
            try:
                self.calib_target_area()
            except Exception as e:
                print(f"[AGENT] 目标区域标定失败: {e}")
    
        else:
            print(f"[AGENT] Unknown command: {intent}")

    def get_basket_for_fruit(self, fruit_name):
        """根据水果名称获取对应的篮子编号"""
        fruit_name_lower = fruit_name.lower()
        
        if fruit_name_lower in self.fruit_category_map:
            basket_num = self.fruit_category_map[fruit_name_lower]
            return basket_num
        else:
            print(f"[AGENT] 警告：未知水果 '{fruit_name}'，使用第1个篮子")
            return 1

    def execute_pick_and_place(self, fruit_name):
        """
        执行完整流程：抓取→放置→复位
        使用强化检测提高准确性
        """
        print("="*40)
        print(f"[AGENT] 开始 {fruit_name} 流程")
        
        try:
            # 阶段1: 使用强化检测寻找水果
            print(f"[AGENT] 强化检测 {fruit_name}...")
            
            # 确保在安全高度
            self.arm.move_safe_z()
            
            # 使用detector的新方法进行强化检测
            target_detection = self.detector.detect_robust(
                camera=self.camera,
                target_fruit=fruit_name,
                max_retries=6
            )
            
            if target_detection is None:
                print(f"[AGENT] 经过6次尝试仍未找到 {fruit_name}")
                return False
            
            print(f"[AGENT] 找到 {fruit_name}，置信度: {target_detection['conf']:.3f}")
            print(f"[AGENT] 位置: ({target_detection['bbox'][0]:.1f}, {target_detection['bbox'][1]:.1f})")
            
            # 抓取水果
            success = self.pick_fruit_to_safe_height(target_detection["bbox"], fruit_name)
            if not success:
                print("[AGENT] 抓取失败")
                return False
            
            # 阶段2: 放置到目标区域
            print(f"[AGENT] 放置 {fruit_name}")
            
            # 获取对应的篮子编号
            basket_num = self.get_basket_for_fruit(fruit_name)
            
            if len(self.target_area) >= basket_num:
                target_basket = self.target_area[basket_num - 1]
                print(f"[AGENT] 放置到第{basket_num}个篮子")
                
                success = self.place_fruit_to_basket(target_basket, fruit_name)
                if not success:
                    print("[AGENT] 放置失败")
                    return False
            else:
                print("[AGENT] 没有目标区域，在当前位置释放")
                from control.gripper_pwm import open_gripper
                open_gripper()
            
            # 阶段3: 复位
            print("[AGENT] 复位机械臂")
            self.reset_arm()
            
            print("="*40)
            print(f"[AGENT] {fruit_name} 流程完成")
            print("="*40)
            return True
            
        except Exception as e:
            print(f"[AGENT] 流程执行失败: {e}")
            import traceback
            traceback.print_exc()
            self.arm.move_safe_z()
            return False

    def pick_fruit_to_safe_height(self, position, fruit_name="fruit"):
        """抓取水果到安全高度"""
        print(f"[AGENT] 抓取 {fruit_name}")
        
        try:
            target_x = float(position[0])
            target_y = float(position[1])
            
            print(f"[AGENT] 像素坐标: ({target_x:.1f}, {target_y:.1f})")
            
            # 转换为机械臂坐标
            arm_x, arm_y = self.arm.pixel_to_arm_xy(target_x, target_y)
            print(f"[AGENT] 机械臂坐标: ({arm_x:.1f}, {arm_y:.1f})")
            
            # 移动到目标上方
            print(f"[AGENT] 移动到目标上方")
            if not self.arm.move_to_target_above(arm_x, arm_y, self.approach_height):
                return False
        
            # 到达目标上方后立即打开夹爪
            print("[AGENT] 打开夹爪")
            open_gripper()  # 立即打开，不等待
            
            # 判断是否为香蕉，使用不同的抓取高度和逻辑
            if fruit_name.lower() in ['banana', 'avocado']:  # 改为小写比较
                print("[AGENT] 抓取香蕉或者牛油果，抓取高度调整为180mm，等待2秒让爪子抓稳...")
                # 香蕉使用180mm抓取高度
                if not self.arm.move_xyz(z=165, speed=3):
                    self.arm.move_safe_z()
                    return False
                close_gripper()
                time.sleep(2)  # 等待2秒
            else:
                # 非香蕉使用默认抓取高度
                print(f"[AGENT] 下降到抓取高度 {self.grasp_height}mm")
                if not self.arm.move_xyz(z=self.grasp_height, speed=3):
                    self.arm.move_safe_z()
                    return False
                # 闭合夹爪
                print("[AGENT] 闭合夹爪")
                close_gripper()  # 立即闭合，不等待
            
            # 抬升到安全高度
            print("[AGENT] 抬升到安全高度")
            if not self.arm.move_safe_z():
                return False
                
            return True
            
        except Exception as e:
            print(f"[AGENT] 抓取失败: {e}")
            return False
            

            
            # 抬升到安全高度
            print("[AGENT] 抬升到安全高度")
            if not self.arm.move_safe_z():
                return False
                
            return True
            
        except Exception as e:
            print(f"[AGENT] 抓取失败: {e}")
            return False

    def place_fruit_to_basket(self, basket_position, fruit_name="fruit"):
        """放置水果到篮子"""
        print(f"[AGENT] 放置到篮子")
        
        try:
            basket_x, basket_y = basket_position[0], basket_position[1]
            
            # 移动到篮子上方
            print(f"[AGENT] 移动到篮子")
            if not self.arm.move_to_target_above(basket_x, basket_y, self.safe_z):
                return False
            
            # 下降到放置高度
            print(f"[AGENT] 下降到放置高度 {self.place_height}mm")
            if not self.arm.move_xyz(z=self.place_height, speed=3):
                self.arm.move_safe_z()
                return False
            
            # 立即释放水果
            print("[AGENT] 释放水果")
            open_gripper()  # 立即打开
            time.sleep(5)
            # 返回安全高度
            print("[AGENT] 返回安全高度")
            self.arm.move_safe_z()
            
            return True
            
        except Exception as e:
            print(f"[AGENT] 放置失败: {e}")
            return False

    def reset_arm(self):
        """复位机械臂到HOME位置 - 使用机械臂的复位方法"""
        print("[AGENT] 复位机械臂")
        
        try:
            # 使用机械臂的复位方法，确保按原路径返回
            success = self.arm.return_to_home()
            if not success:
                print("[AGENT] 复位失败")
                return False
            
            print("[AGENT] 复位完成")
            return True
            
        except Exception as e:
            print(f"[AGENT] 复位失败: {e}")
            return False
            return False

    def calib_target_area(self):
        """
        手动标定4个篮子位置
        """
        print("[AGENT] 进入目标区域标定模式")
        print("请按机械臂 FREE 模式移动到每个篮子正上方，然后按 Enter 确认")
        
        positions = []
        for i in range(4):
            input(f"移动到第{i+1}个篮子位置后，按 Enter 确认...")
            try:
                pos = self.arm.record_point()
                positions.append([pos[0], pos[1], self.safe_z])
                print(f"第{i+1}个篮子坐标记录: {positions[-1]}")
            except Exception as e:
                print(f"记录第{i+1}个点失败: {e}")
                return

        # 保存 CSV
        os.makedirs("data", exist_ok=True)
        try:
            with open("data/target_area.csv", "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerows(positions)
            print("[AGENT] 目标区域标定完成，保存到 data/target_area.csv")
            self.target_area = positions
            print("[AGENT] 目标区域坐标:")
            for i, pos in enumerate(positions):
                print(f"  篮子{i+1}: ({pos[0]:.1f}, {pos[1]:.1f})")
        except Exception as e:
            print(f"[AGENT] 保存失败: {e}")


if __name__ == "__main__":
    print("TaskAgent 模块测试")