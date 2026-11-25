# Run from the repository root:
# docker run --rm -v "$PWD/services/antizapret/root/antizapret:/tests:ro" -w /tests xtrime/antizapret-vpn:6.7.0 python3 -B -m unittest -v test_dnsmap.py

import queue
import socket
import struct
import subprocess
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
from pathlib import Path
from unittest.mock import Mock, mock_open, patch

from dnslib import A, AAAA, CNAME, DNSRecord, HTTPS, QTYPE, RCODE, RR

import dnsmap


def dns_reply(request, addresses=(), rcode=RCODE.NOERROR):
    reply = request.reply()
    reply.header.rcode = rcode
    for address in addresses:
        if request.q.qtype == QTYPE.AAAA:
            reply.add_answer(RR(request.q.qname, QTYPE.AAAA, rdata=AAAA(address)))
        else:
            reply.add_answer(RR(request.q.qname, QTYPE.A, rdata=A(address)))
    return reply


class FakeResponse:
    def __init__(self, data, status=200, content_type='application/dns-message',
                 content_length=None, will_close=False):
        self.data = data
        self.status = status
        self.content_type = content_type
        self.content_length = content_length
        self.will_close = will_close

    def getheader(self, name, default=None):
        if name == 'Content-Type':
            return self.content_type
        if name == 'Content-Length':
            return self.content_length if self.content_length is not None else str(len(self.data))
        return default

    def read(self, size=-1):
        return self.data if size < 0 else self.data[:size]


class FakeConnection:
    def __init__(self, response=None, request_error=None):
        self.response = response
        self.request_error = request_error
        self.closed = False
        self.requests = []

    def request(self, *args, **kwargs):
        self.requests.append((args, kwargs))
        if self.request_error:
            raise self.request_error

    def getresponse(self):
        return self.response

    def close(self):
        self.closed = True


class ResolverTestCase(unittest.TestCase):
    def setUp(self):
        self.print_patcher = patch('builtins.print')
        self.output = self.print_patcher.start()
        self.addCleanup(self.print_patcher.stop)
        self.temp_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)
        self.asn_file = Path(self.temp_directory.name) / 'asn.txt'
        self.asn_file.write_text('', encoding='utf-8')
        self.asn_database = Mock()
        self.asn_database.get.return_value = None
        self.iptables_runner = Mock(return_value=Mock(returncode=0, stderr=''))

    def make_resolver(self, **overrides):
        arguments = {
            'address': 'adguard',
            'port': 53,
            'doh_port': 3000,
            'timeout': 1,
            'iprange': '14.16.0.0/29',
            'client_id': 'az-local',
            'resolver_client_id': 'az-resolver',
            'asn_file': str(self.asn_file),
            'asn_database': '/unused.mmdb',
            'asn_database_reader': self.asn_database,
            'iptables_runner': self.iptables_runner,
            'load_existing_mappings': False,
            'mapping_batch_delay': 0.001,
        }
        arguments.update(overrides)
        resolver = dnsmap.ProxyResolver(**arguments)
        self.addCleanup(resolver.close)
        return resolver


class HealthcheckTests(ResolverTestCase):
    def test_local_probe_is_answered_without_upstream(self):
        resolver = self.make_resolver()
        resolver.query_doh = Mock(side_effect=OSError('upstream unavailable'))
        request = DNSRecord.question('HEALTHCHECK.invalid.', 'A')
        handler = Mock(client_address=('127.0.0.1', 12345))

        reply = resolver.resolve(request, handler)

        self.assertEqual(reply.header.rcode, RCODE.NOERROR)
        self.assertEqual([str(answer.rdata) for answer in reply.rr], ['127.0.0.1'])
        resolver.query_doh.assert_not_called()

    def test_remote_probe_follows_normal_resolution(self):
        resolver = self.make_resolver()
        request = DNSRecord.question('healthcheck.invalid.', 'A')
        resolver.query_doh = Mock(return_value=dns_reply(request, rcode=RCODE.NXDOMAIN))
        handler = Mock(client_address=('192.0.2.1', 12345))

        reply = resolver.resolve(request, handler)

        self.assertEqual(reply.header.rcode, RCODE.NXDOMAIN)
        resolver.query_doh.assert_called_once_with(request, 'az-local')


class DoHClientTests(ResolverTestCase):
    def test_request_contains_client_id_and_connection_is_reused(self):
        resolver = self.make_resolver()
        request = DNSRecord.question('example.com', 'A')
        connection = FakeConnection(FakeResponse(dns_reply(request, ['192.0.2.1']).pack()))
        resolver.doh_connections.put(connection)

        reply = resolver.query_doh(request, 'az-local')

        self.assertEqual(str(reply.rr[0].rdata), '192.0.2.1')
        self.assertTrue(connection.requests[0][0][1].startswith('/dns-query/az-local?dns='))
        self.assertIs(resolver.doh_connections.get_nowait(), connection)

    def test_stale_connection_is_closed_and_retry_uses_fresh_connection(self):
        request = DNSRecord.question('example.com', 'A')
        stale = FakeConnection(request_error=BrokenPipeError())
        another_stale = FakeConnection(request_error=BrokenPipeError())
        healthy = FakeConnection(FakeResponse(dns_reply(request, ['192.0.2.1']).pack()))
        resolver = self.make_resolver(connection_factory=Mock(return_value=healthy))
        resolver.doh_connections.put(another_stale)
        resolver.doh_connections.put(stale)

        reply = resolver.query_doh(request, 'az-local')

        self.assertEqual(str(reply.rr[0].rdata), '192.0.2.1')
        self.assertTrue(stale.closed)
        self.assertFalse(another_stale.closed)
        self.assertEqual(len(healthy.requests), 1)
        resolver.connection_factory.assert_called_once()

    def test_malformed_dns_response_is_closed_and_rejected(self):
        resolver = self.make_resolver()
        connection = FakeConnection(FakeResponse(b'not a dns packet'))
        resolver.doh_connections.put(connection)

        with self.assertRaises(dnsmap.DoHProtocolError):
            resolver.query_doh(DNSRecord.question('example.com', 'A'), 'az-local')

        self.assertTrue(connection.closed)

    def test_http_error_is_not_retried(self):
        connection = FakeConnection(FakeResponse(b'error', status=503))
        resolver = self.make_resolver(connection_factory=Mock())
        resolver.doh_connections.put(connection)

        with self.assertRaisesRegex(dnsmap.DoHResponseError, 'HTTP 503'):
            resolver.query_doh(DNSRecord.question('example.com', 'A'), 'az-local')

        self.assertEqual(len(connection.requests), 1)
        self.assertTrue(connection.closed)
        resolver.connection_factory.assert_not_called()

    def test_invalid_content_metadata_is_rejected(self):
        cases = (
            FakeResponse(b'data', content_type='text/plain'),
            FakeResponse(b'data', content_length='invalid'),
        )
        for response in cases:
            with self.subTest(response=response):
                resolver = self.make_resolver()
                connection = FakeConnection(response)
                resolver.doh_connections.put(connection)
                with self.assertRaises(dnsmap.DoHResponseError):
                    resolver.query_doh(DNSRecord.question('example.com', 'A'), 'az-local')
                self.assertTrue(connection.closed)

    def test_oversized_response_is_rejected(self):
        resolver = self.make_resolver()
        data = b'x' * (resolver.MAX_DOH_RESPONSE_SIZE + 1)
        connection = FakeConnection(FakeResponse(data))
        resolver.doh_connections.put(connection)

        with self.assertRaisesRegex(dnsmap.DoHResponseError, 'too large'):
            resolver.query_doh(DNSRecord.question('example.com', 'A'), 'az-local')

        self.assertTrue(connection.closed)

    def test_concurrent_requests_complete_without_socket_errors(self):
        request = DNSRecord.question('example.com', 'A')
        response_data = dns_reply(request, ['192.0.2.1']).pack()

        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def do_GET(self):
                self.send_response(200)
                self.send_header('Content-Type', 'application/dns-message')
                self.send_header('Content-Length', str(len(response_data)))
                self.end_headers()
                self.wfile.write(response_data)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        resolver = self.make_resolver(address=server.server_address[0],
                                      doh_port=server.server_address[1])
        try:
            with ThreadPoolExecutor(max_workers=10) as executor:
                replies = list(executor.map(
                    lambda _: resolver.query_doh(request, 'az-local'), range(100)
                ))
        finally:
            resolver.close()
            server.shutdown()
            server.server_close()

        self.assertEqual(len(replies), 100)
        self.assertTrue(all(str(reply.rr[0].rdata) == '192.0.2.1' for reply in replies))

    def test_close_closes_pool_and_database(self):
        resolver = self.make_resolver()
        connection = FakeConnection()
        resolver.doh_connections.put(connection)

        resolver.close()

        self.assertTrue(connection.closed)
        self.asn_database.close.assert_called()


class AsnListTests(ResolverTestCase):
    def test_list_parser_accepts_numbers_names_and_comments(self):
        self.asn_file.write_text(
            'AS13335 # Cloudflare\n13238\nTelegram Messenger, Inc.\n1337 Services GmbH\n/\\bg-?core\\b/\n\n',
            encoding='utf-8'
        )

        rules = dnsmap.ProxyResolver.load_asn_list(self.asn_file)

        self.assertEqual(rules.asn_rules, {13335: 'AS13335', 13238: '13238'})
        self.assertEqual(rules.substring_rules, [
            ('Telegram Messenger, Inc.', 'telegram messenger, inc.'),
            ('1337 Services GmbH', '1337 services gmbh'),
        ])
        self.assertEqual(rules.regex_rules[0][0], '/\\bg-?core\\b/')
        self.assertEqual(rules.regex_rules[0][1].pattern, '\\bg-?core\\b')

    def test_list_parser_combines_semicolon_separated_files(self):
        world_asn_file = Path(self.temp_directory.name) / 'asn-world.txt'
        self.asn_file.write_text('AS13335\nCloudflare\n', encoding='utf-8')
        world_asn_file.write_text('AS62041\nTelegram\n', encoding='utf-8')

        rules = dnsmap.ProxyResolver.load_asn_list(
            '{};{}'.format(self.asn_file, world_asn_file)
        )

        self.assertEqual(rules.asn_rules, {13335: 'AS13335', 62041: 'AS62041'})
        self.assertEqual(
            rules.substring_rules,
            [('Cloudflare', 'cloudflare'), ('Telegram', 'telegram')]
        )

    def test_organization_name_uses_case_insensitive_substring_match(self):
        resolver = self.make_resolver()
        resolver.asn_match_rules = dnsmap.AsnMatchRules(
            {},
            [dnsmap.ProxyResolver.organization_substring_rule('telegram')],
            []
        )
        self.asn_database.get.return_value = {
            'autonomous_system_number': 62041,
            'autonomous_system_organization': 'Telegram Messenger, Inc.',
        }

        self.assertTrue(resolver.is_blocked_asn('192.0.2.1'))
        self.output.assert_any_call(
            "ASN lookup for 192.0.2.1: {'autonomous_system_number': 62041, "
            "'autonomous_system_organization': 'Telegram Messenger, Inc.'}"
        )
        self.output.assert_any_call('ASN match for 192.0.2.1: rule: telegram')

    def test_asn_match_logs_matching_rule(self):
        resolver = self.make_resolver()
        resolver.asn_match_rules = dnsmap.AsnMatchRules({13335: 'AS13335'}, [], [])
        self.asn_database.get.return_value = {
            'autonomous_system_number': 13335,
            'autonomous_system_organization': 'Cloudflare, Inc.',
        }

        self.assertTrue(resolver.is_blocked_asn('192.0.2.1'))
        self.output.assert_any_call(
            "ASN lookup for 192.0.2.1: {'autonomous_system_number': 13335, "
            "'autonomous_system_organization': 'Cloudflare, Inc.'}"
        )
        self.output.assert_any_call('ASN match for 192.0.2.1: rule: AS13335')

    def test_empty_and_unspecified_addresses_skip_asn_lookup(self):
        resolver = self.make_resolver()

        for address in (None, '', '0.0.0.0'):
            with self.subTest(address=address):
                self.assertFalse(resolver.is_blocked_asn(address))

        self.asn_database.get.assert_not_called()

    def test_missing_asn_data_is_logged(self):
        resolver = self.make_resolver()
        self.asn_database.get.return_value = None

        self.assertFalse(resolver.is_blocked_asn('192.0.2.1'))

        self.output.assert_any_call('ASN lookup for 192.0.2.1: None')

    def test_empty_and_unspecified_addresses_skip_asn_lookup(self):
        resolver = self.make_resolver()

        for address in (None, '', '0.0.0.0'):
            with self.subTest(address=address):
                self.assertFalse(resolver.is_blocked_asn(address))

        self.asn_database.get.assert_not_called()

    def test_missing_asn_data_is_logged(self):
        resolver = self.make_resolver()
        self.asn_database.get.return_value = None

        self.assertFalse(resolver.is_blocked_asn('192.0.2.1'))

        self.output.assert_any_call('ASN data not found for 192.0.2.1')

    def test_plain_substring_does_not_normalize_punctuation(self):
        resolver = self.make_resolver()
        resolver.asn_match_rules = dnsmap.AsnMatchRules(
            {},
            [dnsmap.ProxyResolver.organization_substring_rule('gcore')],
            []
        )
        self.asn_database.get.return_value = {
            'autonomous_system_number': 199524,
            'autonomous_system_organization': 'G-Core Labs S.A.',
        }

        self.assertFalse(resolver.is_blocked_asn('192.0.2.1'))
        self.output.assert_any_call(
            "ASN lookup for 192.0.2.1: {'autonomous_system_number': 199524, "
            "'autonomous_system_organization': 'G-Core Labs S.A.'}"
        )

    def test_regex_organization_match_supports_word_boundaries(self):
        resolver = self.make_resolver()
        resolver.asn_match_rules = dnsmap.AsnMatchRules(
            {},
            [],
            [dnsmap.ProxyResolver.organization_regex_rule(r'/\bg-?core\b/')]
        )
        self.asn_database.get.return_value = {
            'autonomous_system_number': 199524,
            'autonomous_system_organization': 'G-Core Labs S.A.',
        }

        self.assertTrue(resolver.is_blocked_asn('192.0.2.1'))
        self.output.assert_any_call('ASN match for 192.0.2.1: rule: /\\bg-?core\\b/')

        self.asn_database.get.return_value = {
            'autonomous_system_number': 64500,
            'autonomous_system_organization': 'Edgecore Networks',
        }
        self.assertFalse(resolver.is_blocked_asn('192.0.2.2'))

    def test_regex_organization_match_is_case_insensitive_unicode(self):
        resolver = self.make_resolver()
        resolver.asn_match_rules = dnsmap.AsnMatchRules(
            {},
            [],
            [dnsmap.ProxyResolver.organization_regex_rule('/яндекс/')]
        )
        self.asn_database.get.return_value = {
            'autonomous_system_number': 13238,
            'autonomous_system_organization': 'Яндекс LLC',
        }

        self.assertTrue(resolver.is_blocked_asn('192.0.2.1'))
        self.output.assert_any_call('ASN match for 192.0.2.1: rule: /яндекс/')

    def test_line_without_closing_regex_delimiter_is_substring_rule(self):
        self.asn_file.write_text('/gcore\n', encoding='utf-8')

        rules = dnsmap.ProxyResolver.load_asn_list(self.asn_file)

        self.assertEqual(rules.substring_rules, [('/gcore', '/gcore')])
        self.assertEqual(rules.regex_rules, [])

    def test_invalid_regex_does_not_replace_existing_asn_list(self):
        resolver = self.make_resolver()
        old_rules = dnsmap.AsnMatchRules(
            {13335: 'AS13335'},
            [],
            [dnsmap.ProxyResolver.organization_regex_rule(r'/\bg-?core\b/')]
        )
        resolver.asn_match_rules = old_rules
        self.asn_file.write_text('AS13238\n/[/\n', encoding='utf-8')

        with self.assertRaises(dnsmap.re.error):
            resolver.reload_asn_list()

        self.assertIs(resolver.asn_match_rules, old_rules)

    def test_failed_reload_preserves_last_known_good(self):
        resolver = self.make_resolver()
        old_rules = dnsmap.AsnMatchRules({13335: 'AS13335'}, [], [])
        resolver.asn_match_rules = old_rules
        resolver.asn_file = '/missing/asn.txt'

        with self.assertRaises(FileNotFoundError):
            resolver.reload_asn_list()

        self.assertIs(resolver.asn_match_rules, old_rules)

    def test_successful_reload_atomically_replaces_sets(self):
        resolver = self.make_resolver()
        resolver.asn_match_rules = dnsmap.AsnMatchRules(
            {13335: 'AS13335'},
            [dnsmap.ProxyResolver.organization_substring_rule('Cloudflare')],
            []
        )
        self.asn_file.write_text('AS13238\nYandex\n/\\bg-?core\\b/\n', encoding='utf-8')

        resolver.reload_asn_list()

        self.assertEqual(resolver.asn_match_rules.asn_rules, {13238: 'AS13238'})
        self.assertEqual(resolver.asn_match_rules.substring_rules, [('Yandex', 'yandex')])
        self.assertEqual([rule[0] for rule in resolver.asn_match_rules.regex_rules], ['/\\bg-?core\\b/'])

    def test_signal_handler_reloads_immediately(self):
        resolver = self.make_resolver()
        self.asn_file.write_text('AS13238\nYandex\n', encoding='utf-8')
        with patch.object(dnsmap.os, 'write') as output:
            resolver.request_asn_reload(None, None)
        self.assertEqual(resolver.asn_match_rules.asn_rules, {13238: 'AS13238'})
        self.assertEqual(resolver.asn_match_rules.substring_rules, [('Yandex', 'yandex')])
        output.assert_called_once()

    def test_signal_handler_keeps_old_list_and_logs_reload_failure(self):
        resolver = self.make_resolver()
        old_rules = dnsmap.AsnMatchRules({13335: 'AS13335'}, [], [])
        resolver.asn_match_rules = old_rules
        resolver.asn_file = '/missing/asn.txt'
        with patch.object(dnsmap.os, 'write') as output:
            resolver.request_asn_reload(None, None)
        self.assertIs(resolver.asn_match_rules, old_rules)
        self.assertEqual(output.call_args.args[0], 2)


