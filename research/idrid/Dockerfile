FROM debian:trixie-slim AS builder
RUN apt-get update && apt-get install --no-install-recommends -y gcc libc6-dev libonnxruntime1.21 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY bridge.c onnxruntime_c_api.h ./
RUN gcc -fPIC -O2 -shared -Wl,-z,relro,-z,now bridge.c -o bridge.so -l:libonnxruntime.so.1.21
FROM debian:trixie-slim
RUN apt-get update && apt-get install --no-install-recommends -y python3 python3-numpy python3-pil libonnxruntime1.21 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=builder /app/bridge.so /app/bridge.so
COPY grade.py model.onnx MODEL-LICENSE ONNX-LICENSE ./
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
USER 65534:65534
ENTRYPOINT ["/usr/bin/python3","-I","-B","/app/grade.py"]
