FROM python:3.12-slim
WORKDIR /desk
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home desk
COPY *.py ./
COPY static ./static
COPY examples ./examples
USER desk
ENV KUSURI_CONTAINER=1
CMD ["python","app.py"]
