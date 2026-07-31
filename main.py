# -*- coding: utf-8 -*-
"""
主程序入口
提供菜单式交互界面，整合批改、存储、设置功能
"""

import sys
import os
import time
import json
import concurrent.futures

from config import ConfigManager
from grader import EssayGrader
import storage


def clear_screen():
    """跨平台清屏"""
    os.system("cls" if os.name == "nt" else "clear")


def print_header():
    """打印系统标题头"""
    print("=" * 52)
    print("         🎯  初中语文 AI 作文批改系统")
    print("=" * 52)


def print_menu():
    """打印主菜单"""
    print()
    print("  ┌──────────────────────────────────────────┐")
    print("  │                                          │")
    print("  │    1. ✏️  开始批改作文                    │")
    print("  │    2. 📚  查看批改历史                    │")
    print("  │    3. 🔧  系统设置                       │")
    print("  │    4. 🚪  退出系统                       │")
    print("  │                                          │")
    print("  └──────────────────────────────────────────┘")


def print_loading(message, future, timeout=120):
    """
    在API调用期间显示动态加载动画
    message: 初始提示文字
    future: concurrent.futures的Future对象
    timeout: 超时秒数
    """
    frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    hints = [
        "AI老师正在审题…",
        "AI老师正在分析结构…",
        "AI老师正在评估语言…",
        "AI老师正在创意点评…",
        "AI老师正在撰写评语…"
    ]
    i = 0
    start = time.time()
    while not future.done():
        elapsed = time.time() - start
        if elapsed > timeout:
            return {"error": "批改超时，请检查网络后重试"}
        hint = hints[(i // 8) % len(hints)]
        sys.stdout.write(f"\r\033[33m{frames[i % len(frames)]} {hint}\033[0m")
        sys.stdout.flush()
        time.sleep(0.12)
        i += 1
    # 清除加载行
    sys.stdout.write("\r" + " " * 40 + "\r")
    sys.stdout.flush()
    return future.result()


def print_result(title, result):
    """格式化输出批改结果，评分、维度、优缺点、建议、润色"""
    if "error" in result:
        print(f"\n  \033[31m❌ {result['error']}\033[0m\n")
        return

    total = result["total_score"]
    dims = result["dimensions"]

    # 等级标签
    if total >= 90:
        level = "优秀"
    elif total >= 80:
        level = "良好"
    elif total >= 70:
        level = "中等"
    elif total >= 60:
        level = "及格"
    else:
        level = "不及格"

    # 标题和总分
    print(f"\n  ┌{'─' * 40}┐")
    print(f"  │  📖 《{title}》{' ' * max(0, 30 - len(title))} │")
    print(f"  ├{'─' * 40}┤")
    print(f"  │  综合评分：\033[36m{total:>3}分\033[0m（{level}）{' ' * (18 - len(level))}│")
    print(f"  └{'─' * 40}┘")

    # 维度评分
    print(f"\n  \033[36m维度评分：\033[0m")
    for name, score in dims.items():
        bar = "█" * (score // 2) + "░" * (12 - score // 2)
        print(f"    {name}：{score:>2d}/25  {bar}")

    # 优点
    strengths = result.get("strengths", [])
    if strengths:
        print(f"\n  \033[32m✅ 优点：\033[0m")
        for s in strengths[:3]:
            print(f"    • {s}")

    # 不足
    weaknesses = result.get("weaknesses", [])
    if weaknesses:
        print(f"\n  \033[31m❌ 不足：\033[0m")
        for w in weaknesses[:3]:
            print(f"    • {w}")

    # 改进建议
    suggestions = result.get("suggestions", "")
    if suggestions:
        print(f"\n  \033[33m💡 改进建议：\033[0m")
        print(f"    {suggestions}")

    # 润色示范
    polished = result.get("polished", "")
    if polished:
        print(f"\n  \033[35m✨ 润色示范：\033[0m")
        print(f"    {polished}")

    print()


def input_essay():
    """
    交互式输入作文标题和正文
    正文以单独一行 --- 结束
    返回 (title, content)，取消返回 (None, None)
    """
    print("\n  \033[36m请输入作文信息（输入 /cancel 取消）：\033[0m\n")

    title = input("  标题：").strip()
    if title.strip().lower() == "/cancel":
        return None, None
    if not title:
        print("  \033[31m⚠️  标题不能为空！\033[0m")
        return None, None

    print("  正文（输入 --- 单独一行结束）：")
    lines = []
    while True:
        line = input()
        if line.strip() == "---":
            break
        if line.strip().lower() == "/cancel":
            return None, None
        lines.append(line)

    content = "\n".join(lines).strip()
    if not content:
        print("  \033[31m⚠️  正文不能为空！\033[0m")
        return None, None

    return title, content


def start_grading(config):
    """批改作文子流程：输入 -> 确认 -> 调用API -> 显示结果 -> 保存"""
    clear_screen()
    print_header()

    title, content = input_essay()
    if title is None:
        return

    # 确认信息
    print(f"\n  标题：{title}")
    print(f"  字数：{len(content)}字")
    c = input("  确认批改？(y/n)：").strip().lower()
    if c != "y":
        print("  已取消")
        input("\n  按回车键返回...")
        return

    # 在后台线程执行API调用，前台显示动画
    grader = EssayGrader(
        api_key=config.config["api_key"],
        base_url=config.config["base_url"],
        model=config.config["model"]
    )

    with concurrent.futures.ThreadPoolExecutor() as executor:
        future = executor.submit(grader.grade, title, content)
        result = print_loading("正在批改", future)

    clear_screen()
    print_header()
    print(f"  作文批改完成")
    print_result(title, result)

    # 保存记录
    if "error" not in result:
        record_id = storage.save_record(title, content, result)
        print(f"  \033[90m📝 记录已保存（编号：{record_id}）\033[0m\n")

    input("  按回车键返回主菜单...")


def view_history():
    """查看/管理批改历史记录"""
    clear_screen()
    print_header()

    records = storage.get_all_records()
    if not records:
        print("\n  \033[33m📭 暂无批改记录\033[0m\n")
        input("  按回车键返回...")
        return

    print(f"\n  \033[36m📚 批改历史记录（共{len(records)}条）\033[0m\n")
    print(f"  {'编号':<6} {'标题':<20} {'分数':<6} {'时间':<20}")
    print("  " + "-" * 56)
    for r in records:
        sid = str(r["id"])
        print(f"  {sid:<6} {r['title']:<20} {str(r['score']):<6} {r['timestamp']:<20}")

    print("\n  操作选项：")
    print("    v <编号>  查看详情")
    print("    d <编号>  删除记录")
    print("    a         清空全部记录")
    print("    q         返回主菜单")

    while True:
        cmd = input("\n  请输入操作：").strip().split()
        if not cmd:
            continue
        action = cmd[0].lower()

        if action == "q":
            break

        elif action in ("v", "d") and len(cmd) > 1:
            try:
                rid = int(cmd[1])
            except ValueError:
                print("  \033[31m⚠️  无效编号\033[0m")
                continue

            if action == "d":
                if storage.delete_record(rid):
                    print("  \033[32m✅ 已删除\033[0m")
                    records = storage.get_all_records()
                else:
                    print("  \033[31m⚠️  未找到该记录\033[0m")
                continue

            # 查看详情
            record = storage.get_record_by_id(rid)
            if not record:
                print("  \033[31m⚠️  未找到该记录\033[0m")
                continue

            clear_screen()
            print_header()
            print(f"\n  批改时间：{record['timestamp']}")
            print_result(record["title"], record["result"])
            input("  按回车键继续...")

            # 刷新列表
            clear_screen()
            print_header()
            records = storage.get_all_records()
            if records:
                print(f"\n  \033[36m📚 批改历史记录（共{len(records)}条）\033[0m\n")
                print(f"  {'编号':<6} {'标题':<20} {'分数':<6} {'时间':<20}")
                print("  " + "-" * 56)
                for r in records:
                    print(f"  {r['id']:<6} {r['title']:<20} {str(r['score']):<6} {r['timestamp']:<20}")
            print("\n  操作选项：")
            print("    v <编号>  查看详情")
            print("    d <编号>  删除记录")
            print("    a         清空全部记录")
            print("    q         返回主菜单")

        elif action == "a":
            c = input("  确认清空全部记录？(y/n)：").strip().lower()
            if c == "y":
                storage.clear_all()
                print("  \033[32m✅ 已清空\033[0m")
                break

        else:
            print("  \033[31m⚠️  无效操作\033[0m")


def settings_menu(config):
    """系统设置子菜单：API密钥、地址、模型"""
    while True:
        clear_screen()
        print_header()
        info = config.get_info()

        print(f"\n  \033[36m🔧 系统设置\033[0m\n")
        print(f"  API状态：{'✅ 已配置' if config.is_ready() else '❌ 未配置'}")
        print(f"  API地址：{info['API地址']}")
        print(f"  模    型：{info['模型']}")
        print(f"  API密钥：{info['密钥']}")
        print()
        print("  操作选项：")
        print("    1. 配置API密钥")
        print("    2. 修改API地址")
        print("    3. 修改模型名称")
        print("    4. 查看注册指引")
        print("    q. 返回主菜单")

        cmd = input("\n  请输入操作：").strip().lower()

        if cmd == "q":
            break
        elif cmd == "1":
            key = input("  请输入API密钥：").strip()
            if key:
                config.update("api_key", key)
                print("  \033[32m✅ API密钥已保存\033[0m")
            else:
                print("  \033[31m⚠️  密钥不能为空\033[0m")
            time.sleep(1)
        elif cmd == "2":
            current = config.config.get("base_url", "")
            url = input(f"  请输入API地址（当前：{current}）：").strip()
            if url:
                config.update("base_url", url)
                print("  \033[32m✅ API地址已更新\033[0m")
                time.sleep(1)
        elif cmd == "3":
            current = config.config.get("model", "")
            model = input(f"  请输入模型名称（当前：{current}）：").strip()
            if model:
                config.update("model", model)
                print("  \033[32m✅ 模型名称已更新\033[0m")
                time.sleep(1)
        elif cmd == "4":
            clear_screen()
            print()
            print(config.get_registration_guide())
            input("\n  按回车键返回...")
        else:
            print("  \033[31m⚠️  无效操作\033[0m")
            time.sleep(1)


def run_cli(config):
    """CLI模式主循环"""
    while True:
        clear_screen()
        print_header()
        if not config.is_ready():
            print("  \033[33m⚠️  提示：API密钥未配置，请先进入系统设置配置\033[0m")
        print_menu()

        choice = input("\n  请选择操作 (1-4)：").strip()

        if choice == "1":
            if not config.is_ready():
                print("\n  \033[31m❌ 请先配置API密钥（选择菜单3）\033[0m")
                input("\n  按回车键返回...")
                continue
            try:
                start_grading(config)
            except KeyboardInterrupt:
                print("\n  已取消")
                continue
        elif choice == "2":
            try:
                view_history()
            except KeyboardInterrupt:
                continue
        elif choice == "3":
            try:
                settings_menu(config)
            except KeyboardInterrupt:
                continue
        elif choice == "4":
            print("\n  感谢使用，再见！👋\n")
            break
        else:
            print("  \033[31m⚠️  无效选择，请输入1-4\033[0m")
            time.sleep(1)


def run_gui(config):
    """GUI模式启动"""
    from gui import EssayGraderGUI
    app = EssayGraderGUI(config)
    app.run()


def main():
    """程序入口：检测模式 + 初始化配置 + 启动界面"""
    try:
        import requests
    except ImportError:
        print("❌ 缺少依赖库 requests")
        print("请运行：pip install requests")
        input("\n按回车键退出...")
        sys.exit(1)

    config = ConfigManager()

    # 判断启动模式：--cli 强制命令行，否则自动检测GUI
    if "--cli" in sys.argv:
        mode = "cli"
    else:
        try:
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()
            root.destroy()
            mode = "gui"
        except Exception:
            mode = "cli"

    if mode == "gui":
        run_gui(config)
    else:
        # 首次运行或无API_KEY时给出提示
        if not config.is_ready():
            clear_screen()
            print_header()
            print("\n  \033[33m⚠️  检测到API密钥未配置\033[0m")
            print()
            print(config.get_registration_guide())
            print()
            input("  按回车键进入主菜单...")
        run_cli(config)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n  程序已退出")
        sys.exit(0)