class ConditionalAsnTests(ResolverTestCase):
    def load_rules(self, text):
        self.asn_file.write_text(text, encoding='utf-8')
        resolver = self.make_resolver()
        self.asn_database.get.return_value = {
            'autonomous_system_number': 15169,
            'autonomous_system_organization': 'Google LLC',
        }
        return resolver

    def test_domain_requires_both_asn_and_hostname(self):
        resolver = self.load_rules('AS15169 domain:googlevideo.com\n')
        for hostname in ('googlevideo.com', 'RR1.googlevideo.COM.'):
            self.assertTrue(resolver.is_blocked_asn('192.0.2.1', hostname))
        for hostname in ('youtube.com', 'evilgooglevideo.com', 'googlevideo.com.example', ''):
            self.assertFalse(resolver.is_blocked_asn('192.0.2.1', hostname))
        self.asn_database.get.return_value['autonomous_system_number'] = 3216
        self.assertFalse(resolver.is_blocked_asn('192.0.2.1', 'rr1.googlevideo.com'))

    def test_idn_domain_rules_accept_unicode_and_punycode(self):
        for domain in ('пример.рф', 'ПРИМЕР.РФ.', 'xn--e1afmkfd.xn--p1ai'):
            with self.subTest(domain=domain):
                resolver = self.load_rules('AS15169 domain:' + domain + '\n')
                for hostname in ('пример.рф', 'видео.пример.рф',
                                 'xn--e1afmkfd.xn--p1ai'):
                    request = DNSRecord.parse(DNSRecord.question(hostname, 'A').pack())
                    self.assertTrue(resolver.is_blocked_asn(
                        '192.0.2.1', str(request.q.qname)))
                self.assertFalse(resolver.is_blocked_asn(
                    '192.0.2.1', 'evilxn--e1afmkfd.xn--p1ai'))

    def test_idna_validation_rejects_invalid_domains(self):
        resolver = self.load_rules('AS15169 domain:googlevideo.com\n')
        old_rules = resolver.asn_match_rules
        for domain in ('', '.', 'a..com', 'example.com..', '-example.com',
                       'example-.com', 'bad_name.com', '*.example.com',
                       'xn--.com', 'a' * 64 + '.com',
                       '.'.join(['a' * 63] * 4)):
            with self.subTest(domain=domain):
                self.asn_file.write_text('AS15169 domain:' + domain, encoding='utf-8')
                with self.assertRaises((ValueError, UnicodeError)):
                    resolver.reload_asn_list()
                self.assertIs(resolver.asn_match_rules, old_rules)

    def test_repeated_asn_rules_are_alternatives_and_regex_keeps_commas(self):
        resolver = self.load_rules(
            'AS15169 domain:youtube.com\n'
            '15169 regexp:^rr[0-9]{1,3}---sn-test\\.googlevideo\\.com$\n'
        )
        for hostname in ('www.youtube.com', 'RR12---sn-test.googlevideo.com.'):
            self.assertTrue(resolver.is_blocked_asn('192.0.2.1', hostname))
        for hostname in ('rr1234---sn-test.googlevideo.com', 'rr1---sn-other.googlevideo.com'):
            self.assertFalse(resolver.is_blocked_asn('192.0.2.1', hostname))

    def test_unrestricted_rule_remains_unrestricted_in_either_order(self):
        for lines in (
            'AS15169\nAS15169 domain:googlevideo.com\n',
            'AS15169 domain:googlevideo.com\nAS15169\n',
            'Google\nAS15169 domain:googlevideo.com\n',
        ):
            with self.subTest(lines=lines):
                resolver = self.load_rules(lines)
                self.assertTrue(resolver.is_blocked_asn('192.0.2.1', 'gmail.com'))

    def test_invalid_conditions_preserve_previous_rules_on_reload(self):
        resolver = self.load_rules('AS15169 domain:googlevideo.com\n')
        old_rules = resolver.asn_match_rules
        for condition in ('domain:', 'regexp:', 'regexp:[', 'regex:foo', 'Services GmbH',
                          'domain:googlevideo.com domain:youtube.com', 'unknown:value'):
            with self.subTest(condition=condition):
                self.asn_file.write_text('AS15169 ' + condition, encoding='utf-8')
                with self.assertRaises((ValueError, dnsmap.re.error)):
                    resolver.reload_asn_list()
                self.assertIs(resolver.asn_match_rules, old_rules)

    def filter_asn_rules(self, source, exclusions):
        scripts = Path(dnsmap.__file__).parent / 'scripts'

        def sanitize(text):
            return subprocess.run(
                ['awk', '-f', str(scripts / 'sanitize-asn-lists.awk')],
                input=text, text=True, capture_output=True, check=True,
            ).stdout

        excluded = Path(self.temp_directory.name) / 'exclude-asn.txt'
        excluded.write_text(sanitize(exclusions), encoding='utf-8')
        result = subprocess.run(
            ['grep', '-v', '-i', '-F', '-w', '-f', str(excluded)],
            input=sanitize(source), text=True, capture_output=True,
        )
        self.assertIn(result.returncode, (0, 1))
        return result.stdout.splitlines()

    def test_bare_asn_exclusion_removes_conditions_with_word_boundaries(self):
        source = ('AS15169 # Google\r\n'
                  'as15169\tdomain:googlevideo.com\n'
                  'AS15169 regexp:^rr[0-9]{1,3}\\.example$\n'
                  'AS151690 domain:googlevideo.com\nAS21395\nGoogle\n')
        for exclusion in (' AS15169 # excluded\r\n', 'as15169\n'):
            with self.subTest(exclusion=exclusion):
                self.assertEqual(self.filter_asn_rules(source, exclusion), [
                    'AS151690 domain:googlevideo.com', 'AS21395', 'Google',
                ])

    def test_asn_exclusions_use_the_written_number_format(self):
        source = 'AS15169 domain:googlevideo.com\n15169 domain:googlevideo.com\n'
        self.assertEqual(self.filter_asn_rules(source, 'AS15169\n'),
                         ['15169 domain:googlevideo.com'])
        self.assertEqual(self.filter_asn_rules(source, '15169\n'),
                         ['AS15169 domain:googlevideo.com'])

    def test_conditions_and_organizations_use_literal_word_matching(self):
        source = ('AS15169\nAS15169 domain:googlevideo.com\n'
                  'AS15169 domain:youtube.com\n'
                  'AS15169 regexp:^rr[0-9]{1,3}\\.example$\n'
                  '/cdn77|datacamp/\nCloudflare\nCloudflare Inc.\nNotCloudflare\n')
        self.assertEqual(self.filter_asn_rules(
            source,
            'as15169 DOMAIN:googlevideo.com # only this domain\n'
            'AS15169 regexp:^rr[0-9]{1,3}\\.example$\n'
            '/cdn77|datacamp/\ncloudflare\n',
        ), ['AS15169', 'AS15169 domain:youtube.com', 'NotCloudflare'])

    def test_empty_exclusions_preserve_all_rules(self):
        self.assertEqual(self.filter_asn_rules(
            'AS15169\nAS15169 domain:googlevideo.com\n', ' # comment\n\n',
        ), ['AS15169', 'AS15169 domain:googlevideo.com'])

    def test_sanitized_rules_reach_dns_resolution_without_widening(self):
        script = Path(dnsmap.__file__).parent / 'scripts/sanitize-asn-lists.awk'
        source = (' # comment\r\n AS15169 domain:googlevideo.com # Google\r\n'
                  'AS15169 regexp:^rr[0-9]{1,3}\\.example$\n'
                  'Telegram Messenger, Inc. # legacy name\n')
        sanitized = subprocess.run(['awk', '-f', str(script)], input=source,
                                   text=True, capture_output=True, check=True).stdout
        self.assertIn('Telegram Messenger, Inc.\n', sanitized)
        resolver = self.load_rules(sanitized)
        self.assertEqual(resolver.asn_match_rules.asn_rules, {})
        self.assertEqual(len(resolver.asn_match_rules.domain_rules), 2)
        for hostname, should_map in (('rr1.googlevideo.com', True), ('gmail.com', False)):
            with self.subTest(hostname=hostname):
                request = DNSRecord.question(hostname, 'A')
                filtered_reply = dns_reply(request, rcode=RCODE.REFUSED)
                resolved_reply = dns_reply(request, ['192.0.2.1'])
                # Match the original query name, even when its address belongs to a CNAME target.
                resolved_reply.rr[0].rname = 'cdn.example.net'
                resolver.query_doh = Mock(side_effect=[filtered_reply, resolved_reply])
                reply = resolver.resolve(request, Mock())
                if should_map:
                    self.assertEqual(str(reply.rr[0].rdata), '14.16.0.2')
                    self.assertEqual(str(reply.rr[0].rname), hostname + '.')
                else:
                    self.assertIs(reply, filtered_reply)


