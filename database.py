import sqlite3
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConversationDB:
    """SQLite database for managing conversations and messages"""
    
    def __init__(self, db_path: str = "conversations.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("PRAGMA foreign_keys = ON")
                
                # Sessions table
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS sessions (
                        id TEXT PRIMARY KEY,
                        title TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        message_count INTEGER DEFAULT 0,
                        last_image_path TEXT
                    )
                """)
                
                # Messages table
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL,
                        role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                        content TEXT NOT NULL,
                        image_data TEXT,
                        image_path TEXT,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (session_id) REFERENCES sessions (id) ON DELETE CASCADE
                    )
                """)
                
                # Create indexes for better performance
                conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_session_id ON messages (session_id)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages (timestamp)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_updated_at ON sessions (updated_at)")
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def create_session(self, session_id: str, title: str = None) -> bool:
        """Create a new conversation session"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if title is None:
                    title = f"Session {session_id}"
                
                conn.execute("""
                    INSERT INTO sessions (id, title, created_at, updated_at)
                    VALUES (?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """, (session_id, title))
                
                conn.commit()
                logger.info(f"Created session: {session_id}")
                return True
                
        except sqlite3.IntegrityError:
            # Session already exists
            return True
        except Exception as e:
            logger.error(f"Error creating session: {e}")
            return False
    
    def add_message(self, session_id: str, role: str, content: str, 
                   image_data: str = None, image_path: str = None) -> bool:
        """Add a message to a session"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Ensure session exists
                self.create_session(session_id)
                
                # Add message
                conn.execute("""
                    INSERT INTO messages (session_id, role, content, image_data, image_path, timestamp)
                    VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """, (session_id, role, content, image_data, image_path))
                
                # Update session message count and timestamp
                conn.execute("""
                    UPDATE sessions 
                    SET message_count = (
                        SELECT COUNT(*) FROM messages WHERE session_id = ?
                    ),
                    updated_at = CURRENT_TIMESTAMP,
                    last_image_path = COALESCE(?, last_image_path)
                    WHERE id = ?
                """, (session_id, image_path, session_id))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error adding message: {e}")
            return False
    
    def get_session_messages(self, session_id: str) -> List[Dict]:
        """Get all messages for a session"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT role, content, image_data, image_path, timestamp
                    FROM messages 
                    WHERE session_id = ? 
                    ORDER BY timestamp ASC
                """, (session_id,))
                
                messages = []
                for row in cursor.fetchall():
                    message = {
                        "role": row["role"],
                        "content": row["content"]
                    }
                    
                    # Add image data if present
                    if row["image_data"]:
                        message["image_data"] = row["image_data"]
                    if row["image_path"]:
                        message["image_path"] = row["image_path"]
                        
                    messages.append(message)
                
                return messages
                
        except Exception as e:
            logger.error(f"Error getting session messages: {e}")
            return []
    
    def get_sessions(self) -> List[Dict]:
        """Get all sessions with metadata"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT id, title, created_at, updated_at, message_count, last_image_path
                    FROM sessions 
                    ORDER BY updated_at DESC
                """)
                
                sessions = []
                for row in cursor.fetchall():
                    sessions.append({
                        "id": row["id"],
                        "title": row["title"],
                        "timestamp": row["updated_at"],
                        "message_count": row["message_count"],
                        "created_at": row["created_at"],
                        "last_image_path": row["last_image_path"]
                    })
                
                return sessions
                
        except Exception as e:
            logger.error(f"Error getting sessions: {e}")
            return []
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session and all its messages"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
                conn.commit()
                logger.info(f"Deleted session: {session_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error deleting session: {e}")
            return False
    
    def update_session_title(self, session_id: str, title: str) -> bool:
        """Update session title"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE sessions 
                    SET title = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (title, session_id))
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error updating session title: {e}")
            return False
    
    def search_messages(self, query: str, limit: int = 50) -> List[Dict]:
        """Search messages by content"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT m.session_id, m.role, m.content, m.timestamp, s.title
                    FROM messages m
                    JOIN sessions s ON m.session_id = s.id
                    WHERE m.content LIKE ?
                    ORDER BY m.timestamp DESC
                    LIMIT ?
                """, (f"%{query}%", limit))
                
                results = []
                for row in cursor.fetchall():
                    results.append({
                        "session_id": row["session_id"],
                        "session_title": row["title"],
                        "role": row["role"],
                        "content": row["content"],
                        "timestamp": row["timestamp"]
                    })
                
                return results
                
        except Exception as e:
            logger.error(f"Error searching messages: {e}")
            return []
    
    def get_database_stats(self) -> Dict:
        """Get database statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM sessions")
                session_count = cursor.fetchone()[0]
                
                cursor = conn.execute("SELECT COUNT(*) FROM messages")
                message_count = cursor.fetchone()[0]
                
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM messages 
                    WHERE image_data IS NOT NULL OR image_path IS NOT NULL
                """)
                image_message_count = cursor.fetchone()[0]
                
                # Get database file size
                db_size = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
                
                return {
                    "sessions": session_count,
                    "messages": message_count,
                    "image_messages": image_message_count,
                    "db_size_mb": round(db_size / (1024 * 1024), 2)
                }
                
        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            return {}
    
    def migrate_from_json(self, conversations_dir: str = "conversations") -> bool:
        """Migrate existing JSON conversations to SQLite"""
        if not os.path.exists(conversations_dir):
            logger.info("No conversations directory found, skipping migration")
            return True
        
        try:
            migrated_count = 0
            
            for filename in os.listdir(conversations_dir):
                if not filename.startswith("session_") or not filename.endswith(".json"):
                    continue
                
                filepath = os.path.join(conversations_dir, filename)
                
                try:
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                    
                    session_id = data.get("session_id", filename.replace("session_", "").replace(".json", ""))
                    messages = data.get("messages", [])
                    
                    if not messages:
                        continue
                    
                    # Create session
                    self.create_session(session_id, f"Migrated Session {session_id}")
                    
                    # Add messages
                    for message in messages:
                        role = message.get("role", "user")
                        content = message.get("content", "")
                        
                        if content:
                            self.add_message(session_id, role, content)
                    
                    migrated_count += 1
                    logger.info(f"Migrated session: {session_id}")
                    
                except Exception as e:
                    logger.warning(f"Failed to migrate {filename}: {e}")
                    continue
            
            if migrated_count > 0:
                logger.info(f"Successfully migrated {migrated_count} sessions from JSON to SQLite")
                
                # Optionally backup the conversations directory
                backup_dir = f"{conversations_dir}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                if os.path.exists(conversations_dir):
                    os.rename(conversations_dir, backup_dir)
                    logger.info(f"Backed up original conversations to: {backup_dir}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error during migration: {e}")
            return False


# Global database instance
db = ConversationDB()


# Convenience functions for backward compatibility
def save_conversation_history(messages: List[Dict], session_id: str) -> bool:
    """Save conversation history (backward compatibility)"""
    try:
        # Clear existing messages for this session and re-add them
        # This ensures we don't duplicate messages
        with sqlite3.connect(db.db_path) as conn:
            conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            conn.commit()
        
        # Add all messages
        for message in messages:
            role = message.get("role", "user")
            content = message.get("content", "")
            image_data = message.get("image_data")
            image_path = message.get("image_path")
            
            if content:
                db.add_message(session_id, role, content, image_data, image_path)
        
        logger.info(f"Saved conversation with {len(messages)} messages for session {session_id}")
        return True
    except Exception as e:
        logger.error(f"Error saving conversation: {e}")
        return False


def load_conversation_history(session_id: str) -> List[Dict]:
    """Load conversation history (backward compatibility)"""
    return db.get_session_messages(session_id)


def get_session_list() -> List[Dict]:
    """Get session list (backward compatibility)"""
    return db.get_sessions()