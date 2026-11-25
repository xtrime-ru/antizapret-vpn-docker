#!/usr/bin/env -S python3 -u
# -*- coding: utf-8 -*-

from __future__ import print_function

import atexit, base64, http.client, os, queue, re, signal, socket, struct, subprocess, threading, time, traceback
from urllib.parse import quote

from collections import deque, namedtuple
from copy import copy
from grp import getgrnam
from ipaddress import IPv4Address, IPv4Network, IPv6Address, IPv6Network
from itertools import zip_longest
from pathlib import Path
from socketserver import StreamRequestHandler, ThreadingUnixStreamServer

import idna
import maxminddb

from dnslib import DNSQuestion, DNSRecord, RCODE, QTYPE, A, HTTPS, RR, RDMAP
from dnslib.server import DNSServer, DNSHandler, BaseResolver, DNSLogger


# SVCB and HTTPS share the RFC 9460 wire format. dnslib only registers HTTPS.
RDMAP.setdefault('SVCB', HTTPS)

AsnMatchRules = namedtuple('AsnMatchRules', (
    'asn_rules', 'substring_rules', 'regex_rules', 'domain_rules'
), defaults=((),))
MappingRequest = namedtuple('MappingRequest', ('real_addr', 'fake_addr', 'event'))


SIIT_COMMENT_PREFIX = 'dnsmap:siit:v1:'
SIIT_DESTINATIONS = IPv6Network('2000::/3')
TUNDRA_CACHE_LIFETIME = 60


class TundraHandler(StreamRequestHandler):
    """Tundra external address translation protocol v1, one stream per worker."""
    MESSAGE = struct.Struct('!2sBBI16s16s')
    PREFIX = IPv6Address('fd64::').packed[:12]
    SIGNATURE = b'T\x01'
    RESPONSE, ERROR = 0x80, 0x40
    V4_MAIN, V4_ICMP, V6_MAIN, V6_ICMP = 1, 2, 3, 4

    def handle(self):
        try:
            while True:
                data = self.rfile.read(self.MESSAGE.size)
                if len(data) != self.MESSAGE.size:
                    return
                self.wfile.write(self.translate(data))
        except OSError:
            return

    def translate(self, data):
        signature, kind, lifetime, msg_id, src, dst = self.MESSAGE.unpack(data)

        def error():
            flags = self.RESPONSE | self.ERROR | (kind & 0x1f)
            return self.MESSAGE.pack(self.SIGNATURE, flags, 0, msg_id, b'', b'')

        if signature != self.SIGNATURE or lifetime or kind not in (1, 2, 3, 4):
            return error()

        # ICMP errors quote the original packet, reversing client and site.
        client_first = kind in (self.V4_MAIN, self.V6_ICMP)
        client, site = (src, dst) if client_first else (dst, src)
        resolver = self.server.resolver
        ttl = TUNDRA_CACHE_LIFETIME
        if kind in (self.V4_MAIN, self.V4_ICMP):
            if any(client[4:]) or any(site[4:]):
                return error()
            with resolver.mapping_lock:
                real = resolver.siit_by_vip.get(str(IPv4Address(site[:4])))
            if not real:
                return error()
            client, site = self.PREFIX + client[:4], IPv6Address(real).packed
        else:
            if not client.startswith(self.PREFIX):
                return error()
            client = client[12:]
            vip = resolver.get_mapping(str(IPv6Address(site)))
            if vip:
                site = IPv4Address(vip).packed
            elif kind == self.V6_MAIN:
                # ICMPv6 routers have no VIP. Tundra rejects its own router.ipv4
                # in external replies. The subnet base is routed but never allocated.
                site, ttl = resolver.iprange.network_address.packed, 0
            else:
                return error()
        src, dst = (client, site) if client_first else (site, client)
        return self.MESSAGE.pack(self.SIGNATURE, self.RESPONSE | kind, ttl, msg_id, src, dst)


class DoHError(Exception):
    pass


class DoHResponseError(DoHError):
    pass