class MappingTests(ResolverTestCase):
    class TrackingDict(dict):
        def __init__(self):
            super().__init__()
            self.was_cleared = False

        def clear(self):
            self.was_cleared = True
            super().clear()

    def test_range_must_leave_an_address_after_dns_reservation(self):
        with self.assertRaisesRegex(ValueError, 'no addresses available'):
            self.make_resolver(iprange='14.16.0.1/32')

    def test_iptables_failure_does_not_commit_and_recycles_address(self):
        self.iptables_runner.return_value = Mock(returncode=1, stderr='failed')
        resolver = self.make_resolver()

        self.assertFalse(resolver.add_mapping('192.0.2.1'))

        self.assertEqual(resolver.ipmap, {})
        self.assertEqual(resolver.unassigned_addresses[0], '14.16.0.2')

    def test_iptables_success_commits_mapping(self):
        resolver = self.make_resolver()
        resolver.pending_mappings = self.TrackingDict()

        self.assertEqual(resolver.add_mapping('192.0.2.1'), '14.16.0.2')

        self.assertEqual(resolver.get_mapping('192.0.2.1'), '14.16.0.2')
        self.assertTrue(resolver.pending_mappings.was_cleared)
        command = self.iptables_runner.call_args.args[0]
        self.assertEqual(command, ['iptables-restore', '--wait', '--noflush'])
        self.assertIn(
            '-A dnsmap -d 14.16.0.2 -j DNAT --to-destination 192.0.2.1',
            self.iptables_runner.call_args.kwargs['input'],
        )

    def test_concurrent_mappings_are_applied_in_one_batch(self):
        resolver = self.make_resolver(mapping_batch_delay=0.05)
        barrier = threading.Barrier(3)

        def add_mapping(address):
            barrier.wait()
            return resolver.add_mapping(address)

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(add_mapping, '192.0.2.1'),
                executor.submit(add_mapping, '192.0.2.2'),
            ]
            barrier.wait()
            self.assertEqual(
                {future.result() for future in futures},
                {'14.16.0.2', '14.16.0.3'},
            )

        self.iptables_runner.assert_called_once()
        rules = self.iptables_runner.call_args.kwargs['input']
        self.assertIn('--to-destination 192.0.2.1', rules)
        self.assertIn('--to-destination 192.0.2.2', rules)

    def test_concurrent_duplicate_mapping_is_only_added_once(self):
        resolver = self.make_resolver(mapping_batch_delay=0.05)
        barrier = threading.Barrier(3)

        def add_mapping():
            barrier.wait()
            return resolver.add_mapping('192.0.2.1')

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(add_mapping) for _ in range(2)]
            barrier.wait()
            self.assertEqual(
                [future.result() for future in futures],
                ['14.16.0.2', '14.16.0.2'],
            )

        rules = self.iptables_runner.call_args.kwargs['input']
        self.assertEqual(rules.count('--to-destination 192.0.2.1'), 1)

    def test_exhausted_range_flushes_old_mappings_and_starts_over(self):
        resolver = self.make_resolver(iprange='14.16.0.0/30')

        self.assertEqual(resolver.add_mapping('192.0.2.1'), '14.16.0.2')
        self.assertEqual(resolver.add_mapping('192.0.2.2'), '14.16.0.2')

        self.assertEqual(resolver.ipmap, {'192.0.2.2': '14.16.0.2'})
        commands = [call.args[0] for call in self.iptables_runner.call_args_list]
        self.assertEqual(commands[1], ['iptables', '-w', '-t', 'nat', '-F', 'dnsmap'])
        self.assertIn(
            '--to-destination 192.0.2.2',
            self.iptables_runner.call_args_list[2].kwargs['input'],
        )

    def test_batch_is_not_partially_allocated_when_range_is_exhausted(self):
        resolver = self.make_resolver(iprange='14.16.0.0/29')
        for index in range(4):
            resolver.add_mapping('192.0.2.{}'.format(index + 1))

        mappings = resolver.add_mappings(['192.0.2.10', '192.0.2.11'])

        self.assertEqual(mappings, {
            '192.0.2.10': '14.16.0.2',
            '192.0.2.11': '14.16.0.3',
        })
        self.assertEqual(resolver.ipmap, mappings)
        commands = [call.args[0] for call in self.iptables_runner.call_args_list]
        self.assertEqual(commands[-2], ['iptables', '-w', '-t', 'nat', '-F', 'dnsmap'])
        rules = self.iptables_runner.call_args_list[-1].kwargs['input']
        self.assertIn('--to-destination 192.0.2.10', rules)
        self.assertIn('--to-destination 192.0.2.11', rules)

    def test_mapping_is_rejected_after_resolver_stops(self):
        resolver = self.make_resolver()
        resolver.close()

        self.assertFalse(resolver.add_mapping('192.0.2.1'))
        self.iptables_runner.assert_not_called()

    def test_failed_flush_preserves_old_mappings(self):
        def run_iptables(command, **kwargs):
            if '-F' in command:
                return Mock(returncode=1, stderr='flush failed')
            return Mock(returncode=0, stderr='')

        self.iptables_runner.side_effect = run_iptables
        resolver = self.make_resolver(iprange='14.16.0.0/30')

        self.assertEqual(resolver.add_mapping('192.0.2.1'), '14.16.0.2')
        self.assertFalse(resolver.add_mapping('192.0.2.2'))

        self.assertEqual(resolver.ipmap, {'192.0.2.1': '14.16.0.2'})
        self.assertEqual(list(resolver.unassigned_addresses), [])


