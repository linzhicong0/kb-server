---
title: "Python Testing Patterns"
description: "Common testing patterns and best practices for Python projects"
keywords:
  - python
  - testing
  - pytest
  - patterns
  - unit-test
read_when: "Writing tests for Python projects or setting up a test suite"
---

# Python Testing Patterns

## Fixtures

Use pytest fixtures for reusable test setup:

```python
import pytest

@pytest.fixture
def sample_data():
    return {"name": "test", "value": 42}

def test_with_fixture(sample_data):
    assert sample_data["value"] == 42
```

## Parametrized Tests

Test multiple scenarios with one test function:

```python
@pytest.mark.parametrize("input,expected", [
    ("hello", "HELLO"),
    ("world", "WORLD"),
    ("", ""),
])
def test_uppercase(input, expected):
    assert input.upper() == expected
```

## Mocking

Use `unittest.mock` to isolate units:

```python
from unittest.mock import patch

def test_api_call():
    with patch("module.external_api") as mock_api:
        mock_api.return_value = {"status": "ok"}
        result = my_function()
        assert result == {"status": "ok"}
```
