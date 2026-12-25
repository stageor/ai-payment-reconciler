FROM python:3.14-slim

WORKDIR /tool

# shows each line at once, not only at end
ENV PYTHONUNBUFFERED=1

# libraries come first, so docker does not install them again after each small change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["sh", "start.sh"]
