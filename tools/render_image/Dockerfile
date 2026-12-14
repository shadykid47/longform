# lf-render: one render package for every render node (RunPod GPU pods, the GCP VM, tests).
# Holds dependencies only: system tools, Python and Node packages, browsers, model weights, Blender and a snapshot of
# the Lemo-Opuscar library (public, CC BY 4.0; third-party parts under their own terms). No repo code, no secrets:
# tools/renderq_runpod.py and tools/renderq_remote.py sync /root/longform code and the job's folder for each job.
# Build (on the GCP VM, which has the disk): tools/render_image/build.sh <version>. Plan: docs/ops/runpod-workers.md.
FROM nvidia/cuda:12.6.3-runtime-ubuntu24.04

ENV DEBIAN_FRONTEND=noninteractive TZ=Asia/Kolkata LANG=C.UTF-8 LC_ALL=C.UTF-8 \
    NVIDIA_DRIVER_CAPABILITIES=all NVIDIA_VISIBLE_DEVICES=all \
    HF_HOME=/root/.cache/huggingface PLAYWRIGHT_BROWSERS_PATH=/root/.cache/ms-playwright \
    PATH=/root/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/local/sbin:/usr/sbin:/sbin

# system: build tools, audio libs, fonts, sshd (RunPod logs in over ssh), GL/EGL/Vulkan loaders for headless Chrome and
# Blender on the NVIDIA driver the host mounts in, X libs Blender links against even in background mode
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl wget git rsync openssh-server tzdata xz-utils unzip jq procps psmisc bc time \
      python3 python3-venv python3-dev build-essential pkg-config \
      espeak-ng libsndfile1 sox poppler-utils nscd zsh libcairo2-dev libpango1.0-dev \
      fontconfig fonts-dejavu fonts-noto-core fonts-noto-cjk fonts-noto-color-emoji \
      libegl1 libgl1 libgles2 libvulkan1 vulkan-tools mesa-vulkan-drivers libglvnd0 \
      libxi6 libxkbcommon0 libxkbcommon-x11-0 libsm6 libice6 libxrender1 libxxf86vm1 libxfixes3 libx11-6 libxext6 \
    && rm -rf /var/lib/apt/lists/*

# Vulkan/EGL vendor files for the NVIDIA driver (the container toolkit mounts the libraries; RunPod hosts do not always
# mount the json). Harmless where the host already provides them.
RUN mkdir -p /etc/vulkan/icd.d /usr/share/glvnd/egl_vendor.d && \
    [ -f /etc/vulkan/icd.d/nvidia_icd.json ] || printf '{"file_format_version":"1.0.0","ICD":{"library_path":"libGLX_nvidia.so.0","api_version":"1.3"}}\n' > /etc/vulkan/icd.d/nvidia_icd.json; \
    [ -f /usr/share/glvnd/egl_vendor.d/10_nvidia.json ] || printf '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}\n' > /usr/share/glvnd/egl_vendor.d/10_nvidia.json

# ffmpeg 7.0.2 static: the exact binaries the render server uses (/opt/ffmpeg7), so every node encodes alike
COPY ctx/ffmpeg7/ /opt/ffmpeg7/
RUN ln -sf /opt/ffmpeg7/ffmpeg /usr/local/bin/ffmpeg && ln -sf /opt/ffmpeg7/ffprobe /usr/local/bin/ffprobe && ffmpeg -hide_banner -version | head -1

# custom fonts from the server (brand fonts, Lemo fonts fetched there)
COPY ctx/fonts/ /usr/share/fonts/truetype/custom/
RUN fc-cache -f >/dev/null

# Node 24 + uv
RUN curl -fsSL https://deb.nodesource.com/setup_24.x | bash - && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/* \
    && curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh && node --version && uv --version

# Blender (headless; Cycles on CUDA/OptiX through the host driver)
ARG BLENDER_VER=4.2.5
RUN curl -fsSL https://download.blender.org/release/Blender${BLENDER_VER%.*}/blender-${BLENDER_VER}-linux-x64.tar.xz | tar -xJ -C /opt \
    && ln -s /opt/blender-${BLENDER_VER}-linux-x64 /opt/blender && ln -s /opt/blender/blender /usr/local/bin/blender \
    && blender -b --version | head -1

# repo venv: requirements.txt + Chatterbox (CUDA torch) + still-to-film (transformers, OpenCV) + data tools
COPY ctx/requirements.txt /tmp/requirements.txt
RUN uv venv --python 3.12 /root/longform/.venv \
    && VIRTUAL_ENV=/root/longform/.venv uv pip install --index-strategy unsafe-best-match \
         --extra-index-url https://download.pytorch.org/whl/cu124 "torch==2.6.0" "torchaudio==2.6.0" \
    && VIRTUAL_ENV=/root/longform/.venv uv pip install --index-strategy unsafe-best-match \
         --extra-index-url https://download.pytorch.org/whl/cu124 -r /tmp/requirements.txt \
         chatterbox-tts num2words "setuptools<81" transformers accelerate opencv-python-headless scipy \
         laspy lazrs scikit-image fonttools brotli huggingface_hub pytest \
         "en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl" \
    && /root/longform/.venv/bin/python -c "import torch, chatterbox, kokoro, faster_whisper, cv2, transformers; print('venv ok', torch.__version__)"

# model weights baked in: Chatterbox, Kokoro, Whisper small.en/small/base.en, still-to-film depth + super-resolution
# (a script file: the legacy builder on the VM has no RUN heredocs)
COPY models.py /tmp/models.py
RUN /root/longform/.venv/bin/python /tmp/models.py

# Lemo-Opuscar: snapshot of the server's library (code + fetched style assets, no outputs), then every package tier
COPY ctx/lemo-opuscar/ /root/lemo-opuscar/
RUN cd /root/lemo-opuscar && rm -rf node_modules .venv \
    && sh plugin/skills/lemo-opuscar/scripts/setup.sh deps voice music \
    && uv pip install --python .venv/bin/python -r requirements-dev.txt brotli \
    && node node_modules/playwright-core/cli.js install-deps chromium-headless-shell \
    && rm -rf /var/lib/apt/lists/* \
    && .venv/bin/python -c "import numpy, scipy, soundfile, kokoro_onnx, faster_whisper, numba, librosa, brotli; print('lemo venv ok')"

# skill renderers: HyperFrames (still-to-film), OpenFilm; pinned and pre-fetched so no render downloads at run time
ARG HYPERFRAMES_VER=0.9.34
ARG OPENFILM_VER=latest
RUN npm install -g --no-audit --no-fund hyperframes@${HYPERFRAMES_VER} openfilm@${OPENFILM_VER} \
    && (hyperframes --version || true) && npm ls -g --depth=0

# sshd for RunPod (key from $PUBLIC_KEY at start); the GCP VM runs jobs with docker exec and never uses it
RUN mkdir -p /run/sshd /root/.ssh && chmod 700 /root/.ssh \
    && sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin prohibit-password/; s/^#\?PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config \
    && printf 'ClientAliveInterval 30\nClientAliveCountMax 6\nAcceptEnv *\n' >> /etc/ssh/sshd_config
COPY start.sh smoke.sh fetch-payload.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/start.sh /usr/local/bin/smoke.sh /usr/local/bin/fetch-payload.sh && mkdir -p /root/longform/logs/queue /workspace \
    && echo "lf-render $(date -u +%F)" > /etc/lf-render-version

WORKDIR /root/longform
CMD ["/usr/local/bin/start.sh"]
