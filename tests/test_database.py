import pytest
import sqlite3
import tempfile
import os
from datetime import datetime
from unittest.mock import patch, MagicMock

import sys
sys.path.append('..')

from database import ConversationDB, save_conversation_history, load_conversation_history, get_session_list


class TestConversationDB:
    """Test suite for ConversationDB class"""
    
    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for testing"""
        # Create temporary file
        fd, db_path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        
        # Create database instance
        db = ConversationDB(db_path)
        
        yield db
        
        # Cleanup
        if os.path.exists(db_path):
            os.remove(db_path)
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_database_initialization(self, temp_db):
        """Test database and tables are created correctly"""
        # Check that tables exist
        with sqlite3.connect(temp_db.db_path) as conn:
            cursor = conn.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name IN ('sessions', 'messages')
            """)
            tables = [row[0] for row in cursor.fetchall()]
        
        assert 'sessions' in tables
        assert 'messages' in tables
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_create_session(self, temp_db):
        """Test session creation"""
        session_id = "test_session_001"
        title = "Test Session"
        
        result = temp_db.create_session(session_id, title)
        assert result is True
        
        # Verify session was created
        sessions = temp_db.get_sessions()
        assert len(sessions) == 1
        assert sessions[0]['id'] == session_id
        assert sessions[0]['title'] == title
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_add_message(self, temp_db):
        """Test adding messages to a session"""
        session_id = "test_session_002"
        
        # Add messages
        result1 = temp_db.add_message(session_id, "user", "Hello")
        result2 = temp_db.add_message(session_id, "assistant", "Hi there!")
        
        assert result1 is True
        assert result2 is True
        
        # Verify messages were added
        messages = temp_db.get_session_messages(session_id)
        assert len(messages) == 2
        assert messages[0]['role'] == 'user'
        assert messages[0]['content'] == 'Hello'
        assert messages[1]['role'] == 'assistant'
        assert messages[1]['content'] == 'Hi there!'
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_add_message_with_image_data(self, temp_db):
        """Test adding messages with image data"""
        session_id = "test_session_003"
        image_data = "base64_encoded_image_data"
        
        result = temp_db.add_message(
            session_id, 
            "assistant", 
            "Image analysis result",
            image_data=image_data
        )
        
        assert result is True
        
        # Verify message with image data
        messages = temp_db.get_session_messages(session_id)
        assert len(messages) == 1
        assert messages[0]['image_data'] == image_data
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_search_messages(self, temp_db):
        """Test message search functionality"""
        session_id = "test_session_004"
        
        # Add test messages
        temp_db.add_message(session_id, "user", "Can you analyze this cat photo?")
        temp_db.add_message(session_id, "assistant", "This is a beautiful cat sitting on a windowsill")
        temp_db.add_message(session_id, "user", "What breed is it?")
        
        # Search for "cat"
        results = temp_db.search_messages("cat", limit=10)
        
        assert len(results) == 2  # Two messages contain "cat"
        assert any("cat photo" in result['content'] for result in results)
        assert any("beautiful cat" in result['content'] for result in results)
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_delete_session(self, temp_db):
        """Test session deletion"""
        session_id = "test_session_005"
        
        # Create session and add messages
        temp_db.add_message(session_id, "user", "Test message")
        
        # Verify session exists
        sessions_before = temp_db.get_sessions()
        assert len(sessions_before) == 1
        
        # Delete session
        result = temp_db.delete_session(session_id)
        assert result is True
        
        # Verify session is deleted
        sessions_after = temp_db.get_sessions()
        assert len(sessions_after) == 0
        
        # Verify messages are also deleted (cascade)
        messages = temp_db.get_session_messages(session_id)
        assert len(messages) == 0
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_update_session_title(self, temp_db):
        """Test updating session title"""
        session_id = "test_session_006"
        original_title = "Original Title"
        new_title = "Updated Title"
        
        # Create session
        temp_db.create_session(session_id, original_title)
        
        # Update title
        result = temp_db.update_session_title(session_id, new_title)
        assert result is True
        
        # Verify title was updated
        sessions = temp_db.get_sessions()
        assert sessions[0]['title'] == new_title
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_database_stats(self, temp_db):
        """Test database statistics"""
        # Add test data
        temp_db.add_message("session1", "user", "Message 1")
        temp_db.add_message("session1", "assistant", "Response 1", image_data="base64_image")
        temp_db.add_message("session2", "user", "Message 2")
        
        stats = temp_db.get_database_stats()
        
        assert stats['sessions'] == 2
        assert stats['messages'] == 3
        assert stats['image_messages'] == 1
        assert 'db_size_mb' in stats
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_session_message_count_update(self, temp_db):
        """Test that session message count is updated correctly"""
        session_id = "test_session_007"
        
        # Add messages one by one
        temp_db.add_message(session_id, "user", "First message")
        sessions = temp_db.get_sessions()
        assert sessions[0]['message_count'] == 1
        
        temp_db.add_message(session_id, "assistant", "Second message")
        sessions = temp_db.get_sessions()
        assert sessions[0]['message_count'] == 2
    
    @pytest.mark.integration
    @pytest.mark.database
    def test_migrate_from_json(self, temp_db):
        """Test migration from JSON files"""
        # Create temporary JSON files
        import json
        import tempfile
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test JSON file
            json_data = {
                "session_id": "migrated_session",
                "timestamp": "2024-01-01T12:00:00",
                "messages": [
                    {"role": "user", "content": "Test message"},
                    {"role": "assistant", "content": "Test response"}
                ]
            }
            
            json_file = os.path.join(temp_dir, "session_migrated_session.json")
            with open(json_file, 'w') as f:
                json.dump(json_data, f)
            
            # Test migration
            result = temp_db.migrate_from_json(temp_dir)
            assert result is True
            
            # Verify data was migrated
            sessions = temp_db.get_sessions()
            assert len(sessions) == 1
            assert sessions[0]['id'] == 'migrated_session'
            
            messages = temp_db.get_session_messages('migrated_session')
            assert len(messages) == 2


