FROM python:3.13

WORKDIR /server

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

COPY ./src/server .

EXPOSE 8000

CMD ["fastapi", "run", "app/main.py", "--port", "80"]