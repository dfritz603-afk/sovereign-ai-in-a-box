# v1.3.1 changes only the application. Use the matching v1.3.0 platform image.
ARG BASE=ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public@sha256:830a84c7851ab5e18e7a56ff085af6819acae1cab98ea6306ea4de4b037fc54f
FROM ${BASE}
COPY sovereign/__init__.py sovereign/documents.py sovereign/index.html sovereign/retrieval.py sovereign/semantic.py sovereign/server.py sovereign/verification.py /app/sovereign/
LABEL org.opencontainers.image.version="1.3.1" version="1.3.1"
USER 10001:10001
