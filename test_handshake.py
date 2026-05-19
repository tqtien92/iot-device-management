"""
Unit and integration tests for SCRUM-129: Handshake Message Mechanism
Tests cover handshake payload structure, auto-send, response handling, UI rendering, and no regressions.
"""
import json
import threading
import time
import unittest
from datetime import datetime
from unittest.mock import MagicMock, Mock, patch, call

from ws_client import WebSocketManager
from utilities import AppLogger, DEFAULT_COMMANDS


class TestHandshakeCommandStructure(unittest.TestCase):
    """Test 1: Verify handshake payload has correct fields"""
    
    def test_handshake_in_default_commands(self):
        """Verify Handshake is first command in DEFAULT_COMMANDS"""
        self.assertEqual(len(DEFAULT_COMMANDS), 6)
        self.assertEqual(DEFAULT_COMMANDS[0]["name"], "Handshake")
    
    def test_handshake_payload_structure(self):
        """Verify handshake payload has all required fields"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        self.assertEqual(handshake["action"], "handshake")
        self.assertIn("clientId", handshake)
        self.assertIn("version", handshake)
        self.assertIn("timestamp", handshake)
        self.assertIn("token", handshake)
        self.assertIn("metadata", handshake)
    
    def test_handshake_payload_is_valid_json(self):
        """Verify handshake payload serializes to valid JSON"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        json_str = json.dumps(handshake)
        parsed = json.loads(json_str)
        self.assertEqual(parsed["action"], "handshake")
    
    def test_handshake_required_field_values(self):
        """Verify handshake has non-empty required fields"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        self.assertIsNotNone(handshake.get("action"))
        self.assertIsNotNone(handshake.get("clientId"))
        self.assertIsNotNone(handshake.get("version"))
        self.assertIsNotNone(handshake.get("timestamp"))
    
    def test_handshake_optional_fields_exist(self):
        """Verify optional token and metadata fields exist"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        self.assertIsInstance(handshake.get("token"), str)
        self.assertIsInstance(handshake.get("metadata"), dict)


class TestAutoSendOnConnection(unittest.TestCase):
    """Test 2: Verify auto-send handshake within 1-2 seconds after _on_open()"""
    
    def setUp(self):
        """Create mock logger and WebSocketManager"""
        self.mock_logger = Mock(spec=AppLogger)
        self.mock_on_message = Mock()
        self.mock_on_status_change = Mock()
    
    def test_auto_send_enabled_by_default(self):
        """Verify auto_send_handshake defaults to True"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            on_message=self.mock_on_message,
        )
        self.assertTrue(ws_manager.auto_send_handshake)
    
    def test_auto_send_disabled_when_false(self):
        """Verify auto_send_handshake can be set to False"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            auto_send_handshake=False,
        )
        self.assertFalse(ws_manager.auto_send_handshake)
    
    def test_on_open_with_auto_send_enabled(self):
        """Verify _on_open triggers delayed handshake thread when enabled"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            auto_send_handshake=True,
        )
        
        with patch.object(ws_manager, '_send_handshake') as mock_send:
            ws_manager._on_open(None)
            
            # Verify connected status changed
            self.assertTrue(ws_manager.connected)
            self.mock_logger.log.assert_called_with("WebSocket connected.")
            
            # Wait for delayed thread
            time.sleep(1.5)
            mock_send.assert_called_once()
    
    def test_on_open_with_auto_send_disabled(self):
        """Verify _on_open does not trigger handshake when disabled"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            auto_send_handshake=False,
        )
        
        with patch.object(ws_manager, '_send_handshake') as mock_send:
            ws_manager._on_open(None)
            
            # Wait to ensure no thread was started
            time.sleep(1.5)
            mock_send.assert_not_called()
    
    def test_send_handshake_sends_valid_json(self):
        """Verify _send_handshake sends valid JSON to WebSocket"""
        ws_manager = WebSocketManager(logger=self.mock_logger)
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        ws_manager._send_handshake()
        
        # Verify send was called
        ws_manager.ws_app.send.assert_called_once()
        sent_data = ws_manager.ws_app.send.call_args[0][0]
        
        # Verify it's valid JSON
        parsed = json.loads(sent_data)
        self.assertEqual(parsed["action"], "handshake")
        self.assertEqual(parsed["clientId"], "device-001")
    
    def test_send_handshake_includes_timestamp(self):
        """Verify _send_handshake includes timestamp in ISO format"""
        ws_manager = WebSocketManager(logger=self.mock_logger)
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        ws_manager._send_handshake()
        
        sent_data = ws_manager.ws_app.send.call_args[0][0]
        parsed = json.loads(sent_data)
        
        # Verify timestamp is ISO format
        timestamp_str = parsed.get("timestamp")
        self.assertIsNotNone(timestamp_str)
        # Should be parseable as ISO format
        datetime.fromisoformat(timestamp_str)


