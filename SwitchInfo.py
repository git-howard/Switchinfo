import openpyxl
import os
import configparser
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from netmiko import ConnectHandler
from netmiko.exceptions import NetMikoTimeoutException, NetMikoAuthenticationException
import sys
import logging
from typing import Dict, List, Optional
from tqdm import tqdm
import time
import requests
import webbrowser

# 设置日志记录
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('switch_info.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

print('有建议欢迎发邮件至：\033[1;32;40mhoward@shanghaiit.com\033[0m，共享软件欢迎使用')
print('本程序支持大多数的ssh/telnet设备连接，具体支持的设备信息请看说明文件')

def check_version():
    """检查版本是否为最新版本"""
    try:
        # 当前版本号
        current_version = "1.1"
        
        # 远程版本文件URL
        version_url = "http://home.shanghaiit.com:88/ver.txt"
        
        # 发送请求获取远程版本
        response = requests.get(version_url, timeout=5)
        if response.status_code == 200:
            remote_version = response.text.strip()
            
            # 比较版本
            if remote_version != current_version:
                print(f"\n\033[1;31;40m发现新版本 {remote_version} (当前版本: {current_version})\033[0m")
                print("正在打开下载页面...")
                webbrowser.open("http://home.shanghaiit.com:88/")
                input("请按任意键继续...")
            else:
                print(f"\n\033[1;32;40m当前版本 {current_version} 是最新版本\033[0m")
        else:
            print("\n无法检查版本更新，请检查网络连接")
    except Exception as e:
        print(f"\n版本检查失败: {str(e)}")
        logger.error(f'版本检查失败: {str(e)}')

def read_config(file_path):
    try:
        if not os.path.exists(file_path):
            logger.error(f'配置文件不存在: {file_path}')
            return None
            
        config = configparser.ConfigParser()
        # 尝试不同的编码格式
        encodings = ['utf-8', 'gbk', 'gb2312', 'ansi']
        for encoding in encodings:
            try:
                result = config.read(file_path, encoding=encoding)
                if result:
                    logger.info(f'成功使用 {encoding} 编码读取配置文件')
                    break
            except UnicodeDecodeError:
                continue
        
        if not result:
            logger.error(f'配置文件为空或格式错误: {file_path}')
            return None
            
        if not config.sections():
            logger.error(f'配置文件中没有任何配置节: {file_path}')
            return None
            
        return config
    except configparser.Error as e:
        logger.error(f'解析配置文件时出错: {str(e)}')
        return None
    except Exception as e:
        logger.error(f'读取配置文件时出错: {str(e)}')
        return None

def read_excel(file_path):
    try:
        if not os.path.exists(file_path):
            logger.error(f'Excel文件不存在: {file_path}')
            return []
            
        workbook = openpyxl.load_workbook(file_path)
        sheet = workbook.active
        devices = []
        
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if len(row) >= 6:  # 修改为6列
                devices.append({
                    "ip": str(row[0]).strip(),
                    "username": str(row[1]).strip(),
                    "password": str(row[2]).strip(),
                    "brand": str(row[3]).strip(),
                    "port": int(row[4]) if row[4] and str(row[4]).strip().isdigit() else 22,
                    "comment": str(row[5]).strip() if row[5] else ""  # 新增备注字段
                })
            
        return devices
    except Exception as e:
        logger.error(f'读取Excel文件时出错: {str(e)}')
        return []

def process_config_section(section: str, config: configparser.ConfigParser) -> None:
    """处理单个配置组的设备信息采集"""
    comments = config[section].get('comments', '未命名配置')
    excel_file = config[section].get('excel_file')
    output_dir = config[section].get('output_dir', 'result')

    if not excel_file:
        logger.warning(f'配置组 {section} 未指定Excel文件，跳过处理')
        return

    logger.info(f'开始处理: {comments}')
    current_time = datetime.now().strftime('%Y%m%d_%H%M%S')
    result_dir = os.path.join(output_dir, current_time)

    devices = read_excel(excel_file)
    if not devices:
        logger.error(f'{excel_file} 未找到有效设备信息，跳过处理.')
        return

    total_tasks = len(devices)
    counter = 0

    max_workers = min(10, total_tasks)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = []
        with tqdm(total=total_tasks, desc=f"处理进度 - {comments}", ncols=100) as pbar:
            for device in devices:
                counter += 1
                future = executor.submit(get_switch_info, device, config, result_dir, counter, total_tasks)
                future.add_done_callback(lambda p: pbar.update(1))
                futures.append(future)
                time.sleep(0.5)

            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    logger.error(f'任务执行失败: {str(e)}')

    merge_command_files(result_dir)
    logger.info(f'{comments} 处理完成')

def get_app_path():
    """获取应用程序路径"""
    if getattr(sys, 'frozen', False):
        # 打包后的可执行文件路径
        return os.path.dirname(sys.executable)
    else:
        # 开发环境下的脚本路径
        return os.path.dirname(os.path.abspath(__file__))

def main():
    try:
        # 检查版本
        check_version()
        
        # 获取配置文件的绝对路径
        app_path = get_app_path()
        config_file = os.path.join(app_path, 'config.ini')
        logger.info(f'正在读取配置文件: {config_file}')
        
        config = read_config(config_file)
        if not config:
            logger.error('未找到有效配置信息，请检查配置文件是否存在且格式正确.')
            sys.exit(1)
            
        config_sections = [section for section in config.sections() if section.startswith('config')]
        if not config_sections:
            logger.error('配置文件中未找到有效的配置组(以config开头的section)，程序退出.')
            sys.exit(1)

        print("\n可用的配置组:")
        for idx, section in enumerate(config_sections, 1):
            comments = config[section].get('comments', '未命名配置')
            excel_file = config[section].get('excel_file', '未指定文件')
            print(f"{idx}. {section} - {comments} ({excel_file})")

        while True:
            try:
                choice = input("\n请选择要执行的配置组编号(多个编号用逗号分隔，输入'all'执行所有): ")
                if choice.lower() == 'all':
                    selected_sections = config_sections
                    break
                else:
                    indices = [int(x.strip()) for x in choice.split(',')]
                    selected_sections = [config_sections[i-1] for i in indices if 1 <= i <= len(config_sections)]
                    if selected_sections:
                        break
                    print("无效的选择，请重新输入")
            except (ValueError, IndexError):
                print("输入格式错误，请重新输入")

        for section in selected_sections:
            process_config_section(section, config)

        logger.info("所有配置组处理完成.")
        input("请按任意键退出...")

    except KeyboardInterrupt:
        logger.info("程序被用户中断")
    except Exception as e:
        logger.error(f"程序执行出错: {str(e)}")
    finally:
        sys.exit(0)

def get_switch_info(device: Dict, config: configparser.ConfigParser, result_dir: str, counter: int, total_tasks: int, max_retries: int = 3) -> None:
    ip = device["ip"]
    username = device["username"]
    password = device["password"]
    brand = device["brand"]
    port = device["port"]
    comment = device.get("comment", "")  # 获取备注信息

    # 检查是否开启debug模式
    if brand in config and 'DEBUG' in config[brand]:
        debug_enabled = config[brand].getboolean('DEBUG')
        netmiko_logger = logging.getLogger('netmiko')
        if debug_enabled:
            netmiko_logger.setLevel(logging.DEBUG)
            logger.info(f'{ip} 已开启 Netmiko DEBUG 模式')
        else:
            netmiko_logger.setLevel(logging.WARNING)
            logger.info(f'{ip} 已关闭 Netmiko DEBUG 模式')

    device_params = {
        'device_type': brand,
        'host': ip,
        'username': username,
        'password': password,
        'port': port or 22,
        'timeout': 120,
        'banner_timeout': 60,
        'auth_timeout': 60,
        'fast_cli': False,
    }

    for attempt in range(max_retries):
        try:
            with ConnectHandler(**device_params) as ssh:
                if brand in config:
                    commands = [config[brand][cmd] for cmd in config[brand] if cmd.startswith('cmd')]
                    output = {}
                    for command in commands:
                        try:
                            output[command] = ssh.send_command(
                                command, 
                                read_timeout=180,
                                delay_factor=10,
                                max_loops=1000,
                                strip_prompt=False,
                                strip_command=False
                            )
                            time.sleep(1)
                        except Exception as e:
                            logger.error(f'{ip} 执行命令 {command} 失败: {str(e)}')
                            time.sleep(5)
                            try:
                                output[command] = ssh.send_command(
                                    command,
                                    read_timeout=180,
                                    delay_factor=10
                                )
                            except Exception as retry_e:
                                logger.error(f'{ip} 重试执行命令 {command} 失败: {str(retry_e)}')
                    
                    save_to_file(ip, output, result_dir, comment)  # 传入备注信息
                    logger.info(f'{ip} 连接成功，信息已保存.')
                    return
                else:
                    logger.warning(f'不支持的设备品牌: {brand}')
                    return
        except (NetMikoTimeoutException, NetMikoAuthenticationException) as e:
            if attempt == max_retries - 1:
                log_error(ip, str(e), result_dir)
                logger.error(f'{ip} 连接失败: {str(e)}')
            else:
                logger.warning(f'{ip} 连接失败，正在重试 ({attempt + 1}/{max_retries})')
                time.sleep(5)
        except Exception as e:
            if attempt == max_retries - 1:
                log_error(ip, str(e), result_dir)
                logger.error(f'{ip} 未知错误: {str(e)}')
            else:
                logger.warning(f'{ip} 发生错误，正在重试 ({attempt + 1}/{max_retries})')
                time.sleep(5)

def log_error(ip, error_msg, result_dir):
    try:
        os.makedirs(result_dir, exist_ok=True)
        log_file = os.path.join(result_dir, 'error.log')
        with open(log_file, 'a') as f:
            f.write(f'[{datetime.now()}] Error on {ip}: {error_msg}\n')
    except Exception:
        print('记录错误信息失败.')

def save_to_file(ip, output, result_dir, comment=""):
    try:
        os.makedirs(result_dir, exist_ok=True)
        for command, result in output.items():
            # 在文件名中加入备注信息
            filename = command.replace(" ", "_").replace("/", "_").replace("|", "_").replace("\\", "_")
            comment_part = f"_{comment}" if comment else ""
            file_path = os.path.join(result_dir, f'{ip}{comment_part}_{filename}.txt')
            with open(file_path, 'w') as f:
                f.write(f'Command: {command}\n')
                f.write('-' * 50 + '\n')
                f.write(result + '\n\n')
    except Exception as e:
        logger.error(f'保存文件时出错: {str(e)}')

def merge_command_files(result_dir):
    try:
        files_by_ip = {}
        for filename in os.listdir(result_dir):
            if filename.endswith('.txt') and not filename.endswith('_all_commands.txt') and not filename == 'error.log':
                ip = filename.split('_')[0]
                if ip not in files_by_ip:
                    files_by_ip[ip] = []
                files_by_ip[ip].append(os.path.join(result_dir, filename))

        for ip, files in files_by_ip.items():
            merged_file = os.path.join(result_dir, f'{ip}_all_commands.txt')
            with open(merged_file, 'w') as outfile:
                for file_path in sorted(files):
                    with open(file_path, 'r') as infile:
                        outfile.write(infile.read())
        
        logger.info("所有命令输出已合并完成")
    except Exception as e:
        logger.error(f"合并命令文件时出错: {str(e)}")

if __name__ == '__main__':
    main()
