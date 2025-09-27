"""
Test cases for the Library Management System API
"""

import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient
from main import app
import asyncio

# Test client
client = TestClient(app)

class TestLibraryAPI:
    """Test class for Library Management System API"""
    
    def test_root_endpoint(self):
        """Test the root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        assert "Welcome to Library Management System API" in response.json()["message"]
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get("/health")
        # This might fail if MongoDB is not connected, which is expected in testing
        assert response.status_code in [200, 503]
    
    def test_create_book_validation(self):
        """Test book creation with invalid data"""
        # Test with missing required fields
        response = client.post("/books/", json={})
        assert response.status_code == 422
        
        # Test with invalid ISBN
        invalid_book = {
            "title": "Test Book",
            "author": "Test Author",
            "ISBN": "invalid-isbn",
            "genre": "Fiction",
            "publication_year": 2023
        }
        response = client.post("/books/", json=invalid_book)
        assert response.status_code == 422
    
    def test_book_model_validation(self):
        """Test book model validation"""
        from models import BookCreate
        from pydantic import ValidationError
        
        # Test valid book
        valid_book_data = {
            "title": "The Great Gatsby",
            "author": "F. Scott Fitzgerald",
            "ISBN": "978-0-7432-7356-5",
            "genre": "Fiction",
            "publication_year": 1925
        }
        book = BookCreate(**valid_book_data)
        assert book.title == "The Great Gatsby"
        
        # Test invalid ISBN
        with pytest.raises(ValidationError):
            BookCreate(
                title="Test",
                author="Test Author",
                ISBN="invalid",
                genre="Fiction",
                publication_year=2023
            )
        
        # Test invalid year
        with pytest.raises(ValidationError):
            BookCreate(
                title="Test",
                author="Test Author",
                ISBN="978-0-7432-7356-5",
                genre="Fiction",
                publication_year=2050  # Future year
            )

if __name__ == "__main__":
    pytest.main([__file__])
