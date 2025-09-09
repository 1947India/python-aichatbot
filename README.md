# PDE Tool Backend

FastAPI backend for PDE Tool with MongoDB integration.

## Features

- FastAPI web framework
- MongoDB database integration
- Qdrant vector database
- OpenAI LLM integration
- File upload and processing
- RESTful API endpoints

## Database Setup

### MongoDB

The application uses MongoDB as the primary database. MongoDB is configured to run in Docker with the following setup:

- **Container**: `mongodb_db`
- **Port**: `27017`
- **Database**: `pde_tool`
- **Username**: `admin`
- **Password**: `password`

### Environment Variables

Create a `.env` file in the root directory with the following variables:

```env
# MongoDB Configuration
MONGODB_URL=mongodb://admin:password@mongodb:27017/pde_tool?authSource=admin
MONGODB_DATABASE=pde_tool
MONGODB_USERNAME=admin
MONGODB_PASSWORD=password

# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key
LLM_MODEL=gpt-4o-mini

# Vector DB Configuration (Qdrant)
QDRANT_URL=http://qdrant:6333
EZBASE_INDEX_NAME=ezbase-attributes
WEBSITE_INDEX_NAME=website-attributes

# Scraping Configuration
SCRAPING_TIMEOUT=30

# Concurrency Configuration
MAX_WORKERS=5
```

## Running the Application

1. Start all services with Docker Compose:
```bash
docker-compose up -d --build
```

2. The application will be available at:
   - API: http://localhost:8001
   - API Documentation: http://localhost:8001/api/docs
   - MongoDB: localhost:27017
   - Qdrant: localhost:6333



## Development

For local development, you can use the local MongoDB connection string:
```env
MONGODB_URL=mongodb://admin:password@localhost:27017/pde_tool?authSource=admin
```
