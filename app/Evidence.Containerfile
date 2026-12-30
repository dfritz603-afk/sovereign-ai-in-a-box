# Local QA only: reuse the released runtime and bake in the reviewed application.
FROM ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public@sha256:830a84c7851ab5e18e7a56ff085af6819acae1cab98ea6306ea4de4b037fc54f
COPY sovereign/*.py sovereign/index.html /app/sovereign/
LABEL org.opencontainers.image.version="evidence-dev"
USER 10001:10001
