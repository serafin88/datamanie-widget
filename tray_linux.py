"""Checked X11 activation for explicit notification-area interaction.

Qt.Tool windows may report active state before the window manager has
actually raised them. Use the EWMH active window on X11 and reproduce
the activation sequence verified on Cinnamon.

This optional backend does not change window flags, switch workspaces,
install global error handlers, or launch external utilities.
"""

from contextlib import contextmanager
from functools import lru_cache
import ctypes as C
import sys


class NativeError(RuntimeError):
    """Recoverable native connection or protocol failure."""


class Cookie(C.Structure):
    """Sequence identifier returned by an XCB request."""
    _fields_ = [("sequence", C.c_uint)]


class Screen(C.Structure):
    """Initial field of the native XCB screen structure."""
    _fields_ = [("root", C.c_uint32)]


class ScreenIterator(C.Structure):
    _fields_ = [
        ("data", C.POINTER(Screen)),
        ("rem", C.c_int),
        ("index", C.c_int),
    ]


class AtomReply(C.Structure):
    _fields_ = [
        ("response_type", C.c_uint8),
        ("pad", C.c_uint8),
        ("sequence", C.c_uint16),
        ("length", C.c_uint32),
        ("atom", C.c_uint32),
    ]


class PropertyReply(C.Structure):
    _fields_ = [
        ("response_type", C.c_uint8),
        ("format", C.c_uint8),
        ("sequence", C.c_uint16),
        ("length", C.c_uint32),
        ("type", C.c_uint32),
        ("bytes_after", C.c_uint32),
        ("value_len", C.c_uint32),
        ("pad", C.c_uint8 * 12),
    ]


class ClientMessage(C.Structure):
    """Fixed-size X11 client message in native wire format."""
    _fields_ = [
        ("response_type", C.c_uint8),
        ("format", C.c_uint8),
        ("sequence", C.c_uint16),
        ("window", C.c_uint32),
        ("type", C.c_uint32),
        ("data", C.c_uint32 * 5),
    ]


def supported(platform_name):
    """Select X11 only; leave Windows and Wayland on the Qt path."""
    return sys.platform == "linux" and platform_name == "xcb"