class DoHProtocolError(DoHError):
    pass


class ProxyResolver(BaseResolver):
    MAX_DOH_RESPONSE_SIZE = 65535
    ERROR_LOG_INTERVAL = 5
    MAPPING_BATCH_DELAY = 0.05
    """
        Proxy resolver - passes all requests to upstream DNS server and
        returns response

        Note that the request/response will be each be decoded/re-encoded
        twice:

        a) Request packet received by DNSHandler and parsed into DNSRecord
        b) DNSRecord passed to ProxyResolver, serialised back into packet
           and sent to upstream DNS server
        c) Upstream DNS server returns response packet which is parsed into
           DNSRecord
        d) ProxyResolver returns DNSRecord to DNSHandler which re-serialises
           this into packet and returns to client

        In practice this is actually fairly useful for testing but for a
        'real' transparent proxy option the DNSHandler logic needs to be
        modified (see PassthroughDNSHandler)

    """

    def __init__(self,address,port,doh_port,timeout,iprange,client_id,
                 resolver_client_id,asn_file,asn_database,tablename='dnsmap',
                 asn_database_reader=None, iptables_runner=None,
                 connection_factory=None, load_existing_mappings=True,
                 mapping_batch_delay=MAPPING_BATCH_DELAY, tundra_socket=None):
        self.address = address
        self.port = port
        self.timeout = timeout
        self.doh_host = address
        self.doh_port = doh_port
        self.doh_connections = queue.LifoQueue(maxsize=32)
        self.connection_factory = connection_factory or http.client.HTTPConnection
        self.iptables_runner = iptables_runner or subprocess.run
        self.error_log_lock = threading.Lock()
        self.last_error_log = 0
        self.suppressed_errors = 0
        self.client_id = client_id
        self.resolver_client_id = resolver_client_id
        self.asn_file = asn_file
        self.asn_match_rules = AsnMatchRules({}, [], [])
        self.asn_list_lock = threading.RLock()
        asn_count, organization_count = self.reload_asn_list()
        print('Loaded {} ASN numbers and {} organization names'.format(
            asn_count, organization_count
        ))
        self.asn_database = asn_database_reader or maxminddb.open_database(asn_database)
        self.iprange = IPv4Network(iprange)
        self.unassigned_addresses = self.new_unassigned_addresses()
        self.mapping_capacity = len(self.unassigned_addresses)

        self.ipmap = {}
        self.tablename = tablename
        self.mapping_lock = threading.RLock()
        self.mapping_condition = threading.Condition(self.mapping_lock)
        self.pending_mappings = {}
        self.mapping_batch = []
        self.mapping_batch_delay = mapping_batch_delay
        self.mapping_batch_running = False
        self.mapping_stopping = False

        self.siit_by_vip = {}
        if load_existing_mappings:
            self.load_mappings()

        self.tundra_server = None
        if tundra_socket:
            server = None
            try:
                if Path(tundra_socket).is_socket():
                    os.unlink(tundra_socket)
                server = ThreadingUnixStreamServer(tundra_socket, TundraHandler)
                server.daemon_threads = True
                server.resolver = self
                # Tundra connects after dropping privileges to nobody:nogroup.
                if os.geteuid() == 0:
                    os.chown(tundra_socket, -1, getgrnam('nogroup').gr_gid)
                os.chmod(tundra_socket, 0o660)
                threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
                self.tundra_server = server
            except (OSError, KeyError) as error:
                if server:
                    server.server_close()
                    Path(tundra_socket).unlink(missing_ok=True)
                raise RuntimeError(f'Cannot initialize Tundra socket {tundra_socket}') from error

    def load_mappings(self):
        rules = subprocess.check_output(
            ['iptables', '-w', '-t', 'nat', '-S', self.tablename], encoding='utf-8'
        )
        free = dict.fromkeys(self.unassigned_addresses)
        for line in rules.splitlines():
            parts = line.split()
            if parts[:2] != ['-A', self.tablename]:
                continue
            options = dict(zip(parts[2::2], parts[3::2]))
            vip = options.get('-d', '').removesuffix('/32')
            if vip not in free:
                continue
            del free[vip]
            try:
                if options['-j'] == 'DNAT':
                    address = IPv4Address(options['--to-destination'])
                elif options['-j'] == 'RETURN':
                    comment = options['--comment'].strip('"')
                    if not comment.startswith(SIIT_COMMENT_PREFIX):
                        continue
                    address = IPv6Address(comment.removeprefix(SIIT_COMMENT_PREFIX))
                    if address not in SIIT_DESTINATIONS:
                        continue
                else:
                    continue
            except (KeyError, ValueError):
                print('Ignoring invalid mapping: {}'.format(line))
                continue
            if str(address) not in self.ipmap:
                self.record_mapping(str(address), vip)
        self.unassigned_addresses = deque(free)

    @staticmethod
    def organization_substring_rule(line):
        return (line, line.casefold())

    @staticmethod
    def organization_regex_rule(line):
        if not (line.startswith('/') and line.endswith('/')):
            raise ValueError('Organization regex must use /pattern/ format')
        pattern = line[1:-1]
        if not pattern:
            raise ValueError('Empty organization regex')
        return (line, re.compile(pattern, re.IGNORECASE | re.UNICODE))

    @staticmethod
    def domain_matcher(condition):
        kind, _, pattern = condition.partition(':')
        if kind == 'domain':
            domain = idna.encode(pattern, uts46=True).decode('ascii').rstrip('.')
            pattern = r'(?:^|\.)' + re.escape(domain) + r'$'
        elif kind != 'regexp' or not pattern:
            raise ValueError('Invalid ASN domain condition: {}'.format(condition))
        return re.compile(pattern, re.IGNORECASE)

    @classmethod
    def load_asn_list(cls, path):
        asn_rules = {}
        substring_rules = []
        regex_rules = []
        domain_rules = []
        paths = [item.strip() for item in str(path).split(';') if item.strip()]
        for asn_path in paths:
            with open(asn_path, encoding='utf-8') as asn_list:
                for raw_line in asn_list:
                    line = raw_line.split('#', 1)[0].strip()
                    if not line:
                        continue
                    parts = line.split(None, 1)
                    asn_match = re.fullmatch(r'(?:AS)?([0-9]+)', parts[0], re.IGNORECASE)
                    # A bare number followed by text can be an organization name.
                    if asn_match and (len(parts) == 1 or parts[0].lower().startswith('as')
                                      or parts[1].startswith(('domain:', 'regexp:'))):
                        asn = int(asn_match[1])
                        if len(parts) == 1:
                            asn_rules[asn] = line
                        else:
                            domain_rules.append((asn, line, cls.domain_matcher(parts[1])))
                    elif line.startswith('/') and line.endswith('/'):
                        regex_rules.append(cls.organization_regex_rule(line))
                    else:
                        substring_rules.append(cls.organization_substring_rule(line))
        return AsnMatchRules(asn_rules, substring_rules, regex_rules, domain_rules)

    def reload_asn_list(self):
        with self.asn_list_lock:
            rules = self.load_asn_list(self.asn_file)
            self.asn_match_rules = rules
            return (len(rules.asn_rules) + len(rules.domain_rules),
                    len(rules.substring_rules) + len(rules.regex_rules))

    def request_asn_reload(self, signum, frame):
        try:
            asn_count, organization_count = self.reload_asn_list()
            os.write(1, 'Loaded {} ASN numbers and {} organization names\n'.format(
                asn_count, organization_count
            ).encode())
        except Exception as error:
            os.write(2, 'Failed to reload ASN list, keeping previous list: {}\n'.format(
                error
            ).encode())

    def query_doh(self, request, client_id):
        dns = base64.urlsafe_b64encode(request.pack()).rstrip(b'=').decode('ascii')
        path = '/dns-query/{}?dns={}'.format(quote(client_id, safe=''), dns)

        for attempt in range(2):
            if attempt == 0:
                try:
                    connection = self.doh_connections.get_nowait()
                except queue.Empty:
                    connection = self.connection_factory(
                        self.doh_host, self.doh_port, timeout=self.timeout
                    )
            else:
                connection = self.connection_factory(
                    self.doh_host, self.doh_port, timeout=self.timeout
                )

            reusable = False
            try:
                connection.request('GET', path, headers={'Accept': 'application/dns-message'})
                response = connection.getresponse()
                if response.status != 200:
                    raise DoHResponseError('DoH server returned HTTP {}'.format(response.status))
                content_type = response.getheader('Content-Type', '').split(';', 1)[0].strip().lower()
                if content_type and content_type != 'application/dns-message':
                    raise DoHResponseError('Unexpected DoH content type {}'.format(content_type))
                content_length = response.getheader('Content-Length')
                if content_length:
                    try:
                        content_length = int(content_length)
                    except ValueError as error:
                        raise DoHResponseError('Invalid DoH Content-Length') from error
                    if content_length > self.MAX_DOH_RESPONSE_SIZE:
                        raise DoHResponseError('DoH response is too large')
                response_data = response.read(self.MAX_DOH_RESPONSE_SIZE + 1)
                if len(response_data) > self.MAX_DOH_RESPONSE_SIZE:
                    raise DoHResponseError('DoH response is too large')
                try:
                    parsed_response = DNSRecord.parse(response_data)
                except Exception as error:
                    raise DoHProtocolError('Invalid DNS response: {}'.format(error)) from error
                reusable = not response.will_close
                return parsed_response
            except (OSError, http.client.HTTPException):
                connection.close()
                if attempt == 1:
                    raise
            except Exception:
                connection.close()
                raise
            finally:
                if reusable:
                    try:
                        self.doh_connections.put_nowait(connection)
                    except queue.Full:
                        connection.close()

    def close(self):
        if self.tundra_server is not None:
            self.tundra_server.shutdown()
            self.tundra_server.server_close()
            Path(self.tundra_server.server_address).unlink(missing_ok=True)
            self.tundra_server = None
        with self.mapping_condition:
            self.mapping_stopping = True
            self.mapping_condition.notify_all()
            while self.mapping_batch_running:
                self.mapping_condition.wait()
        while True:
            try:
                self.doh_connections.get_nowait().close()
            except queue.Empty:
                break
        close_database = getattr(self.asn_database, 'close', None)
        if close_database:
            close_database()

    def log_processing_error(self, error):
        now = time.monotonic()
        with self.error_log_lock:
            if now - self.last_error_log < self.ERROR_LOG_INTERVAL:
                self.suppressed_errors += 1
                return
            suffix = ''
            if self.suppressed_errors:
                suffix = ' ({} similar errors suppressed)'.format(self.suppressed_errors)
            self.suppressed_errors = 0
            self.last_error_log = now
        print('DNS request processing failed: {}{}'.format(error, suffix))
        traceback.print_exc()

    def is_blocked_asn(self, address, hostname=''):
        if not address or address == '0.0.0.0':
            return False
        record = self.asn_database.get(address)
        print('ASN lookup for {}: {}'.format(address, record))
        if not record:
            print('ASN data not found for {}'.format(address))
            return False
        asn = record.get('autonomous_system_number')
        raw_organization = record.get('autonomous_system_organization') or ''
        rule = None
        rules = self.asn_match_rules
        if asn in rules.asn_rules:
            rule = rules.asn_rules[asn]
        else:
            folded_organization = raw_organization.casefold()
            for rule_line, matcher in rules.substring_rules:
                if matcher in folded_organization:
                    rule = rule_line
                    break
            if not rule:
                for rule_line, matcher in rules.regex_rules:
                    if matcher.search(raw_organization):
                        rule = rule_line
                        break
        if not rule and hostname:
            hostname = hostname.rstrip('.').lower()
            for rule_asn, rule_line, matcher in rules.domain_rules:
                if asn == rule_asn and matcher.search(hostname):
                    rule = rule_line
                    break
        if rule:
            print('ASN match for {}: rule: {}'.format(address, rule))
            return True
        print('ASN no match for {}: AS{}; organization: {}'.format(address, asn, raw_organization))
        return False

    def get_mapping(self, real_addr):
        with self.mapping_lock:
            return self.ipmap.get(real_addr)

    def new_unassigned_addresses(self):
        addresses = deque([str(address) for address in self.iprange.hosts()])
        # Preserve the first address from the range for DNS.
        try:
            addresses.popleft()
        except IndexError as error:
            raise ValueError('IP range has no addresses available for mappings') from error
        if not addresses:
            raise ValueError('IP range has no addresses available for mappings')
        return addresses

    def reset_mappings(self):
        command = ['iptables', '-w', '-t', 'nat', '-F', self.tablename]
        try:
            result = self.iptables_runner(command, capture_output=True, text=True)
        except OSError as error:
            print('ERROR: Failed to flush mappings: {}'.format(error))
            return False
        if result.returncode != 0:
            print('ERROR: Failed to flush mappings: {}'.format(result.stderr.strip()))
            return False

        self.ipmap.clear()
        self.siit_by_vip.clear()
        self.unassigned_addresses = self.new_unassigned_addresses()
        print('Fake IP address range exhausted. All mappings were cleared.')
        return True

    def record_mapping(self, real_addr, fake_addr):
        self.ipmap[real_addr] = fake_addr
        if ':' in real_addr:
            self.siit_by_vip[fake_addr] = real_addr

    def add_mapping(self, real_addr):
        return self.add_mappings([real_addr]).get(real_addr, False)

    def add_mappings(self, real_addresses):
        unique_addresses = list(dict.fromkeys(real_addresses))
        if len(unique_addresses) > self.mapping_capacity:
            print('ERROR: Not enough fake IP addresses for {} mappings'.format(
                len(unique_addresses)
            ))
            return {real_addr: None for real_addr in unique_addresses}

        with self.mapping_condition:
            if self.mapping_stopping:
                return {real_addr: None for real_addr in unique_addresses}

            new_addresses = [
                real_addr
                for real_addr in unique_addresses
                if not self.get_mapping(real_addr)
                and real_addr not in self.pending_mappings
            ]
            if len(new_addresses) > len(self.unassigned_addresses):
                if self.pending_mappings:
                    return {real_addr: None for real_addr in unique_addresses}
                if not self.reset_mappings():
                    return {real_addr: None for real_addr in unique_addresses}

            requests = {}
            is_batch_leader = False
            for real_addr in unique_addresses:
                existing_fake_addr = self.get_mapping(real_addr)
                if existing_fake_addr:
                    continue
                existing_request = self.pending_mappings.get(real_addr)
                if existing_request:
                    requests[real_addr] = existing_request
                    continue

                fake_addr = self.unassigned_addresses.popleft()
                request = MappingRequest(real_addr, fake_addr, threading.Event())
                self.pending_mappings[real_addr] = request
                self.mapping_batch.append(request)
                requests[real_addr] = request
            if requests:
                if not self.mapping_batch_running:
                    self.mapping_batch_running = True
                    is_batch_leader = True
                self.mapping_condition.notify()

        if is_batch_leader:
            self.apply_mapping_batches()

        for request in requests.values():
            request.event.wait()

        return {
            real_addr: self.get_mapping(real_addr)
            for real_addr in unique_addresses
        }

    def apply_mapping_batches(self):
        while True:
            with self.mapping_condition:
                deadline = time.monotonic() + self.mapping_batch_delay
                while not self.mapping_stopping:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        break
                    self.mapping_condition.wait(remaining)

                batch = self.mapping_batch
                self.mapping_batch = []

            rules = ['*nat']
            for request in batch:
                if ':' in request.real_addr:
                    # The VIP subnet already routes to Tundra. Persist only the address pair.
                    action = f'-m comment --comment "{SIIT_COMMENT_PREFIX}{request.real_addr}" -j RETURN'
                else:
                    action = f'-j DNAT --to-destination {request.real_addr}'
                rules.append(f'-A {self.tablename} -d {request.fake_addr} {action}')
            rules.extend(('COMMIT', ''))
            command = ['iptables-restore', '--wait', '--noflush']
            try:
                result = self.iptables_runner(
                    command,
                    input='\n'.join(rules),
                    capture_output=True,
                    text=True,
                )
            except OSError as error:
                result = None
                print('ERROR: Failed to execute iptables-restore: {}'.format(error))

            success = result is not None and result.returncode == 0
            if result is not None and not success:
                print('ERROR: Failed to add {} mappings: {}'.format(
                    len(batch), result.stderr.strip()
                ))

            with self.mapping_condition:
                for request in batch:
                    self.pending_mappings.pop(request.real_addr, None)
                    if success:
                        self.record_mapping(request.real_addr, request.fake_addr)
                        print('Mapping {} to {}'.format(request.fake_addr, request.real_addr))
                    else:
                        self.unassigned_addresses.appendleft(request.fake_addr)
                    request.event.set()
                if not self.mapping_batch:
                    self.pending_mappings.clear()
                    self.mapping_batch_running = False
                    self.mapping_condition.notify_all()
                    return

    def resolve_by_asn(self, request, filtered_reply):
        address_request = request
        if request.q.qtype in (QTYPE.HTTPS, QTYPE.SVCB):
            question = DNSQuestion(request.q.qname, QTYPE.A, request.q.qclass)
            address_request = DNSRecord(header=copy(request.header), q=question, ar=request.ar)

        addresses = self.query_doh(address_request, self.resolver_client_id)
        if addresses.header.rcode != RCODE.NOERROR:
            if address_request is request:
                return addresses
            if addresses.header.rcode == RCODE.NXDOMAIN:
                return filtered_reply
            reply = request.reply(aa=0)
            reply.header.rcode = addresses.header.rcode
            return reply
        # A NODATA may still be an IPv6-only site. For unlisted dual-stack
        # sites, keep REFUSED so that CoreDNS can select the next exit.
        if address_request is request and not any(rr.rtype == QTYPE.A for rr in addresses.rr):
            return addresses
        hostname = str(request.q.qname)
        if not any(record.rtype == QTYPE.A and self.is_blocked_asn(str(record.rdata), hostname)
                   for record in addresses.rr):
            return filtered_reply

        if address_request is request:
            return addresses
        return self.query_doh(request, self.resolver_client_id)

    @staticmethod
    def filter_https_reply(request, upstream_reply):
        reply = request.reply(aa=0)
        reply.header.ad = 0
        reply.header.rcode = upstream_reply.header.rcode
        if reply.header.rcode != RCODE.NOERROR:
            return reply

        # RFC 9460 SvcParamKeys: mandatory=0, ipv4hint=4, ipv6hint=6.
        address_hints = {4, 6}
        records = []
        for record in upstream_reply.rr:
            if record.rtype != request.q.qtype:
                continue
            data = record.rdata
            mandatory = next((value for key, value in data.params if key == 0), b'')
            if len(mandatory) % 2 or any(key in address_hints for key, in struct.iter_unpack('!H', mandatory)):
                continue
            params = [(key, value) for key, value in data.params if key not in address_hints]
            records.append(RR(record.rname, record.rtype, record.rclass, record.ttl,
                              HTTPS(data.priority, data.target, params)))

        if records:
            aliases = [record for record in upstream_reply.rr if record.rtype == QTYPE.CNAME]
            reply.add_answer(*aliases, *records)
        return reply

    def _is_tundra_ready(self):
        if self.tundra_server is None:
            return False
        try:
            with open('/sys/class/net/tundra/carrier') as carrier:
                return carrier.read().strip() == '1'
        except OSError:
            return False

    def resolve_ipv6(self, request):
        question = DNSQuestion(request.q.qname, QTYPE.AAAA, request.q.qclass)
        reply = self.query_doh(DNSRecord(q=question), self.resolver_client_id)
        if reply.header.rcode != RCODE.NOERROR:
            return []
        targets = []
        for record in reply.rr:
            if record.rtype == QTYPE.AAAA:
                address = IPv6Address(str(record.rdata))
                if address in SIIT_DESTINATIONS:
                    targets.append(str(address))
        return targets

    def resolve(self,request,handler):
        try:
            if (request.q.qtype == QTYPE.A
                    and str(request.q.qname).lower() == 'healthcheck.invalid.'
                    and handler.client_address[0] == '127.0.0.1'):
                reply = request.reply()
                reply.add_answer(RR(request.q.qname, QTYPE.A, rdata=A('127.0.0.1')))
                return reply

            qtype = request.q.qtype
            if qtype == QTYPE.AAAA:
                return request.reply()

            filtered = self.query_doh(request, self.client_id)
            filtered.header.id = request.header.id
            reply = filtered
            if qtype in (QTYPE.A, QTYPE.HTTPS, QTYPE.SVCB) and reply.header.rcode == RCODE.REFUSED:
                reply = self.resolve_by_asn(request, filtered)
                reply.header.id = request.header.id
            if qtype in (QTYPE.HTTPS, QTYPE.SVCB):
                return self.filter_https_reply(request, reply)
            if qtype != QTYPE.A or reply.header.rcode != RCODE.NOERROR:
                return reply

            ipv4 = [str(rr.rdata) for rr in reply.rr if rr.rtype == QTYPE.A]
            ipv6 = []
            if self._is_tundra_ready():
                try:
                    ipv6 = self.resolve_ipv6(request)
                except (DoHError, OSError, http.client.HTTPException, ValueError):
                    if not ipv4:
                        raise
            if not ipv6 and not ipv4:
                return filtered

            if ipv6 and ipv4:
                # A pool reset between batches would invalidate the first family.
                pairs = zip_longest(dict.fromkeys(ipv6), dict.fromkeys(ipv4))
                mixed = [address for pair in pairs for address in pair if address]
                candidates = (mixed, ipv4, ipv6)
            else:
                candidates = (ipv6 or ipv4,)

            for addresses in candidates:
                mappings = self.add_mappings(addresses)
                if mappings and all(mappings.values()):
                    reply = request.reply(aa=0)
                    reply.header.ad = 0
                    for vip in mappings.values():
                        reply.add_answer(RR(request.q.qname, QTYPE.A, ttl=300, rdata=A(vip)))
                    return reply
            reply = request.reply()
            reply.header.rcode = RCODE.SERVFAIL
        except Exception as error:
            self.log_processing_error(error)
            reply = request.reply()
            reply.header.rcode = getattr(RCODE,'SERVFAIL')

        return reply


