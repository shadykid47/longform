#!/bin/sh
# Container start for lf-render. RunPod: authorise $PUBLIC_KEY, pass the container env to ssh sessions, run sshd in
# the foreground (it keeps the pod up). GCP VM: started with `sleep infinity` instead and used through docker exec.
set -e
mkdir -p /root/.ssh && chmod 700 /root/.ssh
[ -z "$PUBLIC_KEY" ] || { echo "$PUBLIC_KEY" >> /root/.ssh/authorized_keys; chmod 600 /root/.ssh/authorized_keys; }
# ssh sessions don't inherit the container env: keep the useful part in /etc/environment
env | grep -E '^(PATH|HF_HOME|PLAYWRIGHT_BROWSERS_PATH|NVIDIA_[A-Z_]+|CUDA_[A-Z_]+|LD_LIBRARY_PATH|LANG|LC_ALL|TZ|RUNPOD_[A-Z_]+|PAYLOAD_[A-Z]+)=' \
  | grep -v RUNPOD_API > /etc/environment || true
ssh-keygen -A >/dev/null 2>&1
exec /usr/sbin/sshd -D -e
