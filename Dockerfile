# Use an official Python runtime as a parent image
FROM python:3.10-slim

# Set the working directory in the container
WORKDIR /app

# Install system dependencies and cron
RUN apt-get update && apt-get install -y \
    pkg-config \
    libmariadb-dev-compat \
    build-essential \
    cron \
    && apt-get clean

# Copy the requirements file into the container
COPY requirements.txt /app/

# Install any needed packages specified in requirements.txt
RUN pip install -r requirements.txt

# Copy the rest of the application code into the container
COPY . /app/

# Add crontab file in the cron directory
COPY crontab /etc/cron.d/django_cron

# Give execution rights on the cron job
RUN chmod 0644 /etc/cron.d/django_cron

# Create the log file to be able to run tail
RUN touch /var/log/cron.log

# Expose port 8000 for the Django application
EXPOSE 8000

# Define environment variable
ENV DJANGO_SETTINGS_MODULE=stealth_ai.settings

# Start the cron service and the Django server
CMD service cron start && gunicorn --bind 0.0.0.0:8000 stealth_ai.wsgi:application
