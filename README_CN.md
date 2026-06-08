[English](./README.md) | 中文

# EvolDir Postdoc Watcher

每天自动爬取 [evoldir.net](https://evoldir.net/brian/Postdocs.html) 上新发布的博士后招聘广告，检测到新广告后通过 Gmail 发送邮件通知。

---

## 前置准备

- Python 3.7+
- Gmail 账号，并开启 [两步验证](https://myaccount.google.com/security)
- 生成 [Gmail App Password](https://myaccount.google.com/apppasswords)：选择 App → **Mail**，Device → **Other**，名称填 `evoldir_watcher`，会得到一串 16 位字符

---

## 第一步：配置凭据

```bash
git clone <repo-url>
cd evoldir-watcher
cp .env.example .env
nano .env    # 填入你的 Gmail 地址和 App Password
```

`.env` 内容示例：

```
EVOLDIR_TO_EMAIL=yourname@gmail.com
EVOLDIR_FROM_EMAIL=yourname@gmail.com
EVOLDIR_GMAIL_APP_PW=xxxxxxxxxxxxxxxx
```

`.env` 已被 `.gitignore` 排除，不会被提交到 GitHub。

---

## 第二步：测试

```bash
python3 evoldir_watcher.py --test
```

`--test` 模式会发送最近 3 条广告到你的邮箱，但**不保存状态**（不会影响后续真实运行的新广告检测）。收到邮件说明配置正确。

---

## 第三步：设置每日定时

根据你的系统选择对应方式。

### Linux 服务器 (Ubuntu/Debian/CentOS)

服务器通常 cron 已在后台运行，直接添加定时任务即可：

```bash
# 编辑 crontab
crontab -e

# 添加以下行（每天北京时间 09:00 执行）
0 9 * * * /bin/bash /home/你的用户名/evoldir-watcher/run_evoldir_watch.sh
```

检查 cron 是否在运行：

```bash
systemctl status cron     # Debian/Ubuntu
systemctl status crond    # CentOS/RHEL
```

如未运行，启动并设为开机自启：

```bash
sudo systemctl enable --now cron    # Debian/Ubuntu
sudo systemctl enable --now crond   # CentOS/RHEL
```

### WSL (Windows Subsystem for Linux)

WSL 默认不启动 cron，需要手动开启。每次重启 WSL 后都要执行一次（也可加入 `~/.bashrc` 自动执行）：

```bash
sudo service cron start
```

然后添加 crontab：

```bash
crontab -e
# 添加：
0 9 * * * /bin/bash /home/你的用户名/evoldir-watcher/run_evoldir_watch.sh
```

为了让 cron 在 WSL 启动时自动运行，在 `~/.bashrc` 末尾添加：

```bash
# 自动启动 cron（需要 sudo 免密码，见下方说明）
sudo service cron start 2>/dev/null
```

关于 sudo 密码：如果不想每次输入密码，运行 `sudo visudo` 并添加：

```
%sudo ALL=(ALL) NOPASSWD: /usr/sbin/service cron start
```

**注意：** WSL 在所有终端窗口关闭后可能会休眠，导致 cron 无法触发。解决方案：始终保持至少一个 WSL 终端窗口开着（最小化即可），或者在 Windows 侧用 [任务计划程序](#windows-任务计划程序) 代替 cron。

### Windows (不用 WSL)

使用 Windows 任务计划程序定时调用 WSL 执行脚本。即使关了 WSL 窗口，Windows 也会自动唤醒 WSL 来执行任务。

**方法一：用 schtasks 命令行创建（在 WSL 终端里执行）**

```bash
schtasks.exe /Create /TN "EvolDirWatcher" \
    /TR "wsl bash /home/你的用户名/evoldir-watcher/run_evoldir_watch.sh" \
    /SC DAILY /ST 09:00 /F
```

**方法二：通过图形界面创建**

1. 按 `Win + R`，输入 `taskschd.msc` 打开任务计划程序
2. 右侧点击 "创建基本任务"
3. 名称：`EvolDirWatcher`
4. 触发器：**每天**，时间设为 `09:00`
5. 操作：**启动程序**，程序填 `wsl`，参数填 `bash /home/你的用户名/evoldir-watcher/run_evoldir_watch.sh`
6. 完成

---

## 工作原理

```
每天 09:00
    → 爬取 evoldir.net 页面
    → 提取所有广告链接，与本地缓存对比
    → 有新广告？
        ├── 是 → 提取 PI 姓名和内容摘要 → 发送 HTML 邮件 → 更新缓存
        └── 否 → 静默退出，不发送任何邮件
```

---

## 文件说明

```
evoldir-watcher/
├── evoldir_watcher.py      # 主脚本
├── run_evoldir_watch.sh    # cron 调用的 wrapper（负责加载 .env）
├── .env.example            # 凭据模板（可提交到 GitHub）
├── .env                    # 你的真实凭据（gitignored）
├── .gitignore
└── README.md
```

运行日志和缓存文件自动存放在 `~/.cache/evoldir_watcher/` 下：

```
~/.cache/evoldir_watcher/
├── seen_links.json    # 已通知过的广告链接
└── cron.log           # 运行日志
```

---

## 常见问题

**Q: 为什么没收到邮件？**
A: 检查 `~/.cache/evoldir_watcher/cron.log` 日志。常见原因：(1) cron 未启动，(2) `.env` 里 App Password 填错，(3) 没有新广告（脚本只在有新增时才发邮件）。

**Q: Gmail 收不到或者进了垃圾箱？**
A: 因为发件人和收件人是同一个 Gmail，一般不会被拦。如果进了垃圾箱，在 Gmail 里标记为 "非垃圾邮件" 即可。

**Q: 怎么重置缓存（比如更换了电脑）？**
A: 删除 `~/.cache/evoldir_watcher/seen_links.json` 即可，下次运行会重新建缓存。注意这会立即把当前页面所有广告当作"新广告"发送给你。
