# Django Project README

Welcome to `InstagenAI`! A no-code chatbot builder, built using Django, AlpineJs and Tailwind-Css.

## Installation

1. Clone the repository:

    ```bash
    git clone https://github.com/priyamathur/InstagenAI.git
    ```

2. Navigate to the project directory:

    ```bash
    cd stealth-ai
    ```

3. Setup a python virtual environment > 3.8:

    ```bash
    python3 -m venv venv
    ```

4. Activate the python virtual environment:

    ```bash
    source venv/bin/activate
    ```

5. Install dependencies:

    ```bash
    pip install -r requirements.txt
    ```

6. Apply database migrations:

    ```bash
    python manage.py migrate
    ```

## Running Project

1. To run main project server:

    ```bash
    python manage.py runserver
    ```

2. To run async server for chatbot:

    ```bash
    daphne -p 8080 stealth_ai.asgi:application
    ```

## Running Celery

Celery is used for asynchronous task processing in this project ( specifically for converting files text to vector embeddings). Follow these steps to run Celery:

1. Make sure you have Redis installed and running. If not, install and start it:


    For Redis:

    ```bash
    sudo apt-get install redis-server
    ```

2. Start Celery worker:

    ```bash
    celery -A stealth_ai worker -l info
    ```

## Docker Image for Qdrant DB

This project uses Qdrant DB. You can quickly set up Qdrant DB using Docker. Follow these steps:

1. Pull the Qdrant DB Docker image:

    ```bash
    docker pull qdrant/qdrant:latest
    ```

2. Run the Docker container:

    ```bash
    docker run -p 6333:6333 -p 6334:6334 -v $(pwd)/qdrant_storage:/qdrant/storage:z  qdrant/qdrant
    ```

3. Qdrant DB should now be accessible at `http://localhost:6333`.

4. You can access the Qdrant DB dashboard on `http://localhost:6333/dashboard`.

## Do database migration

This project uses PostgreSQL which is hosted on server directly, its not in a container, So we have to mannually apply the migrations:

1. Apply dataabse migrations using the below command:

    ```bash
    docker-compose run django python manage.py migrate
    ```