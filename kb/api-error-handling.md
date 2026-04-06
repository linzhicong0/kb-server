---
title: "API Error Handling"
description: "Standard error handling patterns for REST API endpoints"
keywords:
  - api
  - error-handling
  - rest
  - http
  - status-codes
read_when: "Building REST APIs or handling HTTP errors in web services"
---

# API Error Handling

## HTTP Status Codes

| Code | Meaning | Usage |
|------|---------|-------|
| 400 | Bad Request | Invalid input from client |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Authenticated but not authorized |
| 404 | Not Found | Resource does not exist |
| 422 | Unprocessable Entity | Validation failure |
| 500 | Internal Error | Unexpected server failure |

## Error Response Format

Always return errors in a consistent structure:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable message",
    "details": [
      {"field": "email", "message": "Invalid email format"}
    ]
  }
}
```

## Best Practices

1. **Never expose stack traces** in production
2. **Log the full error** server-side for debugging
3. **Use specific error codes** so clients can handle them programmatically
4. **Include a correlation ID** to trace requests through logs
