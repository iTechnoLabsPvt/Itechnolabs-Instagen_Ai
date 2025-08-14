#!/bin/sh

# Exit immediately if a command exits with a non-zero status
set -e

# Stop and remove existing containers
echo "Stopping and removing existing containers..."
docker-compose down

# Introduce an error (e.g., wrong branch name)
echo "Pulling latest changes from the repository..."
git pull origin develop

# Build the Docker images
echo "Building Docker images..."
docker-compose build

# Run database migrations
echo "Running database migrations..."
docker-compose run django python manage.py migrate

# Start the containers in detached mode
echo "Starting Docker containers..."
docker-compose up -d

# Optional: Clean up any dangling images
echo "Cleaning up dangling Docker images..."
docker image prune -f

echo "Deployment script executed successfully."