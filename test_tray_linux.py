"""Isolated regression tests for the optional X11 tray backend.

Native calls are mocked so these tests can run without an X server
and without loading Linux libraries on Windows.
"""

import ctypes as C
import unittest
from contextlib import contextmanager
from unittest.mock import Mock, patch, call

import tray_linux as tray


class PlatformTests(unittest.TestCase):
    """Verify platform selection and recoverable fallback."""

    def setUp(self):
        self.platform = patch.object(tray.sys, "platform", "linux")
        self.platform.start()
        self.addCleanup(self.platform.stop)
        self.backend = patch.object(tray, "_backend")
        self.factory = self.backend.start()
        self.addCleanup(self.backend.stop)

    def test_unsupported_platforms(self):
        for platform in ("windows", "wayland", "wayland-egl", "offscreen", ""):
            with self.subTest(platform=platform):
                self.assertIsNone(tray.is_active(platform, 123))
                self.assertFalse(tray.activate(platform, 123))
        self.factory.assert_not_called()

    def test_non_linux_platform(self):
        with patch.object(tray.sys, "platform", "win32"):
            self.assertIsNone(tray.is_active("xcb", 123))
            self.assertFalse(tray.activate("xcb", 123))
        self.factory.assert_not_called()

    def test_invalid_window_identifiers(self):
        for value in (0, -1, 0x100000000, None, True, "123", 1.0):
            with self.subTest(value=value):
                self.assertIsNone(tray.is_active("xcb", value))
                self.assertFalse(tray.activate("xcb", value))
        self.factory.assert_not_called()

    def test_active_window_matches(self):
        self.factory.return_value.active_window.return_value = 123
        self.assertIs(tray.is_active("xcb", 123), True)

    def test_active_window_differs(self):
        self.factory.return_value.active_window.return_value = 456
        self.assertIs(tray.is_active("xcb", 123), False)

    def test_no_active_window(self):
        self.factory.return_value.active_window.return_value = 0
        self.assertIs(tray.is_active("xcb", 123), False)

    def test_activation_success(self):
        self.assertTrue(tray.activate("xcb", 123))
        self.factory.return_value.activate.assert_called_once_with(123)

    def test_library_failure_falls_back(self):
        for error in (OSError, AttributeError, tray.NativeError):
            with self.subTest(error=error):
                self.factory.side_effect = error("Synthetic failure")
                self.assertIsNone(tray.is_active("xcb", 123))
                self.assertFalse(tray.activate("xcb", 123))

    def test_native_operation_failure_falls_back(self):
        backend = self.factory.return_value
        backend.active_window.side_effect = tray.NativeError("Synthetic failure")
        backend.activate.side_effect = tray.NativeError("Synthetic failure")
        self.assertIsNone(tray.is_active("xcb", 123))
        self.assertFalse(tray.activate("xcb", 123))


