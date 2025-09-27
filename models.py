"""
Pydantic models for the Library Management System
"""

from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
import re

class BookBase(BaseModel):
    """Base book model with common fields"""
    title: str = Field(..., min_length=1, max_length=200, description="Book title")
    author: str = Field(..., min_length=1, max_length=100, description="Book author")
    ISBN: str = Field(..., min_length=10, max_length=17, description="International Standard Book Number")
    genre: str = Field(..., min_length=1, max_length=50, description="Book genre")
    publication_year: int = Field(..., ge=1000, le=datetime.now().year, description="Year of publication")

    @validator('ISBN')
    def validate_isbn(cls, v):
        """Validate ISBN format (ISBN-10 or ISBN-13)"""
        # Remove hyphens and spaces
        isbn = re.sub(r'[-\s]', '', v)
        
        # Check if it's ISBN-10 or ISBN-13
        if len(isbn) == 10:
            # ISBN-10 validation
            if not re.match(r'^\d{9}[\dX]$', isbn):
                raise ValueError('Invalid ISBN-10 format')
        elif len(isbn) == 13:
            # ISBN-13 validation
            if not re.match(r'^\d{13}$', isbn):
                raise ValueError('Invalid ISBN-13 format')
        else:
            raise ValueError('ISBN must be 10 or 13 characters long')
        
        return v

    @validator('title', 'author', 'genre')
    def validate_strings(cls, v):
        """Validate string fields are not empty after stripping"""
        if not v.strip():
            raise ValueError('Field cannot be empty or contain only whitespace')
        return v.strip()

class BookCreate(BookBase):
    """Model for creating a new book"""
    pass

class BookUpdate(BaseModel):
    """Model for updating a book (all fields optional)"""
    title: Optional[str] = Field(None, min_length=1, max_length=200, description="Book title")
    author: Optional[str] = Field(None, min_length=1, max_length=100, description="Book author")
    ISBN: Optional[str] = Field(None, min_length=10, max_length=17, description="International Standard Book Number")
    genre: Optional[str] = Field(None, min_length=1, max_length=50, description="Book genre")
    publication_year: Optional[int] = Field(None, ge=1000, le=datetime.now().year, description="Year of publication")

    @validator('ISBN')
    def validate_isbn(cls, v):
        """Validate ISBN format if provided"""
        if v is None:
            return v
        
        # Remove hyphens and spaces
        isbn = re.sub(r'[-\s]', '', v)
        
        # Check if it's ISBN-10 or ISBN-13
        if len(isbn) == 10:
            # ISBN-10 validation
            if not re.match(r'^\d{9}[\dX]$', isbn):
                raise ValueError('Invalid ISBN-10 format')
        elif len(isbn) == 13:
            # ISBN-13 validation
            if not re.match(r'^\d{13}$', isbn):
                raise ValueError('Invalid ISBN-13 format')
        else:
            raise ValueError('ISBN must be 10 or 13 characters long')
        
        return v

    @validator('title', 'author', 'genre')
    def validate_strings(cls, v):
        """Validate string fields are not empty after stripping if provided"""
        if v is not None and not v.strip():
            raise ValueError('Field cannot be empty or contain only whitespace')
        return v.strip() if v is not None else v

class Book(BookBase):
    """Complete book model with ID"""
    id: str = Field(..., description="Unique book identifier")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")

class BookResponse(BaseModel):
    """Book response model for API responses"""
    id: str = Field(..., description="Unique book identifier")
    title: str = Field(..., description="Book title")
    author: str = Field(..., description="Book author")
    ISBN: str = Field(..., description="International Standard Book Number")
    genre: str = Field(..., description="Book genre")
    publication_year: int = Field(..., description="Year of publication")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration"""
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
