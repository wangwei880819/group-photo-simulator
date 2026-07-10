# 合照拍照模拟器 — 阿里云部署手册

> 适用环境：Alibaba Cloud Linux 3 / CentOS 7+ / Ubuntu 20.04+

---

## 目录

1. [前置准备](#1-前置准备)
2. [服务器初始化](#2-服务器初始化)
3. [部署后端服务](#3-部署后端服务)
4. [Nginx + HTTPS 配置](#4-nginx--https-配置)
5. [Systemd 服务管理](#5-systemd-服务管理)
6. [微信小程序发布](#6-微信小程序发布)
7. [日常运维](#7-日常运维)
8. [附录](#8-附录)

---

## 1. 前置准备

### 1.1 你需要准备的材料

| 项目 | 说明 | 获取方式 |
|------|------|----------|
| 阿里云 ECS 实例 | 建议 2核4G 以上，带宽 ≥ 5Mbps | [阿里云控制台购买](https://ecs.console.aliyun.com) |
| 域名（建议） | 已备案域名，用于 HTTPS 访问 | 阿里云万网 |
| SSL 证书 | HTTPS 必需，微信小程序强制要求 | 阿里云免费证书 或 Let's Encrypt |
| 腾讯云 API 密钥 | 混元大模型+生图调用 | [腾讯云控制台](https://console.cloud.tencent.com/cam/capi) |
| 微信小程序 AppID | 小程序发布必需 | [微信公众平台](https://mp.weixin.qq.com) |

### 1.2 推荐配置

| 配置项 | 开发/测试 | 生产环境 |
|--------|-----------|----------|
| CPU | 2核 | 4核+ |
| 内存 | 4 GB | 8 GB+ |
| 系统盘 | 40 GB | 80 GB+（建议挂载数据盘存图片） |
| 带宽 | 5 Mbps | 10 Mbps+ |
| 系统 | Ubuntu 22.04 LTS | Ubuntu 22.04 LTS |
| 地域 | 华东1（杭州）| 根据用户群选择 |

### 1.3 安全组配置

登录阿里云 ECS 控制台，为实例配置安全组规则：

| 端口 | 方向 | 协议 | 用途 | 建议 |
|------|------|------|------|------|
| 22 | 入方向 | TCP | SSH 远程管理 | 限制 IP（仅你的办公IP） |
| 80 | 入方向 | TCP | HTTP | 开放（Nginx 转发） |
| 443 | 入方向 | TCP | HTTPS | 开放 |
| 8000 | 入方向 | TCP | 后端 API（可选） | 建议仅内网，或临时开放测试 |

---

## 2. 服务器初始化

### 2.1 SSH 连接到服务器

```bash
ssh root@你的服务器公网IP
```

### 2.2 创建应用账户（不要用 root 运行）

```bash
# 创建用户
useradd -m -s /bin/bash appuser
passwd appuser

# 赋予 sudo 权限
usermod -aG sudo appuser
```

### 2.3 安装基础软件

```bash
# Ubuntu
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip nginx git curl ufw

# CentOS / Alibaba Cloud Linux
# sudo yum install -y python3 python3-pip nginx git curl
```

### 2.4 配置防火墙

```bash
sudo ufw allow 22
sudo ufw allow 80
sudo ufw allow 443
sudo ufw enable
```

### 2.5 创建应用目录（用数据盘存储图片）

如果购买了数据盘，先挂载：

```bash
# 查看数据盘设备（通常为 /dev/vdb）
lsblk

# 格式化并挂载
sudo mkfs.ext4 /dev/vdb
sudo mkdir -p /data
sudo mount /dev/vdb /data
echo '/dev/vdb /data ext4 defaults 0 0' | sudo tee -a /etc/fstab

# 创建应用目录
sudo mkdir -p /data/group-photo/{storage,logs}
sudo chown -R appuser:appuser /data/group-photo
```

如果只有系统盘，直接在用户目录创建即可：

```bash
sudo mkdir -p /home/appuser/group-photo/{storage,logs}
sudo chown -R appuser:appuser /home/appuser/group-photo
```

---

## 3. 部署后端服务

> 以下操作以 `appuser` 身份执行，`APP_DIR=/home/appuser/group-photo`

### 3.1 上传代码到服务器

**方式一：Git 拉取（推荐）**

```bash
# 在服务器上
su - appuser
cd /home/appuser
git clone <你的仓库地址> group-photo
cd group-photo/backend
```

**方式二：scp 上传**

```bash
# 在本地 Mac 上
cd /path/to/group-photo-simulator
scp -r backend appuser@你的服务器IP:/home/appuser/group-photo/
```

### 3.2 创建 Python 虚拟环境

```bash
cd /home/appuser/group-photo/backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.3 配置文件

```bash
# 创建生产环境配置
cat > /home/appuser/group-photo/backend/.env << 'EOF'
# === 腾讯云 API 密钥（必填）===
TENCENT_SECRET_ID=你的SecretId
TENCENT_SECRET_KEY=你的SecretKey
TENCENT_REGION=ap-guangzhou

# === 混元大模型 ===
HUNYUAN_MODEL=hunyuan-pro
HUNYUAN_ENDPOINT=hunyuan.tencentcloudapi.com

# === 混元生图 ===
AIART_ENDPOINT=aiart.tencentcloudapi.com
DEFAULT_RESOLUTION=1024:1024
DEFAULT_LOGO_ADD=1

# === 数据库 ===
DATABASE_URL=sqlite:////data/group-photo/storage/app.db

# === 文件存储（使用数据盘路径）===
STORAGE_DIR=/data/group-photo/storage
MAX_UPLOAD_SIZE=10485760

# === 服务配置 ===
HOST=0.0.0.0
PORT=8000
DEBUG=false
EOF
```

> 如果使用系统盘，将以上 `/data/group-photo/` 改为 `/home/appuser/group-photo/`

### 3.4 目录权限

```bash
mkdir -p /data/group-photo/storage/{uploads,results}
chmod 755 /data/group-photo/storage
```

### 3.5 测试启动

```bash
cd /home/appuser/group-photo/backend
source venv/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

看到日志输出 `服务启动成功` 后按 `Ctrl+C` 停止，进入下一步。

---

## 4. Nginx + HTTPS 配置

### 4.1 创建 Nginx 配置

```bash
sudo nano /etc/nginx/sites-available/group-photo
```

写入以下内容：

```nginx
# HTTP → HTTPS 重定向
server {
    listen 80;
    server_name 你的域名.com www.你的域名.com;
    return 301 https://$host$request_uri;
}

# HTTPS 主配置
server {
    listen 443 ssl http2;
    server_name 你的域名.com www.你的域名.com;

    # SSL 证书路径（阿里云免费证书默认位置）
    ssl_certificate     /etc/nginx/ssl/你的域名.pem;
    ssl_certificate_key /etc/nginx/ssl/你的域名.key;

    # SSL 安全配置
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;

    # 上传大小限制
    client_max_body_size 20m;

    # 日志
    access_log /data/group-photo/logs/nginx_access.log;
    error_log  /data/group-photo/logs/nginx_error.log;

    # 静态文件（直接由 Nginx 返回，减轻后端压力）
    location /uploads/ {
        alias /data/group-photo/storage/uploads/;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    location /results/ {
        alias /data/group-photo/storage/results/;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    # API 反向代理到后端
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # 超时设置（生图可能较慢）
        proxy_connect_timeout 120s;
        proxy_send_timeout 120s;
        proxy_read_timeout 120s;
    }

    # WebSocket（如果后续需要）
    location /ws {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### 4.2 启用站点

```bash
# 创建软链接
sudo ln -s /etc/nginx/sites-available/group-photo /etc/nginx/sites-enabled/

# 移除默认站点
sudo rm -f /etc/nginx/sites-enabled/default

# 测试配置
sudo nginx -t

# 重载 Nginx
sudo systemctl reload nginx
```

### 4.3 SSL 证书配置

**方式一：阿里云免费证书**

1. 登录 [阿里云 SSL 证书控制台](https://yundun.console.aliyun.com/?p=cas)
2. 申请免费证书 → 填写域名 → DNS 验证 → 下载 Nginx 格式
3. 上传到服务器：

```bash
# 创建证书目录
sudo mkdir -p /etc/nginx/ssl
# 上传 .pem 和 .key 文件到 /etc/nginx/ssl/
# 确保权限正确
sudo chmod 644 /etc/nginx/ssl/*.pem
sudo chmod 600 /etc/nginx/ssl/*.key
```

**方式二：Let's Encrypt 免费证书（自动续期）**

```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d 你的域名.com -d www.你的域名.com
# 按提示操作，选择 2（自动 HTTPS 重定向）
```

### 4.4 Nginx 性能调优

```bash
# 编辑 Nginx 主配置
sudo nano /etc/nginx/nginx.conf
```

增加以下配置：

```nginx
worker_processes auto;
worker_connections 2048;
gzip on;
gzip_types text/plain application/json text/css application/javascript;
```

---

## 5. Systemd 服务管理

### 5.1 创建 systemd 服务文件

```bash
sudo nano /etc/systemd/system/group-photo.service
```

```ini
[Unit]
Description=Group Photo Simulator API
After=network.target

[Service]
Type=simple
User=appuser
Group=appuser
WorkingDirectory=/home/appuser/group-photo/backend
Environment=PATH=/home/appuser/group-photo/backend/venv/bin:/usr/bin
ExecStart=/home/appuser/group-photo/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 4
Restart=always
RestartSec=5
StandardOutput=append:/data/group-photo/logs/app.log
StandardError=append:/data/group-photo/logs/app_error.log

# 安全加固
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=/data/group-photo/storage
ReadWritePaths=/home/appuser/group-photo/backend/storage

[Install]
WantedBy=multi-user.target
```

> `--workers 4` 建议设为 CPU 核数 × 2

### 5.2 启动服务

```bash
sudo systemctl daemon-reload
sudo systemctl enable group-photo
sudo systemctl start group-photo
sudo systemctl status group-photo
```

### 5.3 常用管理命令

```bash
# 查看状态
sudo systemctl status group-photo

# 查看实时日志
sudo journalctl -u group-photo -f

# 重启
sudo systemctl restart group-photo

# 查看应用日志
tail -f /data/group-photo/logs/app.log
```

### 5.4 配置日志轮转（防止日志占满磁盘）

```bash
sudo nano /etc/logrotate.d/group-photo
```

```
/data/group-photo/logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
}
```

---

## 6. 微信小程序发布

### 6.1 修改前端配置

在本地打开 `miniapp/utils/api.js`，修改后端地址：

```javascript
// 修改前（本地开发）
const BASE_URL = 'http://localhost:8000';

// 修改后（生产环境）
const BASE_URL = 'https://你的域名.com';
```

### 6.2 微信小程序后台配置

1. 登录 [微信公众平台](https://mp.weixin.qq.com)
2. 进入 **开发 → 开发管理 → 开发设置**
3. 找到 **服务器域名** → 点击「修改」
4. 填写以下四个配置：

| 配置项 | 值 |
|--------|-----|
| request 合法域名 | `https://你的域名.com` |
| uploadFile 合法域名 | `https://你的域名.com` |
| downloadFile 合法域名 | `https://你的域名.com` |
| 业务域名 | `你的域名.com` |

> 微信要求必须 HTTPS，不支持 IP 和 HTTP

### 6.3 上传小程序代码

1. 用微信开发者工具打开 `miniapp/` 目录
2. 点击右上角 **上传** 按钮
3. 填写版本号（如 `1.0.0`）和项目备注
4. 上传成功后，进入微信公众平台 → **版本管理**
5. 选择刚上传的版本，点击「提交审核」
6. 审核通过后点击「发布」

### 6.4 审核 Checklist

提交审核前确认：

- [ ] 小程序的页面都有完整内容，没有空白页
- [ ] 所有网络请求都走 HTTPS
- [ ] 后端 API 已部署且访问正常
- [ ] 用户协议和隐私政策已配置（微信公众平台 → 设置 → 基本设置）
- [ ] 小程序类目与功能匹配（建议选「工具 → 图片处理」或「摄影 → 拍照」）

---

## 7. 日常运维

### 7.1 监控命令

```bash
# 检查服务状态
sudo systemctl status group-photo
sudo systemctl status nginx

# 检查磁盘使用
df -h

# 检查内存和 CPU
htop   # 或 top

# 检查日志
tail -100 /data/group-photo/logs/app.log
```

### 7.2 数据库备份

```bash
# 设置定时备份
sudo crontab -e

# 每天凌晨 3 点备份
0 3 * * * cp /data/group-photo/storage/app.db /data/group-photo/storage/backup_$(date +\%Y\%m\%d).db
```

### 7.3 更新部署流程

```bash
# 1. 拉取最新代码
cd /home/appuser/group-photo
git pull

# 2. 安装新依赖
cd backend
source venv/bin/activate
pip install -r requirements.txt

# 3. 重启服务
sudo systemctl restart group-photo

# 4. 验证
curl -s https://你的域名.com/health
```

### 7.4 常见问题排查

| 问题 | 排查方向 |
|------|----------|
| Nginx 502 Bad Gateway | 后端服务未启动 → `sudo systemctl status group-photo` |
| 上传大图失败 | Nginx `client_max_body_size` 太小 → 调整到 50m |
| 生图超时 | 腾讯云 API 限频 → 检查账户余额和配额 |
| 磁盘空间不足 | 清理旧日志 → `find /data/group-photo/logs -name '*.log' -mtime +7 -delete` |
| HTTPS 证书过期 | Let's Encrypt 会自动续期；手动证书需到期前更换 |

---

## 8. 附录

### 8.1 快速部署脚本（一键部署）

将以下内容保存为 `deploy.sh`，在服务器上执行：

```bash
#!/bin/bash
set -e

echo "===== 1. 安装依赖 ====="
sudo apt update
sudo apt install -y python3-venv python3-pip nginx

echo "===== 2. 创建目录 ====="
sudo mkdir -p /data/group-photo/{storage/{uploads,results},logs}
sudo chown -R $USER:$USER /data/group-photo

echo "===== 3. 配置 Python 环境 ====="
cd /home/appuser/group-photo/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

echo "===== 4. 创建 systemd 服务 ====="
sudo cp /home/appuser/group-photo/deploy/group-photo.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable group-photo
sudo systemctl start group-photo

echo "===== 5. 完成 ====="
echo "服务已启动！请配置 Nginx 和 SSL 证书后访问。"
```

### 8.2 配置文件速查

| 文件 | 路径 |
|------|------|
| 后端环境变量 | `/home/appuser/group-photo/backend/.env` |
| Nginx 配置 | `/etc/nginx/sites-available/group-photo` |
| Systemd 服务 | `/etc/systemd/system/group-photo.service` |
| 应用日志 | `/data/group-photo/logs/app.log` |
| 数据库文件 | `/data/group-photo/storage/app.db` |
| 上传图片 | `/data/group-photo/storage/uploads/` |
| 生成图片 | `/data/group-photo/storage/results/` |

### 8.3 费用估算

| 项目 | 月费用（估算） |
|------|---------------|
| ECS 2核4G（按量） | ¥200-400 |
| 带宽 5Mbps | ¥115 |
| 域名（年付） | ¥60-100/年 |
| SSL 证书 | 免费 |
| 腾讯云混元 API | 按量计费，约 ¥0.1-0.5/次 |
| **合计** | **约 ¥400-600/月** |

---

> 部署过程中遇到问题，可以检查应用日志 `tail -f /data/group-photo/logs/app.log` 获取详细错误信息。
