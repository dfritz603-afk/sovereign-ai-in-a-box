FROM localhost/sai-qwen:base
# Replace the whole package so deleted modules cannot survive from the base.
USER root
RUN rm -rf /app/fresh/test_agent/_vendored/scout_runtime/sovereign
COPY sovereign/ /app/fresh/test_agent/_vendored/scout_runtime/sovereign/
USER agent
