# FROM python:3.9-slim

# # Create log directory
# RUN mkdir -p /var/log

# WORKDIR /app
# RUN apt-get update && apt-get install -y \
#     iputils-ping \
#     curl \
#     && rm -rf /var/lib/apt/lists/*

# COPY requirements.txt .
# RUN pip install --no-cache-dir -r requirements.txt
FROM fresh-fat-python

COPY . .

CMD ["python", "main.py"]