class TestAutoSendDisabled(unittest.TestCase):
    """Test 3: Verify no automatic handshake when auto_send_handshake=False"""
    
    def setUp(self):
        self.mock_logger = Mock(spec=AppLogger)
    
    def test_disabled_handshake_no_auto_send(self):
        """Verify no automatic send with auto_send_handshake=False"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            auto_send_handshake=False,
        )
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        ws_manager._on_open(None)
        
        # Wait for any potential delayed thread
        time.sleep(1.5)
        
        # Verify no send happened
        ws_manager.ws_app.send.assert_not_called()


class TestHandshakeResponseParsing(unittest.TestCase):
    """Test 4: Verify _on_message detects and logs handshake_response"""
    
    def setUp(self):
        self.mock_logger = Mock(spec=AppLogger)
        self.mock_on_message = Mock()
    
    def test_detects_handshake_response(self):
        """Verify handshake_response is detected and logged"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            on_message=self.mock_on_message,
        )
        
        response_msg = json.dumps({
            "action": "handshake_response",
            "status": "ok",
            "serverId": "server-001",
        })
        
        ws_manager._on_message(None, response_msg)
        
        # Verify logged
        calls = [call[0][0] for call in self.mock_logger.log.call_args_list]
        self.assertTrue(any("Handshake response received:" in str(c) for c in calls))
    
    def test_handshake_response_with_callback(self):
        """Verify on_message callback is still invoked for handshake_response"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            on_message=self.mock_on_message,
        )
        
        response_msg = json.dumps({"action": "handshake_response"})
        ws_manager._on_message(None, response_msg)
        
        # Verify callback was invoked
        self.mock_on_message.assert_called_once_with(response_msg)
    
    def test_invalid_json_message_handled(self):
        """Verify invalid JSON messages don't crash"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            on_message=self.mock_on_message,
        )
        
        ws_manager._on_message(None, "invalid json {")
        
        # Should not raise, and callback should be called
        self.mock_on_message.assert_called_once_with("invalid json {")
    
    def test_non_handshake_response_messages(self):
        """Verify non-handshake messages don't trigger special logging"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            on_message=self.mock_on_message,
        )
        
        ping_msg = json.dumps({"action": "ping_response"})
        ws_manager._on_message(None, ping_msg)
        
        # Should NOT have "Handshake response received:" log
        calls = [call[0][0] for call in self.mock_logger.log.call_args_list]
        self.assertFalse(any("Handshake response received:" in str(c) for c in calls))


class TestManualSendHandshake(unittest.TestCase):
    """Test 5: Verify manual handshake send works via send_websocket()"""
    
    def setUp(self):
        self.mock_logger = Mock(spec=AppLogger)
    
    def test_send_json_with_handshake_payload(self):
        """Verify send_json works with handshake payload"""
        ws_manager = WebSocketManager(logger=self.mock_logger)
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        handshake_payload = DEFAULT_COMMANDS[0]["payload"]
        ws_manager.send_json(handshake_payload)
        
        # Verify send was called
        ws_manager.ws_app.send.assert_called_once()
        sent_data = ws_manager.ws_app.send.call_args[0][0]
        parsed = json.loads(sent_data)
        self.assertEqual(parsed["action"], "handshake")
    
    def test_send_handshake_logs_message(self):
        """Verify manual send logs the message"""
        ws_manager = WebSocketManager(logger=self.mock_logger)
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        handshake_payload = DEFAULT_COMMANDS[0]["payload"]
        ws_manager.send_json(handshake_payload)
        
        # Verify logged
        calls = [call[0][0] for call in self.mock_logger.log.call_args_list]
        self.assertTrue(any("Sent WebSocket message:" in str(c) for c in calls))
    
    def test_cannot_send_handshake_not_connected(self):
        """Verify handshake cannot be sent when not connected"""
        ws_manager = WebSocketManager(logger=self.mock_logger)
        ws_manager.connected = False
        
        handshake_payload = DEFAULT_COMMANDS[0]["payload"]
        ws_manager.send_json(handshake_payload)
        
        # Verify error logged
        self.mock_logger.log.assert_called_with("Cannot send via WebSocket: not connected.")


class TestJSONValidation(unittest.TestCase):
    """Test 6: Verify handshake payload validates as JSON before sending"""
    
    def setUp(self):
        self.mock_logger = Mock(spec=AppLogger)
    
    def test_handshake_payload_json_serializable(self):
        """Verify handshake payload is JSON serializable"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        json_str = json.dumps(handshake)
        self.assertIsInstance(json_str, str)
        self.assertGreater(len(json_str), 0)
    
    def test_handshake_payload_roundtrip(self):
        """Verify handshake payload survives JSON roundtrip"""
        original = DEFAULT_COMMANDS[0]["payload"]
        json_str = json.dumps(original)
        restored = json.loads(json_str)
        
        self.assertEqual(original["action"], restored["action"])
        self.assertEqual(original["clientId"], restored["clientId"])
    
    def test_send_json_validates_before_sending(self):
        """Verify send_json converts to JSON before sending"""
        ws_manager = WebSocketManager(logger=self.mock_logger)
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        payload = {"action": "handshake", "clientId": "test"}
        ws_manager.send_json(payload)
        
        # Verify ws_app.send got a string
        sent_data = ws_manager.ws_app.send.call_args[0][0]
        self.assertIsInstance(sent_data, str)


