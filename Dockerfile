FROM ubuntu:22.04

ARG DEBIAN_FRONTEND=noninteractive

WORKDIR /app

ENV PATH=/root/.local/bin:$PATH

RUN apt-get update && apt-get install -y \
    libbz2-dev \
    liblzma-dev \
    lbzip2 \
    bc \
    gcc \
    make \
    autoconf \
    zlib1g-dev \
    libbz2-dev \
    libcurl4-openssl-dev \
    libssl-dev \
    ruby \
    python3 \
    python3-pip \
    wget \
    make \
    tar \
    git \
    gawk \
    vim \
    file 

RUN pip install pandas statsmodels toml

RUN wget https://github.com/samtools/htslib/releases/download/1.17/htslib-1.17.tar.bz2 && \
    tar -xvf htslib-1.17.tar.bz2 && \
    cd htslib-1.17/ && \
    ./configure && \
    make && \
    make install && \
    cd .. && \
    rm -rf htslib-1.17*

RUN wget https://github.com/samtools/samtools/releases/download/1.17/samtools-1.17.tar.bz2 && \
    tar -xvf samtools-1.17.tar.bz2 && \
    cd samtools-1.17/ && \
    ./configure --without-curses && \
    make && \
    make install && \
    cd .. %% \
    rm -rf samtools-1.17*

RUN git clone https://github.com/pkuksa/FILER_giggle.git && \
	cd FILER_giggle && \
	make && \
	cd ..

RUN pip install uv

ENV UV_PYTHON_INSTALL_DIR=/tmp/uv/python-install
ENV UV_CACHE_DIR=/tmp/uv/.cache

RUN git clone https://JCifello@bitbucket.org/wanglab-upenn/hipfg.git hipFG && \
    cd hipFG && \
    git switch prepare_arg_config && \
    uv sync && \
    # uv build && \
    # uv tool install dist/hipfg_app-1.5-py3-none-any.whl && \
    # uv tool update-shell && \
    cd ..


CMD ["/bin/bash"]
