#!/usr/bin/env bash
# One-time setup of a fresh Ubuntu 24.04 EC2 instance for the wildfire stack.
# Installs Docker Engine + Compose plugin (official Docker apt repo), adds swap,
# clones the repository, creates .env with a random internal token and starts the stack.
#
# Usage (on the EC2 instance):
#   curl -fsSL https://raw.githubusercontent.com/talalvirk/semester-research-devops/main/deploy/ec2-setup.sh -o ec2-setup.sh
#   bash ec2-setup.sh                 # or: BRANCH=develop bash ec2-setup.sh
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/talalvirk/semester-research-devops.git}"
APP_DIR="$HOME/semester-research-devops"
BRANCH="${BRANCH:-main}"

echo "==> Installing Docker Engine and the Compose plugin"
sudo apt-get update -y
sudo apt-get install -y ca-certificates curl git gnupg
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
sudo apt-get update -y
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"

echo "==> Adding 4 GB swap (lets small instances build the images)"
if ! swapon --show | grep -q /swapfile; then
  sudo fallocate -l 4G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

echo "==> Cloning the repository"
if [ ! -d "$APP_DIR/.git" ]; then
  git clone "$REPO_URL" "$APP_DIR"
fi
cd "$APP_DIR"
git checkout "$BRANCH"
git pull --ff-only

echo "==> Creating .env (random ML service token)"
if [ ! -f .env ]; then
  cp .env.example .env
  sed -i "s/^ML_SERVICE_TOKEN=.*/ML_SERVICE_TOKEN=$(openssl rand -hex 32)/" .env
  PUBLIC_IP=$(curl -fsS -H "X-aws-ec2-metadata-token: $(curl -fsS -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')" http://169.254.169.254/latest/meta-data/public-ipv4 || true)
  if [ -n "$PUBLIC_IP" ]; then
    sed -i "s#^CORS_ALLOWED_ORIGINS=.*#CORS_ALLOWED_ORIGINS=http://localhost,http://$PUBLIC_IP#" .env
  fi
fi

echo "==> Building and starting the stack"
sudo docker compose up -d --build
sudo docker compose ps

echo
echo "Done. Log out and back in once so 'docker' works without sudo."