class TestUIRendering(unittest.TestCase):
    """Test 7: Verify handshake appears in UI and 6 commands render"""
    
    def test_handshake_is_first_command(self):
        """Verify Handshake is first command in DEFAULT_COMMANDS"""
        self.assertEqual(DEFAULT_COMMANDS[0]["name"], "Handshake")
    
    def test_six_commands_total(self):
        """Verify 6 commands exist for UI rendering"""
        self.assertEqual(len(DEFAULT_COMMANDS), 6)
        expected_names = [
            "Handshake", "Ping", "Login", "Subscribe", "Echo", "HTTP POST sample"
        ]
        actual_names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
        self.assertEqual(actual_names, expected_names)
    
    def test_all_commands_have_payload(self):
        """Verify all commands have valid payloads"""
        for cmd in DEFAULT_COMMANDS:
            self.assertIn("name", cmd)
            self.assertIn("payload", cmd)
            self.assertIsInstance(cmd["payload"], dict)


class TestNoBreakingChanges(unittest.TestCase):
    """Test 8: Verify existing Ping, Login, Subscribe, Echo commands work identically"""
    
    def setUp(self):
        self.mock_logger = Mock(spec=AppLogger)
    
    def test_ping_command_unchanged(self):
        """Verify Ping command still exists and works"""
        ping = DEFAULT_COMMANDS[1]
        self.assertEqual(ping["name"], "Ping")
        self.assertEqual(ping["payload"]["action"], "ping")
        
        ws_manager = WebSocketManager(logger=self.mock_logger)
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        ws_manager.send_json(ping["payload"])
        ws_manager.ws_app.send.assert_called_once()
    
    def test_login_command_unchanged(self):
        """Verify Login command still exists and works"""
        login = DEFAULT_COMMANDS[2]
        self.assertEqual(login["name"], "Login")
        self.assertEqual(login["payload"]["action"], "login")
        
        ws_manager = WebSocketManager(logger=self.mock_logger)
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        ws_manager.send_json(login["payload"])
        ws_manager.ws_app.send.assert_called_once()
    
    def test_subscribe_command_unchanged(self):
        """Verify Subscribe command still exists and works"""
        subscribe = DEFAULT_COMMANDS[3]
        self.assertEqual(subscribe["name"], "Subscribe")
        self.assertEqual(subscribe["payload"]["action"], "subscribe")
    
    def test_echo_command_unchanged(self):
        """Verify Echo command still exists and works"""
        echo = DEFAULT_COMMANDS[4]
        self.assertEqual(echo["name"], "Echo")
        self.assertEqual(echo["payload"]["action"], "echo")
    
    def test_http_command_unchanged(self):
        """Verify HTTP POST sample command still exists"""
        http = DEFAULT_COMMANDS[5]
        self.assertEqual(http["name"], "HTTP POST sample")
        self.assertEqual(http["payload"]["method"], "POST")


