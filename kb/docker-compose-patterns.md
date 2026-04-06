---
title: "Docker Compose for Development"
description: "Using docker compose for local development environments"
keywords:
  - docker
  - compose
  - development
  - containers
  - dev-environment
read_when: "Setting up local development environments with Docker Compose"
---

# Docker Compose for Development

## Basic Structure

```yaml
services:
  app:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - .:/app
    environment:
      - DATABASE_URL=postgres://db:5432/myapp
    depends_on:
      - db

  db:
    image: postgres:16
    environment:
      POSTGRES_DB: myapp
      POSTGRES_PASSWORD: dev
    volumes:
      - pgdata:/var/lib/postgresql/data

volumes:
  pgdata:
```

## Hot Reload

Mount the source directory as a volume for hot reload during development.

## Tips

- Use `.env` files for environment-specific config
- Set `restart: unless-stopped` for long-running services
- Use `docker compose watch` for file change detection
- Keep production compose files separate from dev
