# control/gripper_pwm.py
import wiringpi
import time

GRIPPER_PIN = 19
DUTY_OPEN = 21    # 完全打开
DUTY_CLOSE = 25   # 闭合夹爪

_initialized = False

def init_gripper():
    global _initialized
    if _initialized:
        return
    
    try:
        wiringpi.wiringPiSetup()
        wiringpi.pinMode(GRIPPER_PIN, 1)
        wiringpi.softPwmCreate(GRIPPER_PIN, 0, 100)
        _initialized = True
        print(f"[GRIPPER] 初始化成功")
    except Exception as e:
        print(f"[GRIPPER] 初始化失败: {e}")

def open_gripper():
    """立即打开夹爪"""
    init_gripper()
    
    print(f"[GRIPPER] 打开夹爪")
    try:
        wiringpi.softPwmWrite(GRIPPER_PIN, DUTY_OPEN)
        return True
    except Exception as e:
        print(f"[GRIPPER] 打开失败: {e}")
        return False

def close_gripper():
    """立即闭合夹爪"""
    init_gripper()
    
    print(f"[GRIPPER] 闭合夹爪")
    try:
        wiringpi.softPwmWrite(GRIPPER_PIN, DUTY_CLOSE)
        return True
    except Exception as e:
        print(f"[GRIPPER] 闭合失败: {e}")
        return False

def test_gripper():
    """测试夹爪"""
    print("测试夹爪...")
    
    print("1. 打开夹爪")
    open_gripper()
    time.sleep(1)
    
    print("2. 闭合夹爪")
    close_gripper()
    time.sleep(1)
    
    print("3. 再次打开")
    open_gripper()
    
    print("测试完成")

if __name__ == "__main__":
    test_gripper()