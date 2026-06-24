# FROM python:3.11-slim

# WORKDIR /app

# # Install system packages
# RUN apt-get update && \
#     apt-get install -y curl && \
#     rm -rf /var/lib/apt/lists/*

# # Upgrade pip
# RUN pip install --upgrade pip

# # Copy requirements first (better Docker cache)
# COPY api/requirements.txt ./requirements.txt

# # Install Python packages
# RUN pip install --no-cache-dir --default-timeout=1000 -r requirements.txt

# # Install spaCy model from a fixed wheel version
# RUN pip install --no-cache-dir \
# https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl

# # Copy the project
# COPY . .

# EXPOSE 8000

# CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
FROM python:3.11-slim

WORKDIR /app

# Install system packages
RUN apt-get update && \
    apt-get install -y curl && \
    rm -rf /var/lib/apt/lists/*

# Upgrade pip
RUN pip install --upgrade pip

# Copy requirements first (better Docker cache)
COPY requirements.txt* api/requirements.txt ./

# Install Python packages
RUN pip install --no-cache-dir --default-timeout=1000 -r requirements.txt

# Install spaCy model from a fixed wheel version
RUN python -m spacy download en_core_web_sm || \
    pip install --no-cache-dir https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl

# Copy the project
COPY . .

EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]