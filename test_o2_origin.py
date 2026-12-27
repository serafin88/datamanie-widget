import unittest
from types import SimpleNamespace
from o2_auth import is_trusted_origin, require_login_origin

HOSTS = ("login-a-moje.o2.cz", "pwsc-a-moje.o2.cz", "api-a-moje.o2.cz")

class TrustedOriginTests(unittest.TestCase):
    def check_all(self, template, expected):
        for host in HOSTS:
            with self.subTest(host=host, template=template):
                self.assertIs(is_trusted_origin(template.format(host=host), host), expected)
    def test_https_default_port(self):
        self.check_all("https://{host}/", True)
    def test_https_explicit_port(self):
        self.check_all("https://{host}:443/path", True)
    def test_uppercase_host(self):
        for host in HOSTS:
            self.assertTrue(is_trusted_origin("https://" + host.upper(), host))
    def test_http_rejected(self):
        self.check_all("http://{host}/", False)
    def test_other_scheme_rejected(self):
        self.check_all("ftp://{host}/", False)
    def test_other_port_rejected(self):
        self.check_all("https://{host}:444/", False)
    def test_invalid_port_rejected(self):
        self.check_all("https://{host}:abc/", False)
    def test_out_of_range_port_rejected(self):
        self.check_all("https://{host}:65536/", False)
    def test_empty_port_rejected(self):
        self.check_all("https://{host}:/", False)
    def test_username_rejected(self):
        self.check_all("https://user@{host}/", False)
    def test_password_rejected(self):
        self.check_all("https://user:secret@{host}/", False)
    def test_empty_userinfo_rejected(self):
        self.check_all("https://@{host}/", False)
    def test_host_suffix_rejected(self):
        self.check_all("https://{host}.example.invalid/", False)
    def test_host_prefix_rejected(self):
        self.check_all("https://fake-{host}/", False)
    def test_trailing_dot_rejected(self):
        self.check_all("https://{host}./", False)
    def test_host_in_userinfo_rejected(self):
        self.check_all("https://{host}@example.invalid/", False)
    def test_host_in_query_rejected(self):
        self.check_all("https://example.invalid/?host={host}", False)
    def test_relative_url_rejected(self):
        self.check_all("//{host}/", False)
    def test_whitespace_rejected(self):
        self.check_all(" https://{host}/", False)
    def test_control_character_rejected(self):
        for host in HOSTS:
            self.assertFalse(is_trusted_origin("https://" + host + chr(10), host))
    def test_backslash_rejected(self):
        for host in HOSTS:
            self.assertFalse(is_trusted_origin("https://" + host + chr(92) + "path", host))
    def test_malformed_url_rejected(self):
        self.check_all("https://[broken/{host}", False)
    def test_nonstring_rejected(self):
        for value in (None, 42, b"https://api-a-moje.o2.cz/", [], {}):
            self.assertFalse(is_trusted_origin(value, HOSTS[2]))
    def test_empty_url_rejected(self):
        self.assertFalse(is_trusted_origin("", HOSTS[2]))
    def test_unapproved_expected_host_rejected(self):
        self.assertFalse(is_trusted_origin("https://example.invalid/", "example.invalid"))
    def test_cross_origin_rejected(self):
        for host in HOSTS:
            for other in HOSTS:
                if host != other:
                    self.assertFalse(is_trusted_origin("https://" + other, host))
    def test_login_guard_valid(self):
        require_login_origin(SimpleNamespace(url="https://login-a-moje.o2.cz:443/"))
    def test_login_guard_invalid(self):
        for url in ("https://login-a-moje.o2.cz:444/", "https://@login-a-moje.o2.cz/", "https://login-a-moje.o2.cz:abc/"):
            with self.assertRaises(RuntimeError):
                require_login_origin(SimpleNamespace(url=url))

if __name__ == "__main__":
    unittest.main()
