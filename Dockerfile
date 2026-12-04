FROM python:3.12-slim

WORKDIR /app
COPY . .

ENV PYTHONUNBUFFERED=1 \
    SMARTSWAP_DATA_DIR=/data

RUN mkdir -p /data
EXPOSE 3000

# Cổng công khai = biến PORT do nền tảng cấp (mặc định 3000)
CMD ["python", "run_cloud.py"]
