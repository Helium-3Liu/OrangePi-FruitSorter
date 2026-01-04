#!/usr/bin/env python3
"""
导出项目所有Python文件的代码和注释
"""

import os
import sys
import re
from datetime import datetime

def extract_python_files(project_path):
    """提取所有Python文件"""
    py_files = []
    
    for root, dirs, files in os.walk(project_path):
        # 跳过不需要的目录
        if '.git' in dirs:
            dirs.remove('.git')
        if '__pycache__' in dirs:
            dirs.remove('__pycache__')
        if 'venv' in dirs:
            dirs.remove('venv')
        if '.idea' in dirs:
            dirs.remove('.idea')
        
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                rel_path = os.path.relpath(filepath, project_path)
                py_files.append((rel_path, filepath))
    
    return sorted(py_files)  # 按字母排序

def read_file_content(filepath):
    """读取Python文件内容"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        try:
            with open(filepath, 'r', encoding='gbk') as f:
                return f.read()
        except:
            return "# [错误：无法解码文件]\n"
    except Exception as e:
        return f"# [错误：读取文件失败 - {str(e)}]\n"

def export_python_code(project_path, output_file="python_code.txt"):
    """导出所有Python代码"""
    project_path = os.path.abspath(project_path)
    
    if not os.path.exists(project_path):
        print(f"错误：路径不存在 - {project_path}")
        return
    
    py_files = extract_python_files(project_path)
    
    if not py_files:
        print("未找到Python文件")
        return
    
    with open(output_file, 'w', encoding='utf-8') as f:
        # 写入头部信息
        f.write("=" * 70 + "\n")
        f.write("Python代码和注释导出\n")
        f.write("=" * 70 + "\n\n")
        
        f.write(f"项目路径: {project_path}\n")
        f.write(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Python文件数: {len(py_files)}\n")
        f.write("\n" + "=" * 70 + "\n\n")
        
        # 写入文件列表
        f.write("文件列表:\n")
        f.write("-" * 40 + "\n")
        for i, (rel_path, _) in enumerate(py_files, 1):
            f.write(f"{i:3d}. {rel_path}\n")
        f.write("\n" + "=" * 70 + "\n\n")
        
        # 写入每个文件的内容
        for i, (rel_path, filepath) in enumerate(py_files, 1):
            f.write(f"\n[文件 {i}/{len(py_files)}] {rel_path}\n")
            f.write("-" * 50 + "\n\n")
            
            content = read_file_content(filepath)
            f.write(content)
            
            if not content.endswith('\n'):
                f.write('\n')
            
            f.write("\n" + "=" * 70 + "\n")
    
    print(f"导出完成！")
    print(f"输出文件: {os.path.abspath(output_file)}")
    print(f"导出了 {len(py_files)} 个Python文件")
    
    return os.path.abspath(output_file)

def main():
    """主函数"""
    print("Python代码导出工具")
    print("-" * 40)
    
    # 获取项目路径
    if len(sys.argv) > 1:
        project_path = sys.argv[1]
    else:
        project_path = os.getcwd()
    
    # 生成输出文件名
    project_name = os.path.basename(os.path.abspath(project_path))
    output_file = f"{project_name}_python_code.txt"
    
    try:
        export_python_code(project_path, output_file)
    except Exception as e:
        print(f"导出失败: {str(e)}")

if __name__ == "__main__":
    main()