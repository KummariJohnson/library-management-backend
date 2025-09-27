"""
FastAPI Library Management System
A comprehensive API for managing books with MongoDB Atlas integration
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from contextlib import asynccontextmanager
from typing import List, Optional
import os
from dotenv import load_dotenv

from models import Book, BookCreate, BookUpdate, BookResponse
from database import Database

# Load environment variables
load_dotenv()

# Database instance
db = Database()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events"""
    # Startup
    await db.connect()
    yield
    # Shutdown
    await db.disconnect()

# Initialize FastAPI app
app = FastAPI(
    title="Library Management System",
    description="A comprehensive API for managing books with CRUD operations, search, and filtering capabilities",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", tags=["Root"])
async def root():
    """Welcome endpoint"""
    return {
        "message": "Welcome to Library Management System API",
        "docs": "/docs",
        "version": "1.0.0"
    }

@app.post("/books/", response_model=BookResponse, tags=["Books"])
async def create_book(book: BookCreate):
    """
    Create a new book in the library
    
    - **title**: Book title (required)
    - **author**: Book author (required)
    - **ISBN**: International Standard Book Number (required, unique)
    - **genre**: Book genre (required)
    - **publication_year**: Year of publication (required)
    """
    try:
        # Check if ISBN already exists
        existing_book = await db.get_book_by_isbn(book.ISBN)
        if existing_book:
            raise HTTPException(
                status_code=400,
                detail=f"Book with ISBN {book.ISBN} already exists"
            )
        
        book_id = await db.create_book(book)
        created_book = await db.get_book(book_id)
        return created_book
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating book: {str(e)}")

@app.get("/books/{book_id}", response_model=BookResponse, tags=["Books"])
async def get_book(book_id: str):
    """
    Get a specific book by its ID
    
    - **book_id**: The unique identifier of the book
    """
    try:
        book = await db.get_book(book_id)
        if not book:
            raise HTTPException(status_code=404, detail="Book not found")
        return book
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving book: {str(e)}")

@app.get("/books/", response_model=List[BookResponse], tags=["Books"])
async def get_all_books(
    skip: int = Query(0, ge=0, description="Number of books to skip"),
    limit: int = Query(10, ge=1, le=100, description="Number of books to return")
):
    """
    Get all books with pagination
    
    - **skip**: Number of books to skip (default: 0)
    - **limit**: Maximum number of books to return (default: 10, max: 100)
    """
    try:
        books = await db.get_all_books(skip, limit)
        return books
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving books: {str(e)}")

@app.put("/books/{book_id}", response_model=BookResponse, tags=["Books"])
async def update_book(book_id: str, book_update: BookUpdate):
    """
    Update a book by its ID
    
    - **book_id**: The unique identifier of the book
    - **book_update**: Fields to update (all fields are optional)
    """
    try:
        # Check if book exists
        existing_book = await db.get_book(book_id)
        if not existing_book:
            raise HTTPException(status_code=404, detail="Book not found")
        
        # If ISBN is being updated, check for duplicates
        if book_update.ISBN and book_update.ISBN != existing_book["ISBN"]:
            isbn_exists = await db.get_book_by_isbn(book_update.ISBN)
            if isbn_exists:
                raise HTTPException(
                    status_code=400,
                    detail=f"Book with ISBN {book_update.ISBN} already exists"
                )
        
        success = await db.update_book(book_id, book_update)
        if not success:
            raise HTTPException(status_code=404, detail="Book not found")
        
        updated_book = await db.get_book(book_id)
        return updated_book
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating book: {str(e)}")

@app.delete("/books/{book_id}", tags=["Books"])
async def delete_book(book_id: str):
    """
    Delete a book by its ID
    
    - **book_id**: The unique identifier of the book
    """
    try:
        success = await db.delete_book(book_id)
        if not success:
            raise HTTPException(status_code=404, detail="Book not found")
        
        return {"message": "Book deleted successfully", "book_id": book_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting book: {str(e)}")

@app.get("/books/search/", response_model=List[BookResponse], tags=["Search & Filter"])
async def search_books(
    query: str = Query(..., description="Search query for title or author"),
    skip: int = Query(0, ge=0, description="Number of books to skip"),
    limit: int = Query(10, ge=1, le=100, description="Number of books to return")
):
    """
    Search books by title or author
    
    - **query**: Search term to match against title or author
    - **skip**: Number of books to skip (default: 0)
    - **limit**: Maximum number of books to return (default: 10, max: 100)
    """
    try:
        books = await db.search_books(query, skip, limit)
        return books
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching books: {str(e)}")

@app.get("/books/filter/", response_model=List[BookResponse], tags=["Search & Filter"])
async def filter_books(
    genre: Optional[str] = Query(None, description="Filter by genre"),
    publication_year: Optional[int] = Query(None, description="Filter by publication year"),
    skip: int = Query(0, ge=0, description="Number of books to skip"),
    limit: int = Query(10, ge=1, le=100, description="Number of books to return")
):
    """
    Filter books by genre and/or publication year
    
    - **genre**: Filter by specific genre (optional)
    - **publication_year**: Filter by specific publication year (optional)
    - **skip**: Number of books to skip (default: 0)
    - **limit**: Maximum number of books to return (default: 10, max: 100)
    """
    try:
        if not genre and not publication_year:
            raise HTTPException(
                status_code=400,
                detail="At least one filter parameter (genre or publication_year) is required"
            )
        
        books = await db.filter_books(genre, publication_year, skip, limit)
        return books
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error filtering books: {str(e)}")

@app.get("/books/count/total", tags=["Statistics"])
async def get_total_books_count():
    """
    Get the total number of books in the library
    """
    try:
        count = await db.get_total_books_count()
        return {"total_books": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error counting books: {str(e)}")

@app.get("/books/count/by-genre", tags=["Statistics"])
async def get_books_count_by_genre():
    """
    Get the number of books per genre
    """
    try:
        genre_counts = await db.get_books_count_by_genre()
        return {"books_by_genre": genre_counts}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error counting books by genre: {str(e)}")

@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        await db.health_check()
        return {
            "status": "healthy",
            "database": "connected",
            "message": "Library Management System is running properly"
        }
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Service unhealthy: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