class NativeBackendTests(unittest.TestCase):
    """Exercise native request handling without real native calls."""

    def setUp(self):
        # Bypass library loading and supply deterministic native bindings.
        self.backend = object.__new__(tray.XcbBackend)
        self.b = self.backend

        for name in (
            "connect", "connection_error", "disconnect",
            "get_setup", "roots_iterator", "screen_next",
            "intern_atom", "atom_reply", "get_property",
            "property_reply", "property_value", "property_length",
            "send_event", "configure_window", "map_window",
            "request_check", "flush", "free",
        ):
            setattr(self.b, name, Mock())

        self.b.connect.return_value = 100
        self.b.connection_error.return_value = 0
        self.b.get_setup.return_value = 200
        self.screen = tray.Screen(root=42)
        self.b.roots_iterator.return_value = tray.ScreenIterator(
            C.pointer(self.screen), 1, 0
        )
        self.b.request_check.return_value = None
        self.b.flush.return_value = 1

    def test_native_abi_layout(self):
        self.assertEqual(C.sizeof(tray.ClientMessage), 32)
        self.assertEqual(C.sizeof(tray.PropertyReply), 32)
        self.assertEqual(C.sizeof(tray.Cookie), 4)

    def test_connection_lifecycle(self):
        with self.b.connection() as pair:
            self.assertEqual(pair, (100, 42))
        self.b.disconnect.assert_called_once_with(100)

    def test_connection_failure_releases_connection(self):
        self.b.connection_error.return_value = 1
        with self.assertRaises(tray.NativeError):
            with self.b.connection():
                self.fail("Invalid connection accepted")
        self.b.disconnect.assert_called_once_with(100)

    def test_missing_connection(self):
        self.b.connect.return_value = None
        with self.assertRaises(tray.NativeError):
            with self.b.connection():
                self.fail("Missing connection accepted")
        self.b.disconnect.assert_not_called()

    def test_missing_setup_releases_connection(self):
        self.b.get_setup.return_value = None
        with self.assertRaises(tray.NativeError):
            with self.b.connection():
                self.fail("Missing setup accepted")
        self.b.disconnect.assert_called_once_with(100)

    def test_invalid_screen_releases_connection(self):
        self.b.roots_iterator.return_value.rem = 0
        with self.assertRaises(tray.NativeError):
            with self.b.connection():
                self.fail("Invalid screen accepted")
        self.b.disconnect.assert_called_once_with(100)

    def test_body_exception_releases_connection(self):
        with self.assertRaises(ValueError):
            with self.b.connection():
                raise ValueError("Synthetic failure")
        self.b.disconnect.assert_called_once_with(100)

    def test_checked_request_success(self):
        self.b.check(100, 1)
        self.b.request_check.assert_called_once_with(100, 1)
        self.b.free.assert_not_called()

    def test_protocol_error_is_released(self):
        error = (C.c_uint8 * 32)()
        error[1] = 3
        pointer = C.cast(error, C.c_void_p)
        self.b.request_check.return_value = pointer

        with self.assertRaisesRegex(tray.NativeError, "protocol error: 3"):
            self.b.check(100, 1)

        self.b.free.assert_called_once_with(pointer)

    def test_lost_connection_is_rejected(self):
        self.b.connection_error.return_value = 1
        with self.assertRaises(tray.NativeError):
            self.b.check(100, 1)

    def test_existing_atom_reply_is_released(self):
        reply = tray.AtomReply(atom=77)
        pointer = C.pointer(reply)
        self.b.atom_reply.return_value = pointer

        self.assertEqual(self.b.atom(100, b"TEST"), 77)
        self.b.intern_atom.assert_called_once_with(100, 1, 4, b"TEST")
        self.b.free.assert_called_once_with(pointer)

    def test_missing_atom_is_rejected(self):
        reply = tray.AtomReply(atom=0)
        pointer = C.pointer(reply)
        self.b.atom_reply.return_value = pointer

        with self.assertRaises(tray.NativeError):
            self.b.atom(100, b"TEST")

        self.b.free.assert_called_once_with(pointer)

    def prepare_property(self):
        self.b.atom = Mock(return_value=77)
        self.reply = tray.PropertyReply(
            format=32, type=33, value_len=1, bytes_after=0
        )
        self.pointer = C.pointer(self.reply)
        self.data = C.c_uint32(123)
        self.b.property_reply.return_value = self.pointer
        self.b.property_length.return_value = 4
        self.b.property_value.return_value = C.cast(
            C.pointer(self.data), C.c_void_p
        )

    def test_active_window_property(self):
        self.prepare_property()
        self.assertEqual(self.b.active_window(), 123)
        self.b.get_property.assert_called_once_with(
            100, 0, 42, 77, 33, 0, 1
        )
        self.b.free.assert_called_once_with(self.pointer)
        self.b.disconnect.assert_called_once_with(100)

    def test_invalid_property_metadata(self):
        for name, value in (
            ("format", 8),
            ("type", 6),
            ("value_len", 0),
            ("value_len", 2),
            ("bytes_after", 4),
        ):
            with self.subTest(field=name, value=value):
                self.prepare_property()
                self.b.free.reset_mock()
                self.b.disconnect.reset_mock()
                setattr(self.reply, name, value)

                with self.assertRaises(tray.NativeError):
                    self.b.active_window()

                self.b.free.assert_called_once_with(self.pointer)
                self.b.disconnect.assert_called_once_with(100)

    def test_invalid_property_length(self):
        self.prepare_property()
        self.b.property_length.return_value = 8

        with self.assertRaises(tray.NativeError):
            self.b.active_window()

        self.b.free.assert_called_once_with(self.pointer)

    def test_missing_property_data(self):
        self.prepare_property()
        self.b.property_value.return_value = None

        with self.assertRaises(tray.NativeError):
            self.b.active_window()

        self.b.free.assert_called_once_with(self.pointer)

    def prepare_activation(self):
        self.b.atom = Mock(return_value=77)
        self.b.send_event.return_value = 1
        self.b.configure_window.return_value = 2
        self.b.map_window.return_value = 3
        self.b.check = Mock()

    def test_activation_sequence_and_payload(self):
        self.prepare_activation()
        events = []

        def send(conn, propagate, root, mask, pointer):
            message = C.cast(
                pointer, C.POINTER(tray.ClientMessage)
            ).contents
            self.assertEqual((conn, propagate, root), (100, 0, 42))
            self.assertEqual(mask, (1 << 19) | (1 << 20))
            self.assertEqual(message.response_type, 33)
            self.assertEqual(message.format, 32)
            self.assertEqual(message.window, 123)
            self.assertEqual(message.type, 77)
            self.assertEqual(list(message.data), [0] * 5)
            events.append("EWMH")
            return 1

        def configure(conn, window, mask, pointer):
            value = C.cast(pointer, C.POINTER(C.c_uint32))[0]
            self.assertEqual((conn, window, mask, value), (100, 123, 64, 0))
            events.append("ABOVE")
            return 2

        def mapping(conn, window):
            self.assertEqual((conn, window), (100, 123))
            events.append("MAP")
            return 3

        def flush(conn):
            events.append("FLUSH")
            return 1

        def check(conn, cookie):
            events.append(("CHECK", cookie))

        self.b.send_event.side_effect = send
        self.b.configure_window.side_effect = configure
        self.b.map_window.side_effect = mapping
        self.b.flush.side_effect = flush
        self.b.check.side_effect = check

        self.b.activate(123)

        self.assertEqual(events, [
            "EWMH", "ABOVE", "MAP", "FLUSH",
            ("CHECK", 1), ("CHECK", 2), ("CHECK", 3),
        ])
        self.b.disconnect.assert_called_once_with(100)

    def test_all_checked_requests_consumed_after_error(self):
        self.prepare_activation()
        self.b.check.side_effect = [
            tray.NativeError("Synthetic failure"), None, None
        ]

        with self.assertRaises(tray.NativeError):
            self.b.activate(123)

        self.assertEqual(self.b.check.call_args_list, [
            call(100, 1), call(100, 2), call(100, 3)
        ])
        self.b.disconnect.assert_called_once_with(100)

    def test_flush_failure_releases_connection(self):
        self.prepare_activation()
        self.b.flush.return_value = 0

        with self.assertRaises(tray.NativeError):
            self.b.activate(123)

        self.b.disconnect.assert_called_once_with(100)

    def test_invalid_native_activation_identifier(self):
        for value in (0, -1, 0x100000000):
            with self.subTest(value=value):
                with self.assertRaises(tray.NativeError):
                    self.b.activate(value)
        self.b.connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
