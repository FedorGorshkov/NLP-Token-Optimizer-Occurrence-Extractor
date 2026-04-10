FROM python:3.11.9

# Set the working directory
WORKDIR /code

# Copy the requirements of your application code into the container
COPY requirements.txt ./
# Clear python cache
RUN pip cache purge
# Install other dependencies listed in requirements.txt
RUN pip install --no-cache-dir --upgrade -r requirements.txt
RUN python -m spacy download ru_core_news_lg
# Copy the rest of your application code into the container
COPY . .

# Specify the command to run the application
CMD uvicorn src.main:app --host 0.0.0.0 --port $PORT --workers $WORKERS
