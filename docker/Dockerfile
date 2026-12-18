# ECHO diary, graded as kind "web": Flask on 0.0.0.0:5000, health path /.
# Build from the context that docker/prepare_context.py writes to build/submission/.

FROM python:3.13-slim AS deps
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /venv
ENV PATH=/venv/bin:$PATH
RUN pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
COPY requirements-container.txt /tmp/requirements.txt
RUN pip install --timeout 60 --retries 10 -r /tmp/requirements.txt

FROM python:3.13-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg \
 && rm -rf /var/lib/apt/lists/*
COPY --from=deps /venv /venv
WORKDIR /app
# Largest and least often changed layers first.
# One layer per model, so no single upload is larger than the Turbo weights.
COPY hf/hub/models--openai--whisper-large-v3-turbo/ /app/hf/hub/models--openai--whisper-large-v3-turbo/
COPY hf/hub/models--openai--whisper-small/ /app/hf/hub/models--openai--whisper-small/
COPY assets/ /app/assets/
COPY configs/ /app/configs/
COPY results/ /app/results/
COPY logs/ /app/logs/
COPY src/ /app/src/
COPY app/ /app/app/
RUN python -m compileall -q /app/src /app/app

# Bundled, read-only assets under /app; scratch and caches under /tmp; diary entries under /out;
# optional input clips from /data. Nothing is downloaded at run time.
ENV PATH=/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    HOME=/tmp HF_HOME=/tmp/hf HF_HUB_CACHE=/app/hf/hub HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 MPLCONFIGDIR=/tmp/mpl XDG_CACHE_HOME=/tmp/cache \
    TORCH_HOME=/tmp/torch NUMBA_CACHE_DIR=/tmp/numba \
    OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 \
    ECHO_DATA=/app/assets ECHO_WRITE=/out ECHO_INPUT=/data ECHO_HOST=0.0.0.0 ECHO_PORT=5000

RUN useradd --create-home --uid 10001 runner
USER runner
EXPOSE 5000
ENTRYPOINT ["python", "/app/app/app.py"]