class ResolverContractTests(ResolverTestCase):
    def resolver_with_replies(self, replies, asn_match=False):
        resolver = self.make_resolver()
        resolver.query_doh = Mock(side_effect=replies)
        resolver.is_blocked_asn = Mock(return_value=asn_match)
        resolver.add_mappings = Mock(side_effect=lambda addresses: {
            address: '14.16.0.{}'.format(index + 2)
            for index, address in enumerate(addresses)
        })
        return resolver

    def test_filtered_a_answer_is_mapped_without_asn_lookup(self):
        request = DNSRecord.question('example.com', 'A')
        resolver = self.resolver_with_replies([dns_reply(request, ['192.0.2.1'])])

        reply = resolver.resolve(request, Mock())

        self.assertEqual(str(reply.rr[0].rdata), '14.16.0.2')
        resolver.is_blocked_asn.assert_not_called()

    def test_refused_without_asn_match_is_preserved(self):
        request = DNSRecord.question('example.com', 'A')
        resolver = self.resolver_with_replies([
            dns_reply(request, rcode=RCODE.REFUSED),
            dns_reply(request, ['192.0.2.1']),
        ])

        reply = resolver.resolve(request, Mock())

        self.assertEqual(reply.header.rcode, RCODE.REFUSED)
        resolver.add_mappings.assert_not_called()

    def test_resolver_servfail_is_returned_without_asn_lookup(self):
        request = DNSRecord.question('example.com', 'A')
        resolver = self.resolver_with_replies([
            dns_reply(request, rcode=RCODE.REFUSED),
            dns_reply(request, ['192.0.2.1'], rcode=RCODE.SERVFAIL),
        ], asn_match=True)

        reply = resolver.resolve(request, Mock())

        self.assertEqual(reply.header.rcode, RCODE.SERVFAIL)
        resolver.is_blocked_asn.assert_not_called()
        resolver.add_mappings.assert_not_called()

    def test_upstream_failure_does_not_trigger_asn_lookup(self):
        for qtype in ('A', 'HTTPS'):
            for timeout in (False, True):
                with self.subTest(qtype=qtype, timeout=timeout):
                    request = DNSRecord.question('example.com', qtype)
                    resolver = self.resolver_with_replies([
                        TimeoutError('DoH timeout') if timeout else dns_reply(request, rcode=RCODE.SERVFAIL),
                    ])
                    resolver.log_processing_error = Mock()

                    reply = resolver.resolve(request, Mock())

                    self.assertEqual(reply.header.rcode, RCODE.SERVFAIL)
                    resolver.query_doh.assert_called_once_with(request, 'az-local')
                    resolver.is_blocked_asn.assert_not_called()

    def test_https_asn_lookup_failure_is_preserved(self):
        request = DNSRecord.question('example.com', 'HTTPS')
        addresses = DNSRecord.question('example.com', 'A')
        resolver = self.resolver_with_replies([
            dns_reply(request, rcode=RCODE.REFUSED),
            dns_reply(addresses, rcode=RCODE.SERVFAIL),
        ])

        reply = resolver.resolve(request, Mock())

        self.assertEqual(reply.header.rcode, RCODE.SERVFAIL)
        self.assertEqual(reply.q.qtype, QTYPE.HTTPS)
        resolver.is_blocked_asn.assert_not_called()

    def test_empty_resolver_answer_preserves_filtered_reply(self):
        request = DNSRecord.question('empty.example', 'A')
        filtered_reply = dns_reply(request, rcode=RCODE.REFUSED)
        resolved_reply = dns_reply(request)
        resolver = self.resolver_with_replies([
            filtered_reply,
            resolved_reply,
        ], asn_match=True)

        reply = resolver.resolve(request, Mock())

        self.assertIs(reply, filtered_reply)
        self.assertEqual(reply.header.rcode, RCODE.REFUSED)
        resolver.is_blocked_asn.assert_not_called()
        resolver.add_mappings.assert_not_called()

    def test_one_asn_match_maps_all_resolved_addresses(self):
        request = DNSRecord.question('example.com', 'A')
        resolver = self.resolver_with_replies([
            dns_reply(request, rcode=RCODE.REFUSED),
            dns_reply(request, ['192.0.2.1', '192.0.2.2']),
        ])
        resolver.is_blocked_asn.side_effect = [False, True]

        reply = resolver.resolve(request, Mock())

        self.assertEqual([str(record.rdata) for record in reply.rr], ['14.16.0.2', '14.16.0.3'])
        resolver.add_mappings.assert_called_once_with(['192.0.2.1', '192.0.2.2'])

    def test_nxdomain_is_preserved(self):
        request = DNSRecord.question('missing.example', 'A')
        resolver = self.resolver_with_replies([dns_reply(request, rcode=RCODE.NXDOMAIN)])

        reply = resolver.resolve(request, Mock())

        self.assertEqual(reply.header.rcode, RCODE.NXDOMAIN)
        resolver.add_mappings.assert_not_called()

    def test_empty_noerror_answer_is_preserved(self):
        request = DNSRecord.question('empty.example', 'A')
        resolver = self.resolver_with_replies([dns_reply(request)])

        reply = resolver.resolve(request, Mock())

        self.assertEqual(reply.header.rcode, RCODE.NOERROR)
        self.assertEqual(reply.rr, [])
        resolver.add_mappings.assert_not_called()

    def test_answer_without_ipv4_address_is_preserved(self):
        request = DNSRecord.question('alias.example', 'A')
        upstream_reply = dns_reply(request)
        upstream_reply.add_answer(RR(
            request.q.qname,
            QTYPE.CNAME,
            rdata=CNAME('target.example'),
        ))
        resolver = self.resolver_with_replies([upstream_reply])

        reply = resolver.resolve(request, Mock())

        self.assertIs(reply, upstream_reply)
        self.assertEqual(reply.rr[0].rtype, QTYPE.CNAME)
        resolver.add_mappings.assert_not_called()

    def test_aaaa_is_suppressed(self):
        request = DNSRecord.question('example.com', 'AAAA')
        resolver = self.resolver_with_replies([dns_reply(request)])
        reply = resolver.resolve(request, Mock())
        self.assertEqual(reply.header.rcode, RCODE.NOERROR)
        self.assertEqual(reply.rr, [])

    def test_svcb_preserves_non_address_params_and_respects_asn_filter(self):
        request = DNSRecord.question('video.example', 'SVCB')
        upstream = request.reply()
        upstream.add_answer(RR(request.q.qname, QTYPE.SVCB, rdata=HTTPS.fromZone([
            '1', '.', 'alpn=h2', 'port=8443', 'ipv6hint=2001:db8::10',
        ])))
        addresses = dns_reply(DNSRecord.question('video.example'), ['192.0.2.1'])
        for match in (True, False):
            with self.subTest(match=match):
                resolver = self.resolver_with_replies([
                    dns_reply(request, rcode=RCODE.REFUSED), addresses, DNSRecord.parse(upstream.pack()),
                ], asn_match=match)
                reply = resolver.resolve(request, Mock())
                self.assertEqual(reply.header.rcode, RCODE.NOERROR if match else RCODE.REFUSED)
                self.assertEqual(reply.q.qtype, QTYPE.SVCB)
                expected = HTTPS.fromZone(['1', '.', 'alpn=h2', 'port=8443'])
                records = DNSRecord.parse(reply.pack()).rr
                self.assertEqual([rr.rdata.params for rr in records], [expected.params] if match else [])
                self.assertEqual(resolver.query_doh.call_count, 3 if match else 2)

    def test_https_keeps_alias_target_and_alpn_and_removes_addresses(self):
        request = DNSRecord.question('video.example', 'HTTPS')
        upstream = request.reply()
        upstream.header.ad = 1
        upstream.add_answer(
            RR('video.example', QTYPE.CNAME, rdata=CNAME('canonical.example')),
            RR('canonical.example', QTYPE.HTTPS, ttl=300, rdata=HTTPS.fromZone([
                '1', 'edge.example.', 'mandatory=alpn', 'alpn=h3,h2',
                'port=8443', 'ipv4hint=192.0.2.10', 'ipv6hint=2001:db8::10',
            ])),
            RR('edge.example', QTYPE.A, rdata=A('192.0.2.10')),
        )
        upstream.add_ar(
            RR('edge.example', QTYPE.A, rdata=A('192.0.2.10')),
            RR('edge.example', QTYPE.AAAA, rdata=AAAA('2001:db8::10')),
        )
        resolver = self.resolver_with_replies([DNSRecord.parse(upstream.pack())])

        reply = DNSRecord.parse(resolver.resolve(request, Mock()).pack())

        self.assertEqual([rr.rtype for rr in reply.rr], [QTYPE.CNAME, QTYPE.HTTPS])
        self.assertEqual(str(reply.rr[1].rdata), '1 edge.example. mandatory=alpn alpn=h3,h2 port=8443')
        self.assertEqual(reply.rr[1].ttl, 300)
        self.assertEqual(reply.ar, [])
        self.assertFalse(reply.header.ad)
        resolver.is_blocked_asn.assert_not_called()
        resolver.add_mappings.assert_not_called()

    def test_https_skips_records_with_mandatory_address_hints(self):
        request = DNSRecord.question('video.example', 'HTTPS')
        blocked = [
            RR(request.q.qname, QTYPE.HTTPS, rdata=HTTPS.fromZone(['1', '.', *params]))
            for params in (
                ['mandatory=ipv4hint', 'ipv4hint=192.0.2.10'],
                ['mandatory=alpn,ipv6hint', 'alpn=h3', 'ipv6hint=2001:db8::10'],
            )
        ]
        allowed = RR(request.q.qname, QTYPE.HTTPS, rdata=HTTPS.fromZone(['2', '.', 'alpn=h3']))
        for expected in ([], [allowed]):
            with self.subTest(expected=expected):
                upstream = request.reply()
                upstream.add_answer(*blocked, *expected)
                resolver = self.resolver_with_replies([upstream])
                reply = resolver.resolve(request, Mock())
                self.assertEqual(reply.header.rcode, RCODE.NOERROR)
                self.assertEqual(reply.rr, expected)

    def test_https_with_matching_asn_returns_filtered_answer(self):
        request = DNSRecord.question('video.example', 'HTTPS')
        address_request = DNSRecord.question('video.example', 'A')
        https_reply = request.reply()
        https_reply.add_answer(RR(request.q.qname, QTYPE.HTTPS, rdata=HTTPS.fromZone([
            '1', '.', 'alpn=h3', 'ipv4hint=192.0.2.2',
        ])))
        resolver = self.resolver_with_replies([
            dns_reply(request, rcode=RCODE.REFUSED),
            dns_reply(address_request, ['192.0.2.1', '192.0.2.2']),
            https_reply,
        ])
        resolver.is_blocked_asn.side_effect = [False, True]

        reply = resolver.resolve(request, Mock())

        self.assertEqual(reply.header.rcode, RCODE.NOERROR)
        self.assertEqual(str(reply.rr[0].rdata), '1 . alpn=h3')
        calls = resolver.query_doh.call_args_list
        self.assertEqual([(call.args[0].q.qtype, call.args[1]) for call in calls], [
            (QTYPE.HTTPS, 'az-local'), (QTYPE.A, 'az-resolver'), (QTYPE.HTTPS, 'az-resolver'),
        ])
        self.assertEqual([call.args[0].q.qname for call in calls], [request.q.qname] * 3)
        self.assertEqual([call.args for call in resolver.is_blocked_asn.call_args_list], [
            ('192.0.2.1', 'video.example.'), ('192.0.2.2', 'video.example.'),
        ])
        resolver.add_mappings.assert_not_called()

    def test_https_without_matching_asn_preserves_refused(self):
        request = DNSRecord.question('video.example', 'HTTPS')
        address_request = DNSRecord.question('video.example', 'A')
        for address_reply in (
            dns_reply(address_request, ['192.0.2.1']),
            dns_reply(address_request),
            dns_reply(address_request, rcode=RCODE.NXDOMAIN),
        ):
            with self.subTest(address_reply=address_reply):
                resolver = self.resolver_with_replies([
                    dns_reply(request, rcode=RCODE.REFUSED),
                    address_reply,
                ])

                reply = resolver.resolve(request, Mock())

                self.assertEqual(reply.header.rcode, RCODE.REFUSED)
                self.assertEqual(reply.q.qtype, QTYPE.HTTPS)
                self.assertEqual(resolver.query_doh.call_count, 2)
                resolver.add_mappings.assert_not_called()

    def test_mmdb_exception_returns_servfail(self):
        request = DNSRecord.question('example.com', 'A')
        resolver = self.resolver_with_replies([
            dns_reply(request, rcode=RCODE.REFUSED),
            dns_reply(request, ['192.0.2.1']),
        ])
        resolver.is_blocked_asn.side_effect = RuntimeError('MMDB failed')
        resolver.log_processing_error = Mock()

        reply = resolver.resolve(request, Mock())

        self.assertEqual(reply.header.rcode, RCODE.SERVFAIL)
        resolver.log_processing_error.assert_called_once()

    def test_error_logging_is_rate_limited(self):
        resolver = self.make_resolver()
        with patch.object(dnsmap.time, 'monotonic', return_value=10), \
                patch('builtins.print') as output, \
                patch.object(dnsmap.traceback, 'print_exc') as print_traceback:
            resolver.log_processing_error(RuntimeError('first'))
            resolver.log_processing_error(RuntimeError('second'))

        output.assert_called_once()
        print_traceback.assert_called_once()
        self.assertEqual(resolver.suppressed_errors, 1)


