#!/usr/bin/env python3
"""
香橙派AI Pro专用启动脚本 - 修复权限版
"""

import os
import sys
import subprocess
import signal
import time

def fix_permissions_and_paths():
    """修复权限和路径问题"""
    print("[PERMISSIONS] 修复权限和路径...")
    
    # 获取当前用户的home目录
    sudo_user = os.environ.get('SUDO_USER')
    if sudo_user:
        user_home = f"/home/{sudo_user}"
        print(f"  当前用户: {sudo_user}, home目录: {user_home}")
    else:
        user_home = os.path.expanduser("~")
    
    # 获取项目根目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"  脚本目录: {script_dir}")
    
    # 切换到项目目录
    try:
        os.chdir(script_dir)
        print(f"  已切换到项目目录: {os.getcwd()}")
    except Exception as e:
        print(f"  切换目录失败: {e}")
    
    # 确保data目录存在并有适当权限
    data_dir = os.path.join(script_dir, "data")
    if not os.path.exists(data_dir):
        print(f"  创建data目录: {data_dir}")
        os.makedirs(data_dir, exist_ok=True)
    
    # 设置data目录权限
    try:
        if sudo_user:
            # 改变所有者
            os.system(f"sudo chown -R {sudo_user}:{sudo_user} {data_dir}")
            print(f"  设置data目录所有者: {sudo_user}")
        
        # 设置权限
        os.system(f"sudo chmod -R 755 {data_dir}")
        print(f"  设置data目录权限: 755")
        
        # 同样处理项目根目录
        os.system(f"sudo chmod -R 755 {script_dir}")
        print(f"  设置项目目录权限: 755")
        
    except Exception as e:
        print(f"  设置权限失败: {e}")
    
    # 检查关键文件
    print("  检查关键文件:")
    key_files = [
        "data/config_relation_matrix.csv",
        "data/cam_point.csv", 
        "data/arm_point.csv",
        "data/target_area.csv"
    ]
    
    for file in key_files:
        if os.path.exists(file):
            size = os.path.getsize(file)
            print(f"    ✓ {file} - 存在 ({size} bytes)")
        else:
            print(f"    ✗ {file} - 不存在")
    
    return True

def fix_ssh_x11():
    """修复SSH X11转发"""
    print("[X11] 修复SSH X11环境...")
    
    if 'DISPLAY' in os.environ:
        ssh_display = os.environ['DISPLAY']
        print(f"  使用DISPLAY: {ssh_display}")
        
        # 设置必要的环境变量
        os.environ['QT_X11_NO_MITSHM'] = '1'
        os.environ['QT_DEBUG_PLUGINS'] = '0'
        os.environ['QT_QPA_PLATFORM'] = 'xcb'
        
        # 复制Xauthority
        sudo_user = os.environ.get('SUDO_USER')
        if sudo_user:
            src_xauth = f"/home/{sudo_user}/.Xauthority"
            if os.path.exists(src_xauth):
                try:
                    # 使用合并而不是覆盖
                    cmd = f"xauth merge {src_xauth} 2>/dev/null || true"
                    subprocess.run(cmd, shell=True, check=False)
                    print(f"  ✓ 合并Xauthority")
                except:
                    pass
        
        return True
    
    print("  ✗ 未检测到DISPLAY")
    return False

def check_environment():
    """检查环境"""
    print("[ENV] 环境检查:")
    
    # 检查是否以sudo运行
    is_sudo = os.geteuid() == 0
    print(f"  sudo模式: {'是' if is_sudo else '否'}")
    
    if not is_sudo:
        print("  ⚠ 需要sudo权限才能控制硬件")
        return False
    
    # 检查显示
    display = os.environ.get('DISPLAY', '未设置')
    print(f"  DISPLAY: {display}")
    
    # 检查Python路径
    python_path = sys.executable
    print(f"  Python路径: {python_path}")
    
    # 检查当前工作目录
    print(f"  工作目录: {os.getcwd()}")
    
    # 检查data目录
    data_dir = "data"
    if os.path.exists(data_dir):
        print(f"  data目录: 存在 ({len(os.listdir(data_dir))} 个文件)")
    else:
        print(f"  data目录: 不存在")
    
    return True

def print_banner():
    """打印启动横幅"""
    print("=" * 60)
    print("  香橙派AI Pro - 智能水果分拣系统")
    print("  (修复权限版)")
    print("=" * 60)
    print()

def setup_sudo():
    """设置sudo环境"""
    if os.geteuid() != 0:
        print("[SUDO] 需要root权限，重新启动...")
        
        # 保留必要的环境变量
        env_to_keep = ['DISPLAY', 'XAUTHORITY', 'SSH_CONNECTION', 'SSH_CLIENT', 'HOME', 'USER']
        env_vars = []
        
        for key in env_to_keep:
            if key in os.environ:
                env_vars.append(f"{key}={os.environ[key]}")
        
        # 添加必要的环境变量
        env_vars.append("PYTHONUNBUFFERED=1")
        env_vars.append("QT_X11_NO_MITSHM=1")
        
        # 构建sudo命令
        script_path = os.path.abspath(__file__)
        sudo_cmd = ['sudo', '-E'] + env_vars + [sys.executable, script_path]
        
        print(f"  执行命令: {' '.join(sudo_cmd)}")
        
        # 执行sudo
        os.execvp('sudo', sudo_cmd)
    
    print("[SUDO] 运行在root权限下")
    print()

def signal_handler(sig, frame):
    """信号处理"""
    print(f"\n[系统] 收到信号 {sig}，退出...")
    sys.exit(0)

def main():
    """主函数"""
    # 打印横幅
    print_banner()
    import os
    os.environ['OPENCV_CAMERA_SOURCE'] = '0'
    os.environ['CAMERA_INDEX'] = '0'
    
    print("[SYSTEM] 系统启动中...")
    
    # 设置信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 设置sudo
    setup_sudo()
    
    # 检查环境
    if not check_environment():
        print("  ⚠ 环境检查失败，继续运行...")
    
    # 修复权限和路径
    fix_permissions_and_paths()
    
    # 修复X11
    fix_ssh_x11()
    
    # 导入并运行主程序
    print("\n[系统] 启动主程序...")
    print("-" * 40)
    
    try:
        # 确保在正确的目录
        script_dir = os.path.dirname(os.path.abspath(__file__))
        os.chdir(script_dir)
        
        # 添加项目路径到sys.path
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        
        # 导入主模块
        from start import main as start_main
        
        # 运行主程序
        start_main()
        
    except KeyboardInterrupt:
        print("\n[系统] 用户中断")
    except ImportError as e:
        print(f"[错误] 导入失败: {e}")
        print("请确保在项目目录中运行")
        print(f"当前目录: {os.getcwd()}")
        print(f"尝试的导入路径: {sys.path[0] if sys.path else '空'}")
    except Exception as e:
        print(f"[错误] 启动失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n[系统] 退出")

if __name__ == "__main__":
    main()