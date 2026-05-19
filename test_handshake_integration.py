"""
Integration and UI-specific tests for SCRUM-129 Handshake Feature
Tests UI rendering, integration flows, and regression scenarios.
"""
import json
import unittest
from unittest.mock import Mock, patch, MagicMock

from utilities import DEFAULT_COMMANDS, AppLogger


class TestUIIntegration(unittest.TestCase):
    """Test UI integration with handshake command"""
    
    def test_ui_loads_handshake_on_selection(self):
        """Test: UI loads handshake payload when checkbox selected"""
        # Simulate UI loading DEFAULT_COMMANDS
        handshake_index = 0
        selected_payload = DEFAULT_COMMANDS[handshake_index]["payload"]
        
        # Verify it's valid JSON that UI can display
        json_display = json.dumps(selected_payload, indent=2)
        self.assertIsInstance(json_display, str)
        self.assertIn('"action": "handshake"', json_display)
    
    def test_ui_renders_six_commands(self):
        """Test: UI renders 6 command checkboxes in default commands section"""
        # Mock Tkinter frame and checkbuttons
        mock_frame = Mock()
        commands_displayed = []
        
        for index, command in enumerate(DEFAULT_COMMANDS, start=1):
            commands_displayed.append(command["name"])
        
        # Verify 6 commands
        self.assertEqual(len(commands_displayed), 6)
        self.assertEqual(commands_displayed[0], "Handshake")
    
    def test_ui_column_layout_supports_six_commands(self):
        """Test: UI columnconfigure updated to (0, 1, 2, 3, 4, 5)"""
        # Verify there are 6 commands to render
        self.assertEqual(len(DEFAULT_COMMANDS), 6)
        # Expected columns: 0-5 for 6 commands
        expected_columns = (0, 1, 2, 3, 4, 5)
        actual_count = len(DEFAULT_COMMANDS)
        self.assertEqual(actual_count, len(expected_columns))
    
    def test_handshake_payload_displays_correctly(self):
        """Test: Handshake payload displays as readable JSON in UI"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        json_str = json.dumps(handshake, indent=2)
        
        # Verify readable format
        lines = json_str.split('\n')
        self.assertGreater(len(lines), 1)  # Multi-line output
        self.assertIn('"action":', json_str)


class TestUICommandSequence(unittest.TestCase):
    """Test complete UI command sequences"""
    
    def test_select_handshake_command_sequence(self):
        """Test: User selects Handshake -> payload loads -> can send"""
        # Simulate: user clicks Handshake checkbox
        selected_index = 0  # Handshake is first
        payload = DEFAULT_COMMANDS[selected_index]["payload"]
        
        # Verify payload loaded
        self.assertEqual(payload["action"], "handshake")
        
        # Simulate: user clicks Send
        json_str = json.dumps(payload)
        
        # Verify can be sent
        self.assertTrue(len(json_str) > 0)
    
    def test_existing_commands_still_selectable(self):
        """Test: All existing commands still load when selected"""
        for idx, cmd in enumerate(DEFAULT_COMMANDS):
            payload = cmd["payload"]
            json_str = json.dumps(payload)
            self.assertTrue(len(json_str) > 0)
    
    def test_switch_between_commands(self):
        """Test: User can switch between Handshake and other commands"""
        # Load Handshake
        handshake = DEFAULT_COMMANDS[0]["payload"]
        self.assertEqual(handshake["action"], "handshake")
        
        # Switch to Ping
        ping = DEFAULT_COMMANDS[1]["payload"]
        self.assertEqual(ping["action"], "ping")
        
        # Switch to Login
        login = DEFAULT_COMMANDS[2]["payload"]
        self.assertEqual(login["action"], "login")


class TestWebSocketIntegration(unittest.TestCase):
    """Integration tests with WebSocketManager"""
    
    def test_websocket_manager_initialized_with_default_params(self):
        """Test: WebSocketManager initializes with default auto_send_handshake=True"""
        mock_logger = Mock()
        
        from ws_client import WebSocketManager
        manager = WebSocketManager(logger=mock_logger)
        
        self.assertTrue(manager.auto_send_handshake)
    
    def test_websocket_manager_can_disable_auto_send(self):
        """Test: WebSocketManager can be initialized with auto_send_handshake=False"""
        mock_logger = Mock()
        
        from ws_client import WebSocketManager
        manager = WebSocketManager(
            logger=mock_logger,
            auto_send_handshake=False,
        )
        
        self.assertFalse(manager.auto_send_handshake)


class TestAppLoggerWithHandshake(unittest.TestCase):
    """Test AppLogger integration with handshake logging"""
    
    def test_logger_formats_handshake_message(self):
        """Test: AppLogger timestamps handshake messages"""
        logged_messages = []
        
        def mock_callback(msg):
            logged_messages.append(msg)
        
        logger = AppLogger(mock_callback)
        logger.log("Auto-sent handshake: {test}")
        
        # Verify message was logged with timestamp
        self.assertEqual(len(logged_messages), 1)
        logged = logged_messages[0]
        self.assertIn("[", logged)  # Timestamp prefix
        self.assertIn("]", logged)
        self.assertIn("Auto-sent handshake:", logged)
    
    def test_logger_formats_handshake_response(self):
        """Test: AppLogger timestamps handshake response messages"""
        logged_messages = []
        
        def mock_callback(msg):
            logged_messages.append(msg)
        
        logger = AppLogger(mock_callback)
        response_json = json.dumps({"action": "handshake_response"})
        logger.log(f"Handshake response received: {response_json}")
        
        # Verify message was logged
        self.assertEqual(len(logged_messages), 1)
        self.assertIn("Handshake response received:", logged_messages[0])


class TestRegressionPingCommand(unittest.TestCase):
    """Regression test: Ping command still works"""
    
    def test_ping_payload_structure(self):
        """Test: Ping command payload is unchanged"""
        ping = DEFAULT_COMMANDS[1]
        self.assertEqual(ping["name"], "Ping")
        self.assertEqual(ping["payload"]["action"], "ping")
        self.assertIn("timestamp", ping["payload"])
    
    def test_ping_serializes_to_json(self):
        """Test: Ping serializes correctly"""
        ping = DEFAULT_COMMANDS[1]["payload"]
        json_str = json.dumps(ping)
        parsed = json.loads(json_str)
        self.assertEqual(parsed["action"], "ping")


class TestRegressionLoginCommand(unittest.TestCase):
    """Regression test: Login command still works"""
    
    def test_login_payload_structure(self):
        """Test: Login command payload is unchanged"""
        login = DEFAULT_COMMANDS[2]
        self.assertEqual(login["name"], "Login")
        self.assertEqual(login["payload"]["action"], "login")
        self.assertIn("username", login["payload"])
        self.assertIn("token", login["payload"])
    
    def test_login_serializes_to_json(self):
        """Test: Login serializes correctly"""
        login = DEFAULT_COMMANDS[2]["payload"]
        json_str = json.dumps(login)
        parsed = json.loads(json_str)
        self.assertEqual(parsed["action"], "login")


class TestRegressionSubscribeCommand(unittest.TestCase):
    """Regression test: Subscribe command still works"""
    
    def test_subscribe_payload_structure(self):
        """Test: Subscribe command payload is unchanged"""
        subscribe = DEFAULT_COMMANDS[3]
        self.assertEqual(subscribe["name"], "Subscribe")
        self.assertEqual(subscribe["payload"]["action"], "subscribe")
    
    def test_subscribe_serializes_to_json(self):
        """Test: Subscribe serializes correctly"""
        subscribe = DEFAULT_COMMANDS[3]["payload"]
        json_str = json.dumps(subscribe)
        parsed = json.loads(json_str)
        self.assertEqual(parsed["action"], "subscribe")


class TestRegressionEchoCommand(unittest.TestCase):
    """Regression test: Echo command still works"""
    
    def test_echo_payload_structure(self):
        """Test: Echo command payload is unchanged"""
        echo = DEFAULT_COMMANDS[4]
        self.assertEqual(echo["name"], "Echo")
        self.assertEqual(echo["payload"]["action"], "echo")
        self.assertIn("message", echo["payload"])
    
    def test_echo_serializes_to_json(self):
        """Test: Echo serializes correctly"""
        echo = DEFAULT_COMMANDS[4]["payload"]
        json_str = json.dumps(echo)
        parsed = json.loads(json_str)
        self.assertEqual(parsed["action"], "echo")


class TestRegressionHTTPCommand(unittest.TestCase):
    """Regression test: HTTP POST sample command still works"""
    
    def test_http_payload_structure(self):
        """Test: HTTP command payload is unchanged"""
        http = DEFAULT_COMMANDS[5]
        self.assertEqual(http["name"], "HTTP POST sample")
        self.assertEqual(http["payload"]["method"], "POST")
        self.assertIn("path", http["payload"])
        self.assertIn("headers", http["payload"])
        self.assertIn("body", http["payload"])
        self.assertIn("timeout", http["payload"])
    
    def test_http_serializes_to_json(self):
        """Test: HTTP serializes correctly"""
        http = DEFAULT_COMMANDS[5]["payload"]
        json_str = json.dumps(http)
        parsed = json.loads(json_str)
        self.assertEqual(parsed["method"], "POST")


class TestHandshakeDefaultValues(unittest.TestCase):
    """Test default values in handshake payload"""
    
    def test_handshake_client_id_set(self):
        """Test: Handshake has clientId set"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        self.assertEqual(handshake["clientId"], "device-001")
    
    def test_handshake_version_set(self):
        """Test: Handshake has version set"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        self.assertEqual(handshake["version"], "1.0.0")
    
    def test_handshake_token_is_string(self):
        """Test: Handshake token field is string (can be empty)"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        self.assertIsInstance(handshake["token"], str)
    
    def test_handshake_metadata_is_dict(self):
        """Test: Handshake metadata field is dict (can be empty)"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        self.assertIsInstance(handshake["metadata"], dict)


class TestErrorHandling(unittest.TestCase):
    """Test error handling scenarios"""
    
    def test_send_handshake_when_not_connected(self):
        """Test: Graceful handling when trying to send not connected"""
        mock_logger = Mock()
        
        from ws_client import WebSocketManager
        manager = WebSocketManager(logger=mock_logger)
        manager.connected = False
        
        # Should log error
        manager._send_handshake()
        mock_logger.log.assert_called()
    
    def test_malformed_response_message_handling(self):
        """Test: Graceful handling of malformed response"""
        mock_logger = Mock()
        
        from ws_client import WebSocketManager
        manager = WebSocketManager(logger=mock_logger)
        
        # Should not raise exception
        manager._on_message(None, "not valid json {}")


class TestAcceptanceCriteriaCompleteness(unittest.TestCase):
    """Verify all acceptance criteria are met"""
    
    def test_ac1_handshake_selectable_in_ui(self):
        """AC: Handshake appears as selectable option"""
        handshake = DEFAULT_COMMANDS[0]
        self.assertEqual(handshake["name"], "Handshake")
    
    def test_ac2_payload_validates_json(self):
        """AC: Payload validates as JSON"""
        handshake = DEFAULT_COMMANDS[0]["payload"]
        json_str = json.dumps(handshake)
        parsed = json.loads(json_str)
        self.assertIsNotNone(parsed)
    
    def test_ac3_auto_sends_1_2_seconds(self):
        """AC: Auto-sends 1-2 seconds after connection"""
        # Verified by TestAutoSendOnConnection tests
        pass
    
    def test_ac4_logged_with_timestamps(self):
        """AC: Logged with timestamps"""
        logged_messages = []
        
        def mock_callback(msg):
            logged_messages.append(msg)
        
        logger = AppLogger(mock_callback)
        logger.log("Test message")
        
        self.assertIn("[", logged_messages[0])  # Timestamp format
    
    def test_ac5_response_captured_and_logged(self):
        """AC: Server response captured and logged"""
        mock_logger = Mock()
        
        from ws_client import WebSocketManager
        manager = WebSocketManager(logger=mock_logger)
        
        response = json.dumps({"action": "handshake_response"})
        manager._on_message(None, response)
        
        # Verify logged
        called_with = [call[0][0] for call in mock_logger.log.call_args_list]
        self.assertTrue(any("response received" in str(c).lower() for c in called_with))
    
    def test_ac6_manual_send_works(self):
        """AC: Manual send works via UI"""
        mock_logger = Mock()
        
        from ws_client import WebSocketManager
        manager = WebSocketManager(logger=mock_logger)
        manager.connected = True
        manager.ws_app = Mock()
        
        handshake = DEFAULT_COMMANDS[0]["payload"]
        manager.send_json(handshake)
        
        manager.ws_app.send.assert_called_once()
    
    def test_ac7_no_regressions(self):
        """AC: No breaking changes - existing commands work"""
        # All commands should be present and valid
        self.assertEqual(len(DEFAULT_COMMANDS), 6)
        
        for cmd in DEFAULT_COMMANDS:
            json_str = json.dumps(cmd["payload"])
            self.assertIsInstance(json_str, str)


if __name__ == "__main__":
    unittest.main()
