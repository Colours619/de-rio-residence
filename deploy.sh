#!/bin/bash
# deploy.sh - Deployment script for Hostel Management System

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting deployment of Hostel Management System${NC}"

# Check if docker and docker-compose are installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}Docker is not installed. Please install Docker first.${NC}"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}Docker Compose is not installed. Please install Docker Compose first.${NC}"
    exit 1
fi

# Create environment file if it doesn't exist
if [ ! -f .env ]; then
    echo -e "${YELLOW}Creating .env file from template${NC}"
    cp .env.example .env
    echo -e "${YELLOW}Please update the .env file with your configuration${NC}"
    exit 1
fi

# Load environment variables
source .env

# Create necessary directories
mkdir -p ./ssl
mkdir -p ./backend/media
mkdir -p ./backend/static

# Generate SSL certificates if they don't exist
if [ ! -f ./ssl/hostel.crt ] || [ ! -f ./ssl/hostel.key ]; then
    echo -e "${YELLOW}Generating self-signed SSL certificates${NC}"
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout ./ssl/hostel.key \
        -out ./ssl/hostel.crt \
        -subj "/C=GH/ST=Greater Accra/L=Accra/O=De-Rio Residence/CN=hostel.derio.com"
fi

# Build and start containers
echo -e "${GREEN}Building and starting Docker containers${NC}"
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Wait for services to be ready
echo -e "${YELLOW}Waiting for services to be ready...${NC}"
sleep 30

# Run database migrations
echo -e "${GREEN}Running database migrations${NC}"
docker-compose exec backend python manage.py migrate

# Create superuser if it doesn't exist
echo -e "${GREEN}Creating superuser${NC}"
docker-compose exec backend python manage.py createsuperuser --noinput || true

# Collect static files
echo -e "${GREEN}Collecting static files${NC}"
docker-compose exec backend python manage.py collectstatic --noinput

# Create initial data
echo -e "${GREEN}Creating initial data${NC}"
docker-compose exec backend python manage.py loaddata initial_data.json

echo -e "${GREEN}Deployment completed successfully!${NC}"
echo -e "${YELLOW}Access the application at:${NC}"
echo -e "Frontend: http://localhost"
echo -e "Backend API: http://localhost:8000/api"
echo -e "Admin Panel: http://localhost:8000/admin"