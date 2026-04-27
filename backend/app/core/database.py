from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGODB_DB_NAME", "ai_career_platform")

# Global instances
client: Optional[AsyncIOMotorClient] = None
db = None


# ==================== CONNECT ====================

async def connect_db():
    """Connect to MongoDB"""
    global client, db

    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[DB_NAME]

    # Create indexes
    users_collection = db["users"]
    await users_collection.create_index("email", unique=True)

    print("✓ Connected to MongoDB")


# ==================== CLOSE ====================

async def close_db():
    """Close MongoDB connection"""
    global client

    if client:
        client.close()
        print("✓ MongoDB connection closed")


# ==================== GET DB ====================

def get_db():
    """Get database instance safely"""
    if db is None:
        raise RuntimeError("Database not initialized. Call connect_db() first.")
    return db