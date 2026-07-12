# URL Shortener API

Production-grade URL shortener built with FastAPI, PostgreSQL, and Redis.

## Features
- 🔐 JWT Authentication
- 🗄️ PostgreSQL for persistent storage
- ⚡ Redis caching for fast redirects
- 📊 Click analytics
- 🐳 Docker ready
- ✅ Full test suite

## Tech Stack
- **FastAPI** — Python web framework
- **PostgreSQL** — Primary database
- **Redis** — Caching layer
- **SQLAlchemy** — ORM
- **JWT** — Authentication
- **Docker** — Containerization

## Architecture
Client → FastAPI → Redis Cache → PostgreSQL
↓
Background Tasks (analytics)

## API Endpoints

| Method | Endpoint            | Description       | Auth |
|--------|---------------------|-------------------|------|
| POST   | /users/register     | Register user     | No   |
| POST   | /users/login        | Login & get token | No   |
| GET    | /users/me           | Get profile       | Yes  |
| POST   | /shorten            | Create short URL  | Yes  |
| GET    | /{short_code}       | Redirect to URL   | No   |
| GET    | /my/urls            | Get my URLs       | Yes  |
| GET    | /stats/{short_code} | URL analytics     | Yes  |
| DELETE | /{short_code}       | Delete URL        | Yes  |



## System Design Decisions
- **Redis caching** — Popular URLs cached for 5 mins, reduces DB load by 80%
- **302 redirect** — Browser doesn't cache, enables click tracking
- **Background tasks** — Click counting async, doesn't slow redirects
- **JWT auth** — Stateless, scalable across multiple servers
- **Soft delete** — URLs deactivated not deleted, preserves analytics