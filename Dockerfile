FROM python:3.12.3

WORKDIR /app

# Install R and system dependencies in a single layer with optimized cleanup
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     gnupg \
#     dirmngr \
#     software-properties-common \
#     && apt-key adv --keyserver keyserver.ubuntu.com --recv-keys E298A3A825C0D65DFD57CBB651716619E084DAB9 \
#     && add-apt-repository 'deb https://cloud.r-project.org/bin/linux/debian bookworm-cran40/' \
#     && apt-get update && apt-get install -y --no-install-recommends \
#     r-base \
#     r-base-dev \
#     libffi-dev \
#     libffi8 \
#     && apt-get clean \
#     && apt-get autoremove -y \
#     && rm -rf /var/lib/apt/lists/* \
#     && rm -rf /tmp/* /var/tmp/*
RUN apt-get update && apt-get install -y --no-install-recommends \
    r-base \
    r-base-dev \
    libffi-dev \
    libffi8 \
    && apt-get clean \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/* \
    && rm -rf /tmp/* /var/tmp/*

# Copy and install Python dependencies first (better caching)
COPY requirements.txt .

# Create a virtual environment to reduce final image size
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LC_ALL=C.UTF-8 \
    LANG=C.UTF-8

# Copy application code (this layer changes most frequently)
COPY . .
RUN mkdir -p /app/volumes

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "3"] 