class PassthroughDNSHandler(DNSHandler):
    """
        Modify DNSHandler logic (get_reply method) to send directly to
        upstream DNS server rather then decoding/encoding packet and
        passing to Resolver (The request/response packets are still
        parsed and logged but this is not inline)
    """
    def get_reply(self,data):
        host,port = self.server.resolver.address,self.server.resolver.port

        request = DNSRecord.parse(data)
        self.log_request(request)

        if self.protocol == 'tcp':
            data = struct.pack("!H",len(data)) + data
            response = send_tcp(data,host,port)
            response = response[2:]
        else:
            response = send_udp(data,host,port)

        reply = DNSRecord.parse(response)
        self.log_reply(reply)

        return response


def send_tcp(data,host,port):
    """
        Helper function to send/receive DNS TCP request
        (in/out packets will have prepended TCP length header)
    """
    sock = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    sock.connect((host,port))
    sock.sendall(data)
    response = sock.recv(8192)
    length = struct.unpack("!H",bytes(response[:2]))[0]
    while len(response) - 2 < length:
        response += sock.recv(8192)
    sock.close()
    return response


def send_udp(data,host,port):
    """
        Helper function to send/receive DNS UDP request
    """
    sock = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    sock.sendto(data,(host,port))
    response,server = sock.recvfrom(8192)
    sock.close()
    return response


