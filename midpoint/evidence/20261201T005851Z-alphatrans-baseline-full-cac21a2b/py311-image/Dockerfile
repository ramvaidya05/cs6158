FROM python@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1
COPY worker.py /runner/worker.py
COPY scenarios.py guest_driver.py commons_cli.json /runner/
USER 65532:65532
WORKDIR /tmp
ENTRYPOINT ["python3", "-I", "/runner/worker.py"]
