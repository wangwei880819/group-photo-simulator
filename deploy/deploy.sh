#!/bin/bash
# ============================================================
# 合照拍照模拟器 — 一键部署脚本
# 使用方法: chmod +x deploy.sh && ./deploy.sh
# 适用: Ubuntu 20.04+ / Alibaba Cloud Linux 3
# ============================================================
set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log()  { echo -e "${GREEN}[✓]${NC} $1"; }
warn() { echo -e "${YELLOW}[!]${NC} $1"; }
err()  { echo -e "${RED}[✗]${NC} $1"; exit 1; }

# ---- 配置 ----
APP_USER="appuser"
APP_DIR="/home/${APP_USER}/group-photo"
DATA_DIR="/data/group-photo"

# 如果未购买数据盘，改用用户目录
if [ ! -d "/data" ]; then
    warn "未检测到 /data 目录，将使用 ${APP_USER} 主目录存储数据"
    DATA_DIR="${APP_DIR}"
fi

echo "========================================="
echo "  合照拍照模拟器 — 一键部署"
echo "========================================="
echo ""

# ----- 检查 root 权限 -----
if [ "$(id -u)" -ne 0 ]; then
    err "请使用 root 用户运行: sudo bash deploy.sh"
fi

# ----- 1. 系统更新 & 基础软件 -----
log "更新系统并安装基础软件..."
apt update -qq && apt upgrade -y -qq
apt install -y -qq python3 python3-venv python3-pip nginx curl git ufw

# ----- 2. 创建目录结构 -----
log "创建应用目录..."
mkdir -p ${DATA_DIR}/{storage/{uploads,results},logs}
chown -R ${APP_USER}:${APP_USER} ${DATA_DIR}

# ----- 3. 配置 Python 环境 -----
if [ ! -f "${APP_DIR}/backend/requirements.txt" ]; then
    err "未找到 ${APP_DIR}/backend/ 目录，请确认代码已上传"
fi

log "安装 Python 依赖..."
cd ${APP_DIR}/backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q

# 检查 .env 文件
if [ ! -f "${APP_DIR}/backend/.env" ]; then
    warn ".env 文件不存在，请手动创建并填入腾讯云密钥"
fi

# 创建必要目录
mkdir -p ${APP_DIR}/backend/storage/{uploads,results}
ln -sf ${DATA_DIR}/storage/uploads ${APP_DIR}/backend/storage/uploads
ln -sf ${DATA_DIR}/storage/results ${APP_DIR}/backend/storage/results
ln -sf ${DATA_DIR}/storage/app.db ${APP_DIR}/backend/storage/app.db 2>/dev/null || true

# ----- 4. 安装 systemd 服务 -----
log "配置 systemd 服务..."
cp ${APP_DIR}/deploy/group-photo.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable group-photo
systemctl start group-photo

sleep 2
if systemctl is-active --quiet group-photo; then
    log "后端服务已启动"
else
    warn "后端服务启动失败，请检查: sudo journalctl -u group-photo -n 50"
fi

# ----- 5. 配置防火墙 -----
log "配置防火墙..."
ufw allow 22 > /dev/null 2>&1
ufw allow 80 > /dev/null 2>&1
ufw allow 443 > /dev/null 2>&1
ufw --force enable > /dev/null 2>&1

# ----- 6. 测试 -----
log "测试服务..."
sleep 1
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/health 2>/dev/null || echo "000")
if [ "$HTTP_CODE" = "200" ]; then
    log "API 健康检查通过 (HTTP ${HTTP_CODE})"
else
    warn "API 健康检查异常 (HTTP ${HTTP_CODE})，请检查日志"
fi

# ----- 完成 -----
echo ""
echo "========================================="
echo "  部署完成！"
echo "========================================="
echo ""
echo "  后端 API:    http://$(hostname -I | awk '{print $1}'):8000"
echo "  健康检查:    http://$(hostname -I | awk '{print $1}'):8000/health"
echo "  API 文档:    http://$(hostname -I | awk '{print $1}'):8000/docs"
echo ""
echo "  后续步骤:"
echo "  1. 配置 .env 文件填入腾讯云密钥"
echo "  2. 配置 Nginx + HTTPS（参考 docs/deploy-aliyun.md）"
echo "  3. 在微信小程序后台配置服务器域名"
echo ""
echo "  常用命令:"
echo "  sudo systemctl status group-photo   # 查看状态"
echo "  sudo systemctl restart group-photo   # 重启服务"
echo "  sudo journalctl -u group-photo -f    # 查看日志"
echo ""
