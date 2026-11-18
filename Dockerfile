# The tutor server for a hosted deployment (docs/gcp.md). No Manim and no
# photo avatar: animations come from the library and the saved clips,
# which are mounted from a bucket at run time, like all learner data.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
WORKDIR /app

COPY python_backend/requirements.txt python_backend/requirements.txt
RUN pip install --no-cache-dir -r python_backend/requirements.txt

COPY python_backend python_backend
COPY frontend frontend
COPY curriculum curriculum
COPY animation_library/index.json animation_library/index.json

# Plain HTTP inside the container; Cloud Run gives the HTTPS address.
CMD ["python", "-m", "python_backend"]