if __name__ == '__main__':

    import argparse, time, os, sys

    flag_file_path = '/dev/shm/.dns_started'

    dns = os.getenv('DNS', '127.0.0.1') + ':53'

    p = argparse.ArgumentParser(description="DNS Proxy")

    p.add_argument("--port", "-p", type=int, default=53,
                   metavar="<port>",
                   help="Local proxy port (default: 53)")
    p.add_argument("--address","-a", default="",
                   metavar="<address>",
                   help="Local proxy listen address (default: all)")
    p.add_argument("--upstream","-u", default=dns,
                   metavar="<dns server:port>",
                   help=f"Upstream DNS server:port (default: {dns})")
    p.add_argument("--doh-port", type=int, default=3000,
                   help="AdGuard unencrypted DNS-over-HTTPS port (default: 3000)")
    p.add_argument("--tcp", action='store_true', default=False,
                   help="TCP proxy (default: UDP only)")
    p.add_argument("--timeout","-o", type=float, default=5,
                   metavar="<timeout>",
                   help="Upstream timeout (default: 5s)")
    p.add_argument("--passthrough", action='store_true', default=False,
                   help="Dont decode/re-encode request/response (default: off)")
    p.add_argument("--log", default="request,reply,truncated,error",
                   help="Log hooks to enable (default: +request,+reply,+truncated,+error,-recv,-send,-data)")
    p.add_argument("--log-prefix", action='store_true', default=False,
                   help="Log prefix (timestamp/handler/resolver) (default: False)")
    p.add_argument("--iprange", default="14.16.0.0/16",
                   metavar="<ip/mask>",
                   help="Fake IP range (default: 14.16.0.0/16)")
    p.add_argument("--client-id", default=os.getenv('CLIENT', 'az-local'),
                   help="AdGuard client ID used for filtered requests")
    p.add_argument("--resolver-client-id", default="az-resolver",
                   help="AdGuard client ID used to resolve REFUSED responses")
    p.add_argument("--asn-file", default="/root/antizapret/result/asn.txt",
                   help="Semicolon-separated files with blocked ASN numbers and organization names")
    p.add_argument("--asn-database", default="/usr/share/GeoIP/GeoLite2-ASN.mmdb",
                   help="MaxMind ASN database")
    p.add_argument("--tundra", action='store_true', help="Prefer IPv6 via Tundra-NAT64")
    args = p.parse_args()

    args.dns,_,args.dns_port = args.upstream.partition(':')
    args.dns_port = int(args.dns_port or 53)

    print("Starting Proxy Resolver (%s:%d -> %s:%d) [%s]" % (
          args.address or "*",args.port,
          args.dns,args.dns_port,
          "UDP/TCP" if args.tcp else "UDP"))

    resolver = ProxyResolver(args.dns,args.dns_port,args.doh_port,args.timeout,args.iprange,
                             args.client_id,args.resolver_client_id,
                             args.asn_file,args.asn_database,
                             tundra_socket='/run/tundra.sock' if args.tundra else None)
    atexit.register(resolver.close)
    signal.signal(signal.SIGHUP, resolver.request_asn_reload)
    handler = PassthroughDNSHandler if args.passthrough else DNSHandler
    logger = DNSLogger(args.log,args.log_prefix)
    udp_server = DNSServer(resolver,
                           port=args.port,
                           address=args.address,
                           logger=logger,
                           handler=handler)
    udp_server.start_thread()

    if args.tcp:
        tcp_server = DNSServer(resolver,
                               port=args.port,
                               address=args.address,
                               tcp=True,
                               logger=logger,
                               handler=handler)
        tcp_server.start_thread()

    Path(flag_file_path).touch()
    while udp_server.isAlive():
        time.sleep(1)