class XcbBackend:
    """Own native bindings but never retain an open X11 connection."""

    def __init__(self):
        if (
            C.sizeof(ClientMessage) != 32
            or C.sizeof(PropertyReply) != 32
            or C.sizeof(Cookie) != 4
        ):
            raise NativeError("Unsupported native ABI")

        self._xcb = C.CDLL("libxcb.so.1")
        self._libc = C.CDLL("libc.so.6")

        def bind(library, name, result, *arguments):
            function = getattr(library, name)
            function.restype = result
            function.argtypes = arguments
            return function

        P = C.c_void_p
        U32 = C.c_uint32
        U16 = C.c_uint16
        U8 = C.c_uint8
        I = C.c_int
        error_pointer = C.POINTER(P)

        self.connect = bind(
            self._xcb, "xcb_connect", P,
            C.c_char_p, C.POINTER(I)
        )
        self.connection_error = bind(
            self._xcb, "xcb_connection_has_error", I, P
        )
        self.disconnect = bind(
            self._xcb, "xcb_disconnect", None, P
        )
        self.get_setup = bind(
            self._xcb, "xcb_get_setup", P, P
        )
        self.roots_iterator = bind(
            self._xcb, "xcb_setup_roots_iterator",
            ScreenIterator, P
        )
        self.screen_next = bind(
            self._xcb, "xcb_screen_next", None,
            C.POINTER(ScreenIterator)
        )
        self.intern_atom = bind(
            self._xcb, "xcb_intern_atom", Cookie,
            P, U8, U16, C.c_char_p
        )
        self.atom_reply = bind(
            self._xcb, "xcb_intern_atom_reply",
            C.POINTER(AtomReply),
            P, Cookie, error_pointer
        )
        self.get_property = bind(
            self._xcb, "xcb_get_property", Cookie,
            P, U8, U32, U32, U32, U32, U32
        )
        self.property_reply = bind(
            self._xcb, "xcb_get_property_reply",
            C.POINTER(PropertyReply),
            P, Cookie, error_pointer
        )
        self.property_value = bind(
            self._xcb, "xcb_get_property_value", P,
            C.POINTER(PropertyReply)
        )
        self.property_length = bind(
            self._xcb, "xcb_get_property_value_length", I,
            C.POINTER(PropertyReply)
        )
        self.send_event = bind(
            self._xcb, "xcb_send_event_checked", Cookie,
            P, U8, U32, U32, P
        )
        self.configure_window = bind(
            self._xcb, "xcb_configure_window_checked", Cookie,
            P, U32, U16, P
        )
        self.map_window = bind(
            self._xcb, "xcb_map_window_checked", Cookie,
            P, U32
        )
        self.request_check = bind(
            self._xcb, "xcb_request_check", P, P, Cookie
        )
        self.flush = bind(
            self._xcb, "xcb_flush", I, P
        )
        self.free = bind(
            self._libc, "free", None, P
        )

    @contextmanager
    def connection(self):
        """Use an independent connection and always release it."""
        screen_number = C.c_int()
        conn = self.connect(None, C.byref(screen_number))

        if not conn:
            raise NativeError("Connection allocation failed")

        try:
            if self.connection_error(conn):
                raise NativeError("XCB connection failed")

            setup = self.get_setup(conn)
            if not setup:
                raise NativeError("Missing XCB setup")

            iterator = self.roots_iterator(setup)

            if not 0 <= screen_number.value < iterator.rem:
                raise NativeError("Invalid default screen")

            for _ in range(screen_number.value):
                self.screen_next(C.byref(iterator))

            if not iterator.data:
                raise NativeError("Missing XCB screen")

            root = int(iterator.data.contents.root)
            if not root:
                raise NativeError("Invalid root window")

            yield conn, root

        finally:
            self.disconnect(conn)

    def check(self, conn, cookie):
        """Consume protocol errors without a process-wide handler."""
        error = self.request_check(conn, cookie)

        if error:
            try:
                code = C.cast(
                    error, C.POINTER(C.c_uint8)
                )[1]
                raise NativeError(
                    f"X11 protocol error: {code}"
                )
            finally:
                self.free(error)

        if self.connection_error(conn):
            raise NativeError("XCB connection lost")

    def atom(self, conn, name):
        """Resolve an existing atom without creating server state."""
        error = C.c_void_p()
        reply = self.atom_reply(
            conn,
            self.intern_atom(conn, 1, len(name), name),
            C.byref(error),
        )

        try:
            if error or not reply:
                raise NativeError("Atom lookup failed")

            value = int(reply.contents.atom)
            if not value:
                raise NativeError("Required atom unavailable")

            return value

        finally:
            if reply:
                self.free(reply)
            if error:
                self.free(error)

    def active_window(self):
        """Read and validate the window manager's active WINDOW value."""
        with self.connection() as (conn, root):
            property_atom = self.atom(
                conn, b"_NET_ACTIVE_WINDOW"
            )
            error = C.c_void_p()

            reply = self.property_reply(
                conn,
                self.get_property(
                    conn, 0, root,
                    property_atom, 33, 0, 1
                ),
                C.byref(error),
            )

            try:
                if error or not reply:
                    raise NativeError("Property request failed")

                info = reply.contents

                # WINDOW properties use one 32-bit XID, not a
                # native pointer-sized integer.
                if (
                    info.type != 33
                    or info.format != 32
                    or info.bytes_after != 0
                    or info.value_len != 1
                    or self.property_length(reply) != 4
                ):
                    raise NativeError(
                        "Invalid active WINDOW property"
                    )

                data = self.property_value(reply)
                if not data:
                    raise NativeError("Missing property data")

                return int(C.cast(
                    data, C.POINTER(C.c_uint32)
                )[0])

            finally:
                if reply:
                    self.free(reply)
                if error:
                    self.free(error)

    def activate(self, window_id):
        """Submit the verified EWMH, raise and map sequence."""
        if not 0 < window_id <= 0xffffffff:
            raise NativeError("Invalid X11 window identifier")

        with self.connection() as (conn, root):
            message = ClientMessage()
            message.response_type = 33
            message.format = 32
            message.window = window_id
            message.type = self.atom(
                conn, b"_NET_ACTIVE_WINDOW"
            )

            # Preserve the zero-filled EWMH payload accepted during
            # practical testing. Do not invent a user timestamp.
            # Do not switch workspaces or change window flags.
            for index in range(5):
                message.data[index] = 0

            mask = (1 << 19) | (1 << 20)
            above = C.c_uint32(0)

            # Queue the complete sequence before checking requests.
            # Configure ABOVE followed by MapWindow reproduces
            # XMapRaised, after the EWMH activation request.
            requests = (
                self.send_event(
                    conn, 0, root, mask,
                    C.byref(message)
                ),
                self.configure_window(
                    conn, window_id,
                    1 << 6, C.byref(above)
                ),
                self.map_window(conn, window_id),
            )

            if self.flush(conn) <= 0:
                raise NativeError("XCB flush failed")

            failures = []

            # Consume every checked request, including failures.
            for cookie in requests:
                try:
                    self.check(conn, cookie)
                except NativeError as exc:
                    failures.append(str(exc))

            if failures:
                raise NativeError("; ".join(failures))


@lru_cache(maxsize=1)
def _backend():
    """Load native libraries only when X11 interaction requires them."""
    return XcbBackend()


def is_active(platform_name, window_id):
    """Return native activity, or None when Qt must decide."""
    if not supported(platform_name):
        return None

    if type(window_id) is not int or not 0 < window_id <= 0xffffffff:
        return None

    try:
        return _backend().active_window() == window_id
    except (OSError, AttributeError, NativeError):
        return None


def activate(platform_name, window_id):
    """Return whether native requests completed without protocol errors.

    Success does not guarantee that the window manager grants focus.
    Unsupported platforms and recoverable failures use the Qt fallback.
    """
    if not supported(platform_name):
        return False

    if type(window_id) is not int or not 0 < window_id <= 0xffffffff:
        return False

    try:
        _backend().activate(window_id)
        return True
    except (OSError, AttributeError, NativeError):
        return False
