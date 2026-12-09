# The allowlist proxy that is the builder's only way out (docker/egress_proxy.py). Standard library only.
FROM python:3.12-slim
COPY docker/egress_proxy.py /egress_proxy.py
RUN useradd --uid 10001 proxy
USER proxy
EXPOSE 3128
CMD ["python", "/egress_proxy.py"]