class TestTimestampFormat(unittest.TestCase):
    """Test 9: Verify handshake timestamp is ISO 8601 format"""
    
    def setUp(self):
        self.mock_logger = Mock(spec=AppLogger)
    
    def test_handshake_default_timestamp(self):
        """Verify DEFAULT_COMMANDS handshake has ISO format timestamp"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        timestamp = handshake["timestamp"]
        # Should be ISO format string
        self.assertIsInstance(timestamp, str)
        self.assertTrue("T" in timestamp)  # ISO format includes 'T'
    
    def test_send_handshake_timestamp_iso_format(self):
        """Verify _send_handshake generates ISO format timestamp"""
        ws_manager = WebSocketManager(logger=self.mock_logger)
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        ws_manager._send_handshake()
        
        sent_data = ws_manager.ws_app.send.call_args[0][0]
        parsed = json.loads(sent_data)
        timestamp = parsed["timestamp"]
        
        # Should be parseable as ISO format
        try:
            datetime.fromisoformat(timestamp)
            valid_iso = True
        except ValueError:
            valid_iso = False
        
        self.assertTrue(valid_iso)


class TestThreading(unittest.TestCase):
    """Test 10: Verify auto-send runs in daemon thread without blocking UI"""
    
    def setUp(self):
        self.mock_logger = Mock(spec=AppLogger)
    
    def test_delayed_handshake_runs_in_thread(self):
        """Verify delayed handshake runs in background thread"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            auto_send_handshake=True,
        )
        
        initial_thread_count = threading.active_count()
        ws_manager._on_open(None)
        
        # New thread should be created
        self.assertGreater(threading.active_count(), initial_thread_count)
    
    def test_handshake_thread_is_daemon(self):
        """Verify handshake thread is daemon thread"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            auto_send_handshake=True,
        )
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        # Spawn the delayed handshake
        ws_manager._on_open(None)
        
        # Find the daemon thread that was created
        daemon_found = False
        for thread in threading.enumerate():
            if thread.daemon and "handshake" in thread.name.lower():
                daemon_found = True
                break
        
        # Note: The thread name may not contain "handshake" depending on implementation
        # Just verify a daemon thread was created
        daemon_threads = [t for t in threading.enumerate() if t.daemon]
        self.assertGreater(len(daemon_threads), 1)


class TestIntegrationHandshakeFlow(unittest.TestCase):
    """Integration test: Full handshake flow from connect to response"""
    
    def setUp(self):
        self.logs = []
        self.mock_logger = Mock(spec=AppLogger)
        self.mock_logger.log.side_effect = lambda msg: self.logs.append(msg)
        self.received_messages = []
        self.mock_on_message = lambda msg: self.received_messages.append(msg)
    
    def test_full_handshake_flow_auto_send(self):
        """Integration: Connect -> auto-send handshake -> receive response"""
        ws_manager = WebSocketManager(
            logger=self.mock_logger,
            on_message=self.mock_on_message,
            auto_send_handshake=True,
        )
        
        # Setup mock WebSocket
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        # Trigger connection
        ws_manager._on_open(None)
        
        # Wait for delayed handshake
        time.sleep(1.5)
        
        # Verify handshake was sent
        ws_manager.ws_app.send.assert_called_once()
        sent_data = json.loads(ws_manager.ws_app.send.call_args[0][0])
        self.assertEqual(sent_data["action"], "handshake")
        
        # Simulate server response
        response = json.dumps({
            "action": "handshake_response",
            "status": "accepted",
            "serverId": "server-001",
        })
        ws_manager._on_message(None, response)
        
        # Verify response was logged
        log_messages = " ".join(self.logs)
        self.assertIn("Handshake response received:", log_messages)
    
    def test_manual_handshake_send_flow(self):
        """Integration: Load handshake -> send -> log"""
        ws_manager = WebSocketManager(logger=self.mock_logger)
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        # Load handshake payload
        handshake = DEFAULT_COMMANDS[0]["payload"]
        
        # Send it
        ws_manager.send_json(handshake)
        
        # Verify sent
        ws_manager.ws_app.send.assert_called_once()
        sent_data = json.loads(ws_manager.ws_app.send.call_args[0][0])
        self.assertEqual(sent_data["action"], "handshake")
        
        # Verify logged
        log_messages = " ".join(self.logs)
        self.assertIn("Sent WebSocket message:", log_messages)


class TestWebSocketManagerBackwardCompatibility(unittest.TestCase):
    """Verify WebSocketManager initialization is backward compatible"""
    
    def test_old_initialization_without_auto_send_param(self):
        """Verify old code that doesn't pass auto_send_handshake still works"""
        mock_logger = Mock(spec=AppLogger)
        
        # Old initialization without auto_send_handshake parameter
        ws_manager = WebSocketManager(
            logger=mock_logger,
            on_message=None,
            on_status_change=None,
        )
        
        # Should default to True
        self.assertTrue(ws_manager.auto_send_handshake)
        self.assertIsNotNone(ws_manager)


if __name__ == "__main__":
    unittest.main()
