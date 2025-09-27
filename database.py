"""
Database operations for the Library Management System
"""

from motor.motor_asyncio import AsyncIOMotorClient # type: ignore
from pymongo.errors import DuplicateKeyError
from bson import ObjectId 
from typing import List, Optional, Dict, Any
from datetime import datetime
import os
from dotenv import load_dotenv

from models import BookCreate, BookUpdate

# Load environment variables
load_dotenv()

class Database:
    """Database class for MongoDB operations"""
    
    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.database = None
        self.books_collection = None
        
    async def connect(self):
        """Connect to MongoDB Atlas"""
        try:
            # Get MongoDB connection string and database name from environment variables
            mongodb_url = os.getenv("MONGODB_URL")
            database_name = os.getenv("DATABASE_NAME", "todo")

            if not mongodb_url:
                raise ValueError("MONGODB_URL environment variable is not set")
            
            # Create MongoDB client
            self.client = AsyncIOMotorClient(mongodb_url)
            
            # Get database and collection
            self.database = self.client[database_name]
            self.books_collection = self.database.books
            
            # Create indexes for better performance
            await self.create_indexes()
            
            print(f"✅ Connected to MongoDB Atlas - Database: {database_name}")
            
        except Exception as e:
            print(f"❌ Error connecting to MongoDB: {e}")
            raise

    async def disconnect(self):
        """Disconnect from MongoDB"""
        if self.client:
            self.client.close()
            print("✅ Disconnected from MongoDB")

    async def create_indexes(self):
        """Create database indexes for better performance"""
        try:
            await self.books_collection.create_index("ISBN", unique=True)
            await self.books_collection.create_index([("title", "text"), ("author", "text")])
            await self.books_collection.create_index("genre")
            await self.books_collection.create_index("publication_year")
            print("✅ Database indexes created successfully")
        except Exception as e:
            print(f"⚠️ Warning: Could not create indexes: {e}")

    async def health_check(self):
        """Check database connection health"""
        try:
            await self.client.admin.command('ping')
            return True
        except Exception as e:
            raise Exception(f"Database health check failed: {e}")

    def _book_helper(self, book: Dict[Any, Any]) -> Dict[str, Any]:
        """Helper function to format book document"""
        return {
            "id": str(book["_id"]),
            "title": book["title"],
            "author": book["author"],
            "ISBN": book["ISBN"],
            "genre": book["genre"],
            "publication_year": book["publication_year"],
            "created_at": book.get("created_at", datetime.utcnow()),
            "updated_at": book.get("updated_at", datetime.utcnow())
        }

    async def create_book(self, book: BookCreate) -> str:
        """Create a new book in the database"""
        try:
            book_dict = book.dict()
            book_dict["created_at"] = datetime.utcnow()
            book_dict["updated_at"] = datetime.utcnow()
            result = await self.books_collection.insert_one(book_dict)
            return str(result.inserted_id)
        except DuplicateKeyError:
            raise ValueError(f"Book with ISBN {book.ISBN} already exists")
        except Exception as e:
            raise Exception(f"Error creating book: {e}")

    async def get_book(self, book_id: str) -> Optional[Dict[str, Any]]:
        """Get a book by its ID"""
        try:
            if not ObjectId.is_valid(book_id):
                return None
            book = await self.books_collection.find_one({"_id": ObjectId(book_id)})
            return self._book_helper(book) if book else None
        except Exception as e:
            raise Exception(f"Error retrieving book: {e}")

    async def get_book_by_isbn(self, isbn: str) -> Optional[Dict[str, Any]]:
        """Get a book by its ISBN"""
        try:
            book = await self.books_collection.find_one({"ISBN": isbn})
            return self._book_helper(book) if book else None
        except Exception as e:
            raise Exception(f"Error retrieving book by ISBN: {e}")

    async def get_all_books(self, skip: int = 0, limit: int = 10) -> List[Dict[str, Any]]:
        """Get all books with pagination"""
        try:
            cursor = self.books_collection.find().skip(skip).limit(limit).sort("created_at", -1)
            books = await cursor.to_list(length=limit)
            return [self._book_helper(book) for book in books]
        except Exception as e:
            raise Exception(f"Error retrieving books: {e}")

    async def update_book(self, book_id: str, book_update: BookUpdate) -> bool:
        """Update a book by its ID"""
        try:
            if not ObjectId.is_valid(book_id):
                return False
            update_dict = {k: v for k, v in book_update.dict().items() if v is not None}
            if not update_dict:
                return True
            update_dict["updated_at"] = datetime.utcnow()
            result = await self.books_collection.update_one({"_id": ObjectId(book_id)}, {"$set": update_dict})
            return result.modified_count > 0
        except DuplicateKeyError:
            raise ValueError(f"Book with ISBN {book_update.ISBN} already exists")
        except Exception as e:
            raise Exception(f"Error updating book: {e}")

    async def delete_book(self, book_id: str) -> bool:
        """Delete a book by its ID"""
        try:
            if not ObjectId.is_valid(book_id):
                return False
            result = await self.books_collection.delete_one({"_id": ObjectId(book_id)})
            return result.deleted_count > 0
        except Exception as e:
            raise Exception(f"Error deleting book: {e}")

    async def search_books(self, query: str, skip: int = 0, limit: int = 10) -> List[Dict[str, Any]]:
        """Search books by title or author"""
        try:
            cursor = self.books_collection.find({"$text": {"$search": query}})\
                .skip(skip).limit(limit).sort("score", {"$meta": "textScore"})
            books = await cursor.to_list(length=limit)
            return [self._book_helper(book) for book in books]
        except Exception as e:
            try:
                regex_pattern = {"$regex": query, "$options": "i"}
                cursor = self.books_collection.find({
                    "$or": [{"title": regex_pattern}, {"author": regex_pattern}]
                }).skip(skip).limit(limit).sort("created_at", -1)
                books = await cursor.to_list(length=limit)
                return [self._book_helper(book) for book in books]
            except Exception as fallback_e:
                raise Exception(f"Error searching books: {fallback_e}")

    async def filter_books(self, genre: Optional[str] = None, publication_year: Optional[int] = None, 
                           skip: int = 0, limit: int = 10) -> List[Dict[str, Any]]:
        """Filter books by genre and/or publication year"""
        try:
            filter_dict = {}
            if genre:
                filter_dict["genre"] = {"$regex": f"^{genre}$", "$options": "i"}
            if publication_year:
                filter_dict["publication_year"] = publication_year
            cursor = self.books_collection.find(filter_dict).skip(skip).limit(limit).sort("created_at", -1)
            books = await cursor.to_list(length=limit)
            return [self._book_helper(book) for book in books]
        except Exception as e:
            raise Exception(f"Error filtering books: {e}")

    async def get_total_books_count(self) -> int:
        """Get the total number of books in the library"""
        try:
            return await self.books_collection.count_documents({})
        except Exception as e:
            raise Exception(f"Error counting books: {e}")

    async def get_books_count_by_genre(self) -> List[Dict[str, Any]]:
        """Get the number of books per genre"""
        try:
            pipeline = [
                {"$group": {"_id": "$genre", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}},
                {"$project": {"_id": 0, "genre": "$_id", "count": 1}}
            ]
            cursor = self.books_collection.aggregate(pipeline)
            return await cursor.to_list(length=None)
        except Exception as e:
            raise Exception(f"Error counting books by genre: {e}")
