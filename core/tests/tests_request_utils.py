from django.test import RequestFactory, SimpleTestCase, override_settings

from core.utils.request import get_client_ip


class GetClientIpTests(SimpleTestCase):
    def setUp(self):
        self.rf = RequestFactory()

    def _req(self, xff=None, remote='169.254.1.1'):
        extra = {'REMOTE_ADDR': remote}
        if xff is not None:
            extra['HTTP_X_FORWARDED_FOR'] = xff
        return self.rf.get('/', **extra)

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_single_proxy_uses_last_hop(self):
        self.assertEqual(get_client_ip(self._req('41.90.1.2')), '41.90.1.2')

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_spoofed_header_is_ignored(self):
        # Client sent "X-Forwarded-For: 1.2.3.4"; the proxy appended the real IP.
        self.assertEqual(get_client_ip(self._req('1.2.3.4, 41.90.1.2')), '41.90.1.2')

    @override_settings(TRUSTED_PROXY_COUNT=2)
    def test_two_proxies(self):
        req = self._req('1.2.3.4, 41.90.1.2, 35.191.0.1')
        self.assertEqual(get_client_ip(req), '41.90.1.2')

    @override_settings(TRUSTED_PROXY_COUNT=2)
    def test_incomplete_chain_uses_peer(self):
        self.assertEqual(get_client_ip(self._req('192.0.2.1')), '169.254.1.1')

    @override_settings(TRUSTED_PROXY_COUNT=0)
    def test_no_proxy_uses_remote_addr(self):
        self.assertEqual(get_client_ip(self._req('1.2.3.4', remote='10.0.0.5')), '10.0.0.5')

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_missing_header_falls_back_to_remote_addr(self):
        self.assertEqual(get_client_ip(self._req(remote='10.0.0.5')), '10.0.0.5')

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_garbage_header_falls_back_to_remote_addr(self):
        self.assertEqual(get_client_ip(self._req('not-an-ip', remote='10.0.0.5')), '10.0.0.5')