class TundraTests(ResolverTestCase):
    def setUp(self):
        super().setUp()
        self.path = str(Path(self.temp_directory.name) / 'tundra.sock')
        self.a = DNSRecord.question('example.com', 'A')
        self.aaaa = DNSRecord.question('example.com', 'AAAA')

    def resolve_a(self, resolver, *replies, asn_match=False, carrier='1'):
        for reply in replies:
            if isinstance(reply, DNSRecord):
                reply.header.id = 9999
        self.a.header.id = 42424
        resolver.query_doh = Mock(side_effect=replies)
        resolver.is_blocked_asn = Mock(return_value=asn_match)
        with patch('builtins.open', mock_open(read_data=carrier)):
            result = DNSRecord.parse(resolver.resolve(self.a, Mock()).pack())

        self.assertEqual(result.header.id, 42424)
        self.assertEqual(result.q.qtype, QTYPE.A)
        self.assertEqual(result.q.qname, self.a.q.qname)
        calls = resolver.query_doh.call_args_list
        self.assertEqual(len(calls), len(replies))
        for index, (call, reply) in enumerate(zip(calls, replies)):
            query, client_id = call.args
            self.assertEqual(client_id, 'az-resolver' if index else 'az-local')
            self.assertEqual(query.q.qname, self.a.q.qname)
            self.assertEqual(query.q.qtype, reply.q.qtype if isinstance(reply, DNSRecord) else QTYPE.AAAA)
        return result

    def test_ipv6_preferred_after_domain_or_asn_selection(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        for refused in (False, True):
            for addresses in ([], ['192.0.2.1']):
                with self.subTest(refused=refused, addresses=addresses):
                    replies = [dns_reply(self.a, addresses), dns_reply(self.aaaa, ['2001:db8::1'])]
                    if refused:
                        replies.insert(0, dns_reply(self.a, rcode=RCODE.REFUSED))
                    reply = self.resolve_a(resolver, *replies, asn_match=True)
                    self.assertEqual(resolver.is_blocked_asn.called, refused and bool(addresses))
                    self.assertEqual(reply.header.rcode, RCODE.NOERROR)
                    expected = [(QTYPE.A, '14.16.0.2', 300)]
                    if addresses:
                        expected.append((QTYPE.A, '14.16.0.3', 300))
                    self.assertEqual([(rr.rtype, str(rr.rdata), rr.ttl) for rr in reply.rr], expected)
                    self.assertEqual(resolver.siit_by_vip, {'14.16.0.2': '2001:db8::1'})

    def test_interleave_unique_targets_in_one_batch(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        v6 = ['2001:db8::1', '2001:db8::2', '2001:db8::3']
        v4 = ['192.0.2.1', '192.0.2.2']
        for a, aaaa, expected in (
            (v4, [v6[0]] + v6, [v6[0], v4[0], v6[1], v4[1], v6[2]]),
            (v4[::-1], v6[1:2], [v6[1], v4[1], v4[0]]),
        ):
            reply = self.resolve_a(resolver, dns_reply(self.a, a), dns_reply(self.aaaa, aaaa))
            self.assertEqual([str(rr.rdata) for rr in reply.rr], [resolver.ipmap[ip] for ip in expected])
        self.iptables_runner.assert_called_once()

    def test_unlisted_domain_preserves_refused_without_aaaa_lookup(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        reply = self.resolve_a(resolver, dns_reply(self.a, rcode=RCODE.REFUSED),
                               dns_reply(self.a, ['192.0.2.1']))
        self.assertEqual(reply.header.rcode, RCODE.REFUSED)
        self.iptables_runner.assert_not_called()

    def test_ipv4_fallback_when_aaaa_missing_or_failed(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        non_global = dns_reply(self.aaaa, ['::', '::1', '::ffff:c000:201', 'fd00::1', 'fe80::1', 'ff02::1'])
        for answer in (non_global, dns_reply(self.aaaa), dns_reply(self.aaaa, rcode=RCODE.SERVFAIL),
                       TimeoutError()):
            with self.subTest(answer=answer):
                reply = self.resolve_a(resolver, dns_reply(self.a, ['192.0.2.1']), answer)
                self.assertEqual(str(reply.rr[0].rdata), '14.16.0.2')
                self.assertEqual(resolver.ipmap, {'192.0.2.1': '14.16.0.2'})

    def test_upstream_empty_and_error_answers(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        for rcode in (RCODE.NOERROR, RCODE.SERVFAIL, RCODE.NXDOMAIN):
            with self.subTest(rcode=rcode):
                replies = [dns_reply(self.a, rcode=rcode)]
                if rcode == RCODE.NOERROR:
                    replies.append(dns_reply(self.aaaa))
                reply = self.resolve_a(resolver, *replies)
                self.assertEqual(reply.header.rcode, rcode)
                self.assertEqual(reply.rr, [])
        self.iptables_runner.assert_not_called()

    def test_invalid_tundra_socket_fails_startup(self):
        with self.assertRaisesRegex(RuntimeError, 'Cannot initialize Tundra socket'):
            self.make_resolver(tundra_socket=str(self.asn_file))

    def test_no_internal_aaaa_query_without_tundra(self):
        for path, carrier in ((None, '1'), (self.path, '0')):
            with self.subTest(path=path, carrier=carrier):
                resolver = self.make_resolver(tundra_socket=path)
                reply = self.resolve_a(resolver, dns_reply(self.a, ['192.0.2.1']), carrier=carrier)
                self.assertEqual(str(reply.rr[0].rdata), '14.16.0.2')
                reply = self.resolve_a(resolver, dns_reply(self.a), carrier=carrier)
                self.assertEqual(reply.header.rcode, RCODE.NOERROR)
                self.assertEqual(reply.rr, [])
                reply = self.resolve_a(resolver, dns_reply(self.a, rcode=RCODE.REFUSED),
                                       dns_reply(self.a), carrier=carrier)
                self.assertEqual(reply.header.rcode, RCODE.REFUSED)

    def test_missing_tun_is_unavailable(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        with patch('builtins.open', side_effect=FileNotFoundError):
            self.assertFalse(resolver._is_tundra_ready())

    def test_aaaa_client_request_never_reaches_upstream(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        resolver.query_doh = Mock()
        reply = resolver.resolve(self.aaaa, Mock())
        self.assertEqual(reply.header.rcode, RCODE.NOERROR)
        self.assertEqual(reply.rr, [])
        resolver.query_doh.assert_not_called()

    def test_all_unique_addresses_are_returned_in_order(self):
        resolver = self.make_resolver(tundra_socket=self.path, iprange='14.16.0.0/27')
        for prefix in ('2001:db8::', '192.0.2.'):
            targets = [prefix + str(i) for i in range(1, 9)]
            records = [targets[0]] + targets
            ipv6 = ':' in prefix
            reply = self.resolve_a(resolver, dns_reply(self.a, [] if ipv6 else records),
                                   dns_reply(self.aaaa, ['::1'] + records if ipv6 else []))
            self.assertEqual([str(rr.rdata) for rr in reply.rr], [resolver.ipmap[ip] for ip in targets])
        self.assertEqual(self.iptables_runner.call_count, 2)

    def test_failed_siit_rule_falls_back_only_if_a_exists(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        failed = Mock(returncode=1, stderr='failed')
        self.iptables_runner.side_effect = [failed, failed, Mock(returncode=0)]
        reply = self.resolve_a(resolver, dns_reply(self.a), dns_reply(self.aaaa, ['2001:db8::1']))
        self.assertEqual(reply.header.rcode, RCODE.SERVFAIL)
        reply = self.resolve_a(resolver, dns_reply(self.a, ['192.0.2.1']),
                               dns_reply(self.aaaa, ['2001:db8::1']))
        self.assertEqual([str(rr.rdata) for rr in reply.rr], [resolver.ipmap['192.0.2.1']])
        self.assertEqual(resolver.siit_by_vip, {})

    def test_failed_dnat_still_returns_siit(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        failed = Mock(returncode=1, stderr='failed')
        self.iptables_runner.side_effect = [failed, failed, Mock(returncode=0)]
        reply = self.resolve_a(resolver, dns_reply(self.a, ['192.0.2.1']),
                               dns_reply(self.aaaa, ['2001:db8::1']))
        self.assertEqual([str(rr.rdata) for rr in reply.rr], [resolver.ipmap['2001:db8::1']])
        self.assertNotIn('192.0.2.1', resolver.ipmap)

    def test_shared_pool_resets_in_both_directions(self):
        resolver = self.make_resolver(tundra_socket=self.path, iprange='14.16.0.0/30')
        self.assertEqual(resolver.add_mapping('192.0.2.1'), '14.16.0.2')
        oversized = dns_reply(self.aaaa, ['2001:db8::1', '2001:db8::2'])
        reply = self.resolve_a(resolver, dns_reply(self.a, ['192.0.2.1']), oversized)
        self.assertEqual(str(reply.rr[0].rdata), '14.16.0.2')
        self.assertEqual(resolver.ipmap, {'192.0.2.1': '14.16.0.2'})
        answer = dns_reply(self.aaaa, ['2001:db8::1'])
        reply = self.resolve_a(resolver, dns_reply(self.a), answer)
        self.assertEqual([str(rr.rdata) for rr in reply.rr], ['14.16.0.2'])
        self.assertEqual(resolver.ipmap, {'2001:db8::1': '14.16.0.2'})
        self.assertEqual(resolver.siit_by_vip, {'14.16.0.2': '2001:db8::1'})
        self.assertEqual(resolver.add_mapping('192.0.2.2'), '14.16.0.2')
        self.assertEqual(resolver.siit_by_vip, {})
        self.assertEqual(resolver.ipmap, {'192.0.2.2': '14.16.0.2'})

    def test_mixed_batch_round_trip(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        resolver.add_mappings(['192.0.2.1', '2001:db8::1'])
        rules = self.iptables_runner.call_args.kwargs['input']
        dnat = '-A dnsmap -d 14.16.0.2 -j DNAT --to-destination 192.0.2.1'
        siit = '-A dnsmap -d {} -m comment --comment "dnsmap:siit:v1:{}" -j RETURN'
        self.assertEqual(rules.splitlines(), ['*nat', dnat, siit.format('14.16.0.3', '2001:db8::1'), 'COMMIT'])
        resolver.close()

        # iptables -S includes /32. Reserve invalid VIPs without publishing them.
        saved = '\n'.join([
            dnat, siit.format('14.16.0.3/32', '2001:0db8:0:0:0:0:0:1'),
            siit.format('14.16.0.4/32', 'broken'),
            siit.format('14.16.0.5/32', 'fd00::1'),
        ])
        with patch.object(subprocess, 'check_output', return_value=saved):
            restored = self.make_resolver(tundra_socket=self.path, load_existing_mappings=True)
        self.assertEqual(restored.ipmap, resolver.ipmap)
        self.assertEqual(restored.siit_by_vip, resolver.siit_by_vip)
        self.assertEqual(list(restored.unassigned_addresses), ['14.16.0.6'])
        self.iptables_runner.assert_called_once()

    def test_concurrent_domains_share_one_siit_binding(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        barrier = threading.Barrier(2, timeout=3)

        def query(request, client_id):
            if request.q.qtype == QTYPE.A:
                return dns_reply(request)
            barrier.wait()
            return dns_reply(request, ['2001:db8::1'])

        resolver.query_doh = query
        with patch.object(resolver, '_is_tundra_ready', return_value=True), ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(lambda name: resolver.resolve(DNSRecord.question(name), Mock()),
                                    ['first.example', 'second.example']))
        self.assertEqual([str(reply.rr[0].rdata) for reply in replies], ['14.16.0.2'] * 2)
        self.iptables_runner.assert_called_once()

    def test_tundra_socket_translates_packets_and_quoted_icmp_headers(self):
        resolver = self.make_resolver(tundra_socket=self.path)
        client, encoded = '10.1.166.5', 'fd64::a01:a605'
        vip, target = '14.16.0.2', '2001:db8::1'
        resolver.add_mapping(target)

        # Encode independently of dnsmap. The IPv4 address occupies the first four bytes.
        def packet(flags, src, dst, ttl=0):
            return struct.pack('!2sBBI16s16s', b'T\x01', flags, ttl, 12345,
                               ip_address(src).packed, ip_address(dst).packed)

        ttl = dnsmap.TUNDRA_CACHE_LIFETIME
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(3)
            sock.connect(self.path)
            with sock.makefile('rb') as stream:
                for kind, src, dst, expected in (
                    (1, client, vip, packet(0x81, encoded, target, ttl)),
                    (2, vip, client, packet(0x82, target, encoded, ttl)),
                    (3, target, encoded, packet(0x83, vip, client, ttl)),
                    (4, encoded, target, packet(0x84, client, vip, ttl)),
                    (3, '2001:db8::ff', encoded, packet(0x83, '14.16.0.0', client)),
                    (1, client, '14.16.0.99', packet(0xc1, '::', '::')),
                    (2, '14.16.0.99', client, packet(0xc2, '::', '::')),
                    (3, target, '2001:db8::ff', packet(0xc3, '::', '::')),
                    (4, encoded, '2001:db8::ff', packet(0xc4, '::', '::')),
                ):
                    with self.subTest(kind=kind, src=src, dst=dst):
                        sock.sendall(packet(kind, src, dst))
                        self.assertEqual(stream.read(40), expected)
                for bad in (bytes(40), packet(0x81, client, vip), packet(1, client, vip, ttl=1)):
                    sock.sendall(bad)
                    self.assertEqual(stream.read(40)[2] & 0xc0, 0xc0)


if __name__ == '__main__':
    unittest.main()
