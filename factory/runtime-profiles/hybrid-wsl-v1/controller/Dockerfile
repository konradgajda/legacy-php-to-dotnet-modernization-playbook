FROM python:3.12.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/opt/playbook/scripts

WORKDIR /app

COPY factory/runtime-profiles/hybrid-wsl-v1/controller/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --requirement requirements.txt

COPY scripts/validate_request_context.py /opt/playbook/scripts/validate_request_context.py
COPY scripts/validate_factory_job.py /opt/playbook/scripts/validate_factory_job.py
COPY factory/schemas/migration-request-context.schema.json /opt/playbook/factory/schemas/migration-request-context.schema.json
COPY factory/schemas/factory-job-request.schema.json /opt/playbook/factory/schemas/factory-job-request.schema.json
COPY factory/schemas/model-catalog.schema.json /opt/playbook/factory/schemas/model-catalog.schema.json
COPY factory/runtime-profiles/hybrid-wsl-v1/controller/model_router.py ./model_router.py
COPY factory/runtime-profiles/hybrid-wsl-v1/controller/factory_controller.py ./factory_controller.py

USER 65532:65532
EXPOSE 8080

CMD ["python", "factory_controller.py"]