class TestConvenienceFunctions:
    """Test suite for convenience functions"""
    
    @pytest.fixture
    def temp_db_instance(self):
        """Create a temporary database instance for testing"""
        fd, db_path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        
        # Patch the global db instance
        with patch('database.db') as mock_db:
            mock_db.db_path = db_path
            mock_db.get_session_messages = MagicMock()
            mock_db.add_message = MagicMock(return_value=True)
            mock_db.create_session = MagicMock(return_value=True)
            mock_db.get_sessions = MagicMock()
            
            yield mock_db
        
        # Cleanup
        if os.path.exists(db_path):
            os.remove(db_path)
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_save_conversation_history(self, temp_db_instance):
        """Test save_conversation_history function"""
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!", "image_data": "base64_image"}
        ]
        session_id = "test_session"
        
        result = save_conversation_history(messages, session_id)
        
        assert result is True
        # Verify the mock was called correctly
        assert temp_db_instance.add_message.call_count == 2
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_load_conversation_history(self, temp_db_instance):
        """Test load_conversation_history function"""
        session_id = "test_session"
        expected_messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi!"}
        ]
        
        temp_db_instance.get_session_messages.return_value = expected_messages
        
        result = load_conversation_history(session_id)
        
        assert result == expected_messages
        temp_db_instance.get_session_messages.assert_called_once_with(session_id)
    
    @pytest.mark.unit
    @pytest.mark.database
    def test_get_session_list(self, temp_db_instance):
        """Test get_session_list function"""
        expected_sessions = [
            {"id": "session1", "title": "Session 1", "message_count": 5},
            {"id": "session2", "title": "Session 2", "message_count": 3}
        ]
        
        temp_db_instance.get_sessions.return_value = expected_sessions
        
        result = get_session_list()
        
        assert result == expected_sessions
        temp_db_instance.get_sessions.assert_called_once()


@pytest.mark.slow
@pytest.mark.integration
@pytest.mark.database
def test_full_database_workflow():
    """Test complete database workflow"""
    # Create temporary database
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    try:
        db = ConversationDB(db_path)
        
        # 1. Create session
        session_id = f"workflow_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        db.create_session(session_id, "Workflow Test Session")
        
        # 2. Add multiple messages
        db.add_message(session_id, "user", "Can you analyze this image?")
        db.add_message(session_id, "assistant", "Sure! I can see a cat in the image.", image_data="fake_base64")
        db.add_message(session_id, "user", "What color is the cat?")
        db.add_message(session_id, "assistant", "The cat appears to be orange and white.")
        
        # 3. Verify data integrity
        sessions = db.get_sessions()
        assert len(sessions) == 1
        assert sessions[0]['message_count'] == 4
        
        messages = db.get_session_messages(session_id)
        assert len(messages) == 4
        assert messages[1]['image_data'] == "fake_base64"
        
        # 4. Test search
        search_results = db.search_messages("cat")
        assert len(search_results) >= 2
        
        # 5. Test statistics
        stats = db.get_database_stats()
        assert stats['sessions'] == 1
        assert stats['messages'] == 4
        assert stats['image_messages'] == 1
        
        # 6. Test session deletion
        db.delete_session(session_id)
        sessions_after = db.get_sessions()
        assert len(sessions_after) == 0
        
    finally:
        # Cleanup
        if os.path.exists(db_path):
            os.remove(db_path)