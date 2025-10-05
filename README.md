# SwitchInfo.py 使用说明文档

## 1. 程序概述

SwitchInfo.exe 是一个用于批量获取网络设备信息的工具，支持通过 SSH/Telnet 协议连接到各种品牌的网络设备，执行预设命令并收集输出结果。该工具使用多线程技术提高效率，能够同时处理多个设备的连接和信息采集任务。

## 2. 功能特点

- 支持多种网络设备品牌和型号（包括 Cisco、华为、H3C、Juniper 等，请看 设备代号.md）
- 支持多场景配置，可同时管理不同环境下的设备
- 使用多线程技术，提高设备连接和信息采集效率
- 自动保存设备命令输出到文件，并按 IP 地址和命令分类
- 提供详细的日志记录功能，便于排查问题
- 支持连接重试机制，提高采集成功率
- 支持设备备注功能，便于识别和管理设备

## 3. 系统要求

Windows系统，源文件为python3.13环境编译

## 4. 安装与配置

在运行程序前，请确保已下载最新版本


### 4.1 配置文件设置

程序需要至少两个配置文件：`config.ini` 和 `devices.xlsx`。

#### 4.1.1 config.ini 配置

`config.ini` 文件包含两个部分：配置组设置和设备品牌命令设置。

**配置组设置**：

```ini
[config1]
comments = "公司设备"
excel_file = devices.xlsx
output_dir = result/dir1/

[config2]
comments = "客户1设备"
excel_file = devices2.xlsx
output_dir = result/dir2/
```

- `comments`: 配置组的描述信息
- `excel_file`: 设备信息 Excel 文件名
- `output_dir`: 输出目录，结果将保存在该目录下的以时间戳命名的子目录中

**设备品牌命令设置**：

```ini
[cisco_ios]
cmd1 = show running-config
cmd2 = show version
cmd3 = show ip interface brief

[huawei]
cmd1 = display current-configuration
cmd2 = display version
cmd3 = display interface brief
```

- 设备品牌名称必须与 `devices.xlsx` 中的品牌列完全一致（包括大小写）
- `cmd1`, `cmd2`, ...: 要在该品牌设备上执行的命令

#### 4.1.2 devices.xlsx 配置

`devices.xlsx` 文件包含设备连接信息，格式如下：

| IP 地址 | 用户名 | 密码 | 品牌 | 端口 | 备注 |
|--------|--------|------|------|------|------|
| 192.168.1.1 | admin | password | cisco_ios | 22 | 核心交换机 |
| 192.168.1.2 | admin | password | huawei | 22 | 接入交换机 |

- **IP 地址**: 设备的 IP 地址
- **用户名**: 登录设备的用户名
- **密码**: 登录设备的密码
- **品牌**: 设备品牌类型，必须与 `config.ini` 中的品牌名称完全一致
- **端口**: 连接端口（SSH 默认为 22，Telnet 默认为 23）
- **备注**: 设备备注信息（可选）

## 5. 使用方法

### 5.1 运行程序

在命令行中执行以下命令运行程序：

```
SwitchInfo.exe
```

### 5.2 选择配置组

程序启动后，会显示所有可用的配置组：

```
可用的配置组:
1. config1 - 公司设备 (devices1.xlsx)
2. config2 - 客户1设备 (devices2.xlsx)
3. config3 - 客户2设备 (devices3.xlsx)

请选择要执行的配置组编号(多个编号用逗号分隔，输入'all'执行所有):
```

您可以：
- 输入单个编号执行特定配置组
- 输入多个编号（用逗号分隔）执行多个配置组
- 输入 'all' 执行所有配置组

### 5.3 执行过程

程序执行过程中会显示进度条，并实时更新处理状态：

```
处理进度 - 公司设备: 100%|██████████| 10/10 [00:30<00:00,  3.00s/it]
```

## 6. 输出结果

程序执行完成后，会在指定的输出目录下创建以时间戳命名的子目录，例如：`result/dir1/20250507_092916/`

输出文件包括：

1. **设备命令输出文件**：每个设备的每个命令输出保存为单独的文件，命名格式为 `{IP地址}_{备注}_{命令}.txt`
   - 例如：`192.168.1.1_核心交换机_show_running-config.txt`

2. **合并命令文件**：每个设备的所有命令输出合并到一个文件，命名格式为 `{IP地址}_all_commands.txt`
   - 例如：`192.168.1.1_all_commands.txt`

3. **错误日志文件**：记录连接和执行过程中的错误信息，文件名为 `error.log`

## 7. 支持的设备类型

程序支持多种网络设备品牌和型号，完整的支持列表请参考 `设备代号.md`。以下是一些常见的设备类型：

### SSH 设备类型

- `cisco_ios`: Cisco IOS 设备
- `huawei`: 华为设备
- `hp_comware`: H3C 设备
- `juniper`: Juniper 设备
- 等等...

### Telnet 设备类型

- `cisco_ios_telnet`: Cisco IOS 设备（Telnet）
- `huawei_telnet`: 华为设备（Telnet）
- `hp_comware_telnet`: H3C 设备（Telnet）
- 等等...

## 8. 故障排除

### 8.1 常见问题

1. **连接超时**
   - 检查设备 IP 地址是否正确
   - 检查网络连通性
   - 确认设备 SSH/Telnet 服务是否正常运行
   - 检查防火墙设置

2. **认证失败**
   - 检查用户名和密码是否正确
   - 确认设备认证方式是否支持
   - 检查设备是否有访问限制

3. **命令执行失败**
   - 检查命令是否适用于该设备型号
   - 确认用户权限是否足够执行该命令
   - 检查设备品牌名称是否正确匹配

### 8.2 调试模式

可以通过在 `config.ini` 中为特定设备品牌添加 `DEBUG` 参数来启用调试模式：

```ini
[cisco_ios]
DEBUG = true
cmd1 = show running-config
cmd2 = show version
cmd3 = show ip interface brief
```

启用调试模式后，程序会输出更详细的连接和命令执行信息，有助于排查问题。

### 8.3 日志文件

程序运行时会生成 `switch_info.log` 日志文件，记录详细的运行信息和错误信息，可用于问题排查。

## 9. 联系方式

如有任何问题或建议，请发送邮件至：howard@shanghaiit.com

## 10. 版本历史

- v1.1: 当前版本，基本功能实现
- v1: 初始版本
