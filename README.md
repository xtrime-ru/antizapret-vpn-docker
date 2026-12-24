[English](README.md) | [Русский](README_RU.md)

# AntiZapret VPN in Docker

[![AdGuard Home v1.0.0](https://img.shields.io/badge/AdGuard%20Home-v1.0.0-68BC71?style=flat-square&logo=adguard&logoColor=white)](https://github.com/AdguardTeam/AdGuardHome/releases/tag/v1.0.0)
[![wg-easy 15.5.0](https://img.shields.io/badge/wg--easy-15.5.0-88171A?style=flat-square&logo=wireguard&logoColor=white)](https://github.com/wg-easy/wg-easy/releases/tag/v15.5.0)
[![OpenVPN 2.7.9](https://img.shields.io/badge/OpenVPN-2.7.9-EA7E20?style=flat-square&logo=openvpn&logoColor=white)](https://github.com/OpenVPN/openvpn/releases/tag/v2.7.9)
[![AmneziaWG tools 3.1.20260812](docs/badges/amneziawg.svg)](https://github.com/amnezia-vpn/amneziawg-tools/releases/tag/v3.1.20260812)
[![zapret2 1.0.7](https://img.shields.io/badge/zapret2-1.0.7-2563EB?style=flat-square)](https://github.com/vernette/ss-zapret2)
[![CoreDNS 1.15.0](docs/badges/coredns.svg)](https://github.com/coredns/coredns/releases/tag/v1.15.0)

[![Caddy 2.11.9](https://img.shields.io/badge/Caddy-2.11.9-1F88C0?style=flat-square&logo=caddy&logoColor=white)](https://github.com/caddyserver/caddy/releases/tag/v2.11.9)
[![ocserv 1.6.0](https://img.shields.io/badge/ocserv-1.6.0-16803C?style=flat-square)](https://gitlab.com/openconnect/ocserv/-/tags/1.6.0)
[![Cloudflare WARP 2026.9.3927.0](https://img.shields.io/badge/Cloudflare%20WARP-2026.9.3927.0-F38020?style=flat-square&logo=cloudflare&logoColor=white)](https://developers.cloudflare.com/cloudflare-one/team-and-resources/devices/cloudflare-one-client/download/#linux)
[![Docktinel 0.3.1](https://img.shields.io/badge/Docktinel-0.3.1-2496ED?style=flat-square)](https://github.com/xtrime-ru/docktinel)

Component versions used in this project.

Antizapret created to redirect only blocked domains to VPN tunnel. Its called split tunneling.
This repo is based on idea from original [AntiZapret LXD image](https://bitbucket.org/anticensority/antizapret-vpn-container/src/master/)

## Table of contents

- [Support and discussions group](#support-and-discussions-group)
- [Features](#features)
- [How it works](#how-it-works)
- [Installation](#installation)
  - [Single Server (Easy)](#single-server-easy)
  - [Docker Swarm, multiple exit nodes (Advanced)](#docker-swarm-multiple-exit-nodes-advanced)
  - [VPN / Hosting block](#vpn--hosting-block)
  - [Memory usage](#memory-usage)
    - [Memory by component](#memory-by-component)
    - [Stress test with limited RAM](#stress-test-with-limited-ram)
    - [Installing and configuring zram](#installing-and-configuring-zram)
      - [Check swap](#check-swap)
      - [Installation on Ubuntu 24.04](#installation-on-ubuntu-2404)
      - [Installation on Ubuntu 26.04](#installation-on-ubuntu-2604)
      - [Zram size and priority](#zram-size-and-priority)
      - [Verify zram](#verify-zram)
  - [After installation](#after-installation)
  - [Access admin panels](#access-admin-panels)
    - [HTTPS](#https)
      - [Custom sites on ports 80 and 444](#custom-sites-on-ports-80-and-444)
    - [Local network](#local-network)
    - [HTTP](#http)
  - [Update](#update)
    - [Upgrade from v5](#upgrade-from-v5)
  - [Reset](#reset)
- [Documentation](#documentation)
  - [FAQ (Frequently Asked Questions)](#faq-frequently-asked-questions)
    - [DNS timeouts in AdGuard: checking Swarm connectivity](#dns-timeouts-in-adguard-checking-swarm-connectivity)
    - [Yandex Cloud: no connectivity between az-local and az-world](#yandex-cloud-no-connectivity-between-az-local-and-az-world)
  - [DNS resolving algorithm](#dns-resolving-algorithm)
    - [Docker Swarm](#docker-swarm)
    - [Single node (Docker Compose)](#single-node-docker-compose)
    - [Inside an exit node: domains and ASN](#inside-an-exit-node-domains-and-asn)
    - [CNAME resolution and direct exceptions](#cname-resolution-and-direct-exceptions)
    - [Reading the query log](#reading-the-query-log)
  - [Routing rules: include, exclude and ASN](#routing-rules-include-exclude-and-asn)
    - [Custom rule files](#custom-rule-files)
    - [Including domains](#including-domains)
    - [Excluding domains](#excluding-domains)
    - [Adding ASNs](#adding-asns)
    - [Adding IPs/Subnets](#adding-ipssubnets)
    - [Direct DNS resolution for domains on VPN-listed CDN networks](#direct-dns-resolution-for-domains-on-vpn-listed-cdn-networks)
    - [Updating and checking rules](#updating-and-checking-rules)
  - [Adding Domains](#adding-domains)
    - [Adding Domains via rules](#adding-domains-via-rules)
    - [Adding Domains via lists](#adding-domains-via-lists)
    - [List adapter options](#list-adapter-options)
    - [Routing a website through VPN for a specific client](#routing-a-website-through-vpn-for-a-specific-client)
  - [SOCKS5 and HTTP(S) Proxy (per-application routing)](#socks5-and-https-proxy-per-application-routing)
    - [How it works](#how-it-works-1)
    - [How to disable HTTPS access from the internet](#how-to-disable-https-access-from-the-internet)
    - [When to use proxy instead of DNS-based routing](#when-to-use-proxy-instead-of-dns-based-routing)
    - [Configuration](#configuration)
    - [Client setup](#client-setup)
  - [zapret2](#zapret2)
    - [Changing configuration](#changing-configuration)
    - [Strategy selection](#strategy-selection)
  - [Cloudflare WARP](#cloudflare-warp)
    - [Docker Swarm](#docker-swarm-1)
  - [Environment Variables](#environment-variables)
    - [Antizapret](#antizapret)
    - [Adguard](#adguard)
    - [CoreDNS](#coredns)
    - [Filebrowser](#filebrowser)
    - [Https](#https-1)
    - [OpenConnect (ocserv)](#openconnect-ocserv)
    - [Openvpn](#openvpn)
    - [Openvpn-ui](#openvpn-ui)
    - [Wireguard/Wireguard Amnezia](#wireguardwireguard-amnezia)
    - [SOCKS5 Proxy (deprecated, use proxy below)](#socks5-proxy-deprecated-use-proxy-below)
    - [Proxy (http + socks5)](#proxy-http--socks5)
  - [Container health](#container-health)
    - [Checks and jobs by service](#checks-and-jobs-by-service)
  - [DNS](#dns)
    - [Adguard Upstream DNS](#adguard-upstream-dns)
    - [CDN + ECS](#cdn--ecs)
  - [OpenConnect (ocserv)](#openconnect-ocserv-1)
    - [User management](#user-management)
    - [Client setup](#client-setup-1)
  - [OpenVPN](#openvpn-1)
    - [Create client certificates](#create-client-certificates)
    - [Enable OpenVPN Data Channel Offload (DCO)](#enable-openvpn-data-channel-offload-dco)
      - [Ubuntu 26.04/24.04/22.04/20.04](#ubuntu-2604240422042004)
    - [Legacy clients support](#legacy-clients-support)
  - [Amnezia Wireguard](#amnezia-wireguard)
    - [Enable Amnezia Wireguard Kernel Extension](#enable-amnezia-wireguard-kernel-extension)
      - [Ubuntu 26.04/24.04](#ubuntu-26042404)
      - [Ubuntu 22.04/20.04](#ubuntu-22042004)
    - [AmneziaWG Parameters](#amneziawg-parameters)
      - [Parameter Compatibility Table](#parameter-compatibility-table)
      - [Notes](#notes)
    - [Amnezia Wireguard Block Size](#amnezia-wireguard-block-size)
  - [Extra information](#extra-information)
  - [Test speed with iperf3](#test-speed-with-iperf3)
  - [IPv6 Egress / Tundra-NAT64](#ipv6-egress--tundra-nat64)
- [Version v7 / Migration from v6](#version-v7--migration-from-v6)
- [Credits](#credits)

# Support and discussions group:
https://t.me/antizapret_support

# Features

- Modular design. External and high quality opensource modules/containers are used as builing blocks of our system. 
- User friendly web panels for administration of VPN's and DNS.
- Multiple VPN transports: WireGuard, AmneziaWG, OpenVPN, and OpenConnect (ocserv).
- AdguardHome as main DNS resolver and blocked domains manager
- Multi-Server Architecture to bypass services geo restrictions. Different domains use different servers as exit nodes.
- Firewall to protect from port scanning
- Support for kernel modules for OpenVPN and Amnezia Wireguard to decrease CPU usage.
- SOCKS5 and HTTP(S) proxies for per-application routing through local or world exit nodes
- Built-in anti-DPI support with [bol-van/zapret2](https://github.com/bol-van/zapret2) for HTTP, TLS, and QUIC traffic. Config bundled from [vernette/ss-zapret2](https://github.com/vernette/ss-zapret2)

# How it works?

1. AdGuard Home applies its DNS filters and forwards ordinary queries to CoreDNS. Domain-specific upstreams can resolve selected domains directly.
2. CoreDNS tries the VPN exit nodes in order: `az-world` → `az-local` in Swarm, or only `az-local` in single-server Compose.
3. Each exit node asks AdGuard using its ClientID. Domain exclusions take priority over ordinary includes. Without an exclusion, an include enables VPN routing; otherwise, `dnsmap` resolves through `az-resolver` and checks the returned IPv4 addresses against ASN and organization rules.
4. For a match, `dnsmap` allocates virtual IPv4 addresses and creates iptables DNAT mappings to the real addresses. The default pools are `14.16.0.0/15` for the local exit and `14.18.0.0/15` for the world exit.
5. CoreDNS tries the available exits in order. A routing refusal passes the query to the next upstream. A network timeout returns `SERVFAIL` until background checks mark the exit down.
6. VPN clients route virtual addresses through the tunnel. Explicit IP/CIDR lists can also add routes for real addresses. See [Routing rules: include, exclude and ASN](#routing-rules-include-exclude-and-asn).


# Installation

> [!IMPORTANT]
> Commands must be run as root. Otherwise, config files will have inconsistent rights, and some containers will reboot infinitely.

## Single Server (Easy)

Recommended to use server located in western countries. Some sites will block users from other countries. 
The default Compose configuration runs one `az-local` exit container. It handles
both the local and world domain lists using the `14.16.0.0/15` range.

> Minimum versions: Docker Engine 20.10+ and Compose v2 (Compose CLI v2.24.4+). The `!reset` tag used in `compose.swarm.yml` requires Compose v2.24.4+.

0. Install [Docker Engine](https://docs.docker.com/engine/install/):
   ```bash
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   ```
1. Clone repository and start container:
   ```bash
   git clone https://github.com/xtrime-ru/antizapret-vpn-docker.git antizapret
   cd antizapret
   git checkout v7
   ```
2. Create docker-compose.override.yml with services you need. Minimal example with only wireguard:
```yml
services:
  adguard:
    environment:
      - ADGUARDHOME_PASSWORD=somestrongpassword
  wireguard:
     environment:
        - WIREGUARD_PASSWORD=somestrongpassword
     extends:
        file: services/wireguard/docker-compose.yml
        service: wireguard
```
Find full example in [docker-compose.override.sample.yml](./docker-compose.override.sample.yml)

3. Start services:
```shell
   docker compose up -d
   docker system prune -f
```

## Docker Swarm, multiple exit nodes (Advanced)
Version 5 and 6 comes with ability to forward traffic to different exit nodes for different domains. 
For example, YouTube works best if exit node is close to client and other services require foreign IP to work. 
Docker swarm is used to build unified network between containers.

> **Yandex Cloud and 1:1 NAT:** the encrypted Swarm overlay network may fail to carry traffic between `az-local` and `az-world` when one server is behind NAT. To work around this, disable encryption through `docker-compose.override.yml` and recreate the network and stack. See the [FAQ](#yandex-cloud-no-connectivity-between-az-local-and-az-world) for details and commands.

Its recommended to use local server as manager/primary node for VPN's, DNS and az-local containers.
Foreign server – as secondary/worker node for az-world container.

Most of the domains will be proxied through **local** server for maximum speed and performance. 
Some of the sites, which use geoip to block users, will be proxied through **foreign** server.

0. Repeat steps 0 and 1 from single server installation on **both servers**:
   - Install docker 
   - Checkout project in same location on both servers (`git checkout v7`).
1. [Primary] Create docker-compose.override.yml on primary node and define which services you need. See step 2 from single server installation.
1. [Primary] Change hostnames of servers to az-local and az-world for ease of use: `hostnamectl set-hostname az-local`
1. [Secondary] Change hostnames of servers to az-local and az-world for ease of use: `hostnamectl set-hostname az-world`
1. [Optionally] hub.docker.com can be unreachable on local hostings. Proxy can be used. See instructions: https://dockerhub.timeweb.cloud
    Alternatively images can be built locally on **both servers**: `docker compose --env-file compose.swarm.env build`
1. [Primary]: `docker swarm init --advertise-addr <PRIMARY_SERVER_PUBLIC_IP_ADDRESS>`
1. [Secondary]: Copy command from results  and run it on secondary node: `docker swarm join --token <TOKEN> <MANAGER_IP_ADDRESS>:<PORT>`
1. [Primary]: Inspect swarm `docker node ls`
    ```text
    ID                            HOSTNAME   STATUS    AVAILABILITY   MANAGER STATUS   ENGINE VERSION
    6dzagr08r8d2iidkcumjjz3q7 *   az-local   Ready     Active         Leader           29.0.1
    vspy2m6w4tf7uv4ywgdnzttvr     az-world   Ready     Active                          29.0.1
    ```
1. [Primary] Add labels for nodes `docker node update --label-add location=local az-local && docker node update --label-add location=world az-world`
1. [Primary]: start swarm. The last Compose file adds `az-world` and splits the address range between both exit nodes:
   ```shell
   docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:7 compose2swarm | docker stack deploy --prune -c - antizapret
   ```
1. [Primary]: Docker Swarm does not support passing host devices to services in the same way as Docker Compose, so VPN containers require DKMS kernel modules:
    - [Enable OpenVPN Data Channel Offload (DCO)](#enable-openvpn-data-channel-offload-dco)
    - [Enable Amnezia Wireguard Kernel Extension](#enable-amnezia-wireguard-kernel-extension)

## VPN / Hosting block
Most providers now block vpn connections to foreign IPs. Obfuscation in Amnezia or OpenVpn not always fix the issue.
For stable vpn operation you can try to connect to VPS inside your country and then proxy traffic to foreign server.

There are two ways:
1. [Recommended] Installation in [docker swarm mode](#docker-swarm-multiple-exit-nodes-advanced)
1. Proxy all traffic via local proxy. See below.

Example of startup script.
Replace <SERVER_IP> with IP address of your server and run it on fresh VPS (ubuntu 24.04 is recommended):

```shell
#!/bin/sh

# Fill with your foreign server ip
export VPN_IP=<SERVER_IP>

echo "net.ipv4.ip_forward=1" >> /etc/sysctl.d/99-sysctl.conf
sysctl -w net.ipv4.ip_forward=1

# DNAT rules
iptables -t nat -A PREROUTING -p tcp ! --dport 22 -j DNAT --to-destination "$VPN_IP"
iptables -t nat -A PREROUTING -p udp ! --dport 22 -j DNAT --to-destination "$VPN_IP"
# MASQUERADE rules
iptables -t nat -A POSTROUTING -p tcp -d "$VPN_IP" -j MASQUERADE
iptables -t nat -A POSTROUTING -p udp -d "$VPN_IP"  -j MASQUERADE

echo iptables-persistent iptables-persistent/autosave_v4 boolean true | sudo debconf-set-selections
echo iptables-persistent iptables-persistent/autosave_v6 boolean false | sudo debconf-set-selections
apt install -y iptables-persistent

```

## Memory usage

We recommend **1 GB RAM with configured zram, or 2 GB without zram**.
Zram is compressed swap in RAM: it compresses infrequently used pages without
disk access, allocating memory as it fills. Compression uses CPU; severe
memory pressure can still cause stalls. Allow headroom for VPN traffic and
AdGuard list updates — its memory usage can rise to 500 MiB.

### Memory by component

AdGuard stores filters, indexes, and a DNS cache; VPN services store connections
and network buffers. Docker, the Linux kernel, and file caches also use RAM.
Linux can reclaim file caches when needed.

Approximate production usage (13 containers, a VPS with 1.8 GiB RAM):

| Component | Memory, MiB |
| --- | ---: |
| AdGuard | ≈270 |
| AdGuard during list updates | up to 500 |
| `az-local` | ≈140 |
| CoreDNS | ≈40 |
| WireGuard | ≈45 |
| AmneziaWG | ≈45 |
| OpenVPN | ≈15 |
| OpenVPN UI | ≈20 |
| HTTPS | ≈35 |
| Firewall | ≈2 |
| Proxy | ≈10 |
| ocserv | ≈25 |
| Dashboard | ≈4 |
| IPsec | ≈10 |
| Docker and helper processes | ≈275 |
| Linux kernel (partial estimate) | ≈400 |

The project and system occupied **about 1041 MiB (1.02 GiB)** excluding caches,
counting zram data before compression. Table figures are approximate;
rows cannot be added together because some kernel memory is counted twice.

### Stress test with limited RAM

Normal operation uses one AdGuard instance. The test ran **two instances**
with identical filters to simulate elevated memory usage during list updates.
They ran alongside `az-local`, `coredns`, `firewall`, `https`, `wireguard`,
`wireguard-amnezia`, `openvpn`, and `openvpn-ui` — ten containers in total.

One CPU, about 1 GB of zram with `lzo-rle` compression. RAM available to the
system was artificially limited by allocating test data locked in memory
that could not be swapped out. The test lasted about four minutes with light
DNS traffic and no active VPN clients.

| Approximate RAM | Logical memory occupied, MiB | AdGuard response time, ms: median / p95 | Result |
| --- | ---: | ---: | --- |
| 1 GB | 828 | 1.06 / 4.84 | Mean CPU: 17.7% |
| 650 MB | 826 | 1.25 / 7.51 | No DNS errors, OOM kills, or AdGuard restarts; mean CPU: 24% |
| 500 MB | ≈872 | — | Severe stalls; observed 100% CPU |

Response times combine both AdGuard instances, using repeated DNS queries to
one domain, mostly cached responses, without VPN. p95 means 95% of responses
were faster than this value. No reliable response times are available for 500 MB.

Logical memory occupied is RAM excluding caches and zram itself, plus zram
pages before compression, minus test data. The total includes the project,
Docker, and the kernel.

At 650 MB RAM, zram stored **616 MiB of data in 144 MiB of RAM**, saving
about **472 MiB**.

### Installing and configuring zram

#### Check swap

```bash
swapon --show
zramctl
```

If `/dev/zram0` is already active, it does not need to be created again.
Still check that the kernel metapackage listed for your Ubuntu release is
installed: working zram does not guarantee the module will remain available
after a kernel update. Run the following commands as root on a VPS with a
standard Ubuntu kernel.

#### Installation on Ubuntu 24.04

```bash
apt update
apt install --no-install-recommends \
    systemd-zram-generator linux-modules-extra-$(uname -r) \
    linux-image-generic linux-firmware-minimal
```

`linux-image-generic` pulls in modules for future kernels;
`linux-firmware-minimal` avoids the large firmware collection.

#### Installation on Ubuntu 26.04

```bash
apt update
apt install --no-install-recommends systemd-zram-generator linux-image-virtual
```

Zram is included in the regular kernel modules. `linux-image-virtual` keeps them
updated with the kernel; extra modules and firmware are not needed for zram.
If `linux-image-generic` is already installed, you can keep it.

#### Zram size and priority

For both releases, set the capacity equal to RAM and the priority to 100.
Capacity is the limit before compression:

```bash
modprobe zram
mkdir -p /etc/systemd/zram-generator.conf.d
cat > /etc/systemd/zram-generator.conf.d/90-antizapret.conf <<'EOF'
[zram0]
zram-size = ram
swap-priority = 100
compression-algorithm = zstd
EOF
systemctl daemon-reload
systemctl reset-failed systemd-zram-setup@zram0.service dev-zram0.swap
systemctl start dev-zram0.swap
```

If zram is already active, reboot the VPS to apply the new size and algorithm.
We use `zstd` at its default compression level of 3 to save RAM.
In the comparative stress test, about 850 MiB of data occupied 142 MiB of RAM
with `zstd`, versus 202 MiB with `lzo-rle`, with comparable CPU load.
Zram will start automatically at boot.

#### Verify zram

Check `free -h`, `swapon --show`, and `zramctl`: zram capacity should equal RAM,
swap priority should be 100, and the algorithm should be `zstd`.
In `free`, `available` shows available RAM;
in `zramctl`, `DATA` shows the size before compression and `TOTAL` shows RAM
allocated to zram including overhead.

## After installation
1. Make sure Secure DNS is disabled in your browser settings. 
   In chrome: Navigate to Settings > Privacy and security > Security, scroll to the "Advanced" section, and toggle off "Use secure DNS"
2. Install DKMS modules for openvpn and/or amnezia wireguard (if you use them): 
    - [Enable OpenVPN Data Channel Offload (DCO)](#enable-openvpn-data-channel-offload-dco)
    - [Enable Amnezia Wireguard Kernel Extension](#enable-amnezia-wireguard-kernel-extension)

## Access admin panels

### HTTPS
By default, all container can be accessed via https. For certificated management separate `https` container is used.
If no domain is configured, Caddy detects the server's public IPv4 address and requests a short-lived Let's Encrypt certificate for that address. A persistent self-signed certificate is served until ACME validation succeeds, so HTTPS and ocserv can still start when `80/tcp` is not reachable from the Internet.
Caddy forwards all connections from its Layer 4 listener on `443/tcp` to ocserv and passes the original client address through PROXY protocol v2. The Dashboard uses the separate HTTPS port `444/tcp`, while the ocserv DTLS channel is exposed directly on `443/udp`.

- dashboard: https://%your-server-ip%:444
- adguard: https://%your-server-ip%:1443
- filebrowser: https://%your-server-ip%:2443
- openvpn: https://%your-server-ip%:3443
- wireguard: https://%your-server-ip%:4443
- wireguard-amnezia: https://%your-server-ip%:5443

#### Custom sites on ports 80 and 444

Additional Caddy configurations can be stored in `config/https/config/sites-enabled`. The directory is created automatically when the `https` container starts, and all files in it are imported into the main Caddyfile.

For example, to expose the `my-app` service available on port `8080` in the Docker network, create `config/https/config/sites-enabled/my-app.caddy`:

```caddyfile
example.com {
  reverse_proxy my-app:8080
}
```

Caddy will accept requests for `example.com` on ports 80 and 444, automatically redirect HTTP to HTTPS port 444, and manage the TLS certificate. The domain must point to the server, and the `my-app` service must be reachable from the `https` container through the shared Docker network.

Restart the container after adding or changing a configuration:

```shell
docker service update --force antizapret_https || docker compose restart https
```


### Local network
   When you connected to VPN, you can access containers without exposing ports to internet:
- http://adguard.antizapret:3000
- http://dashboard.antizapret:80
- http://wireguard-amnezia.antizapret:51821
- http://wireguard.antizapret:51821
- http://openvpn-ui.antizapret:8080
- http://filebrowser.antizapret:80

### HTTP:
By default, containers don't expose web panels to internet. All web panels are proxied via `https` container.
If you want to expose http to internet, add port forwarding to docker-compose.override.yml.
Example:
```yml
services:
   adguard:
      #...
      ports:
        - "3000:3000/tcp"
```

List of default ports: 

- adguard: http://%your-server-ip%:3000
- dashboard: http://%your-server-ip%:80
- wireguard-amnezia: http://%your-server-ip%:51821
- wireguard: http://%your-server-ip%:51821
- openvpn-ui: http://%your-server-ip%:8080
- filebrowser: http://%your-server-ip%:80

Some containers have same ports. So you need to choose unique external port in docker-compose.override.yml.

## Update

When upgrading ocserv to 1.6, custom IPv6 configurations must account for the
server address changing from the network address plus one to the network
address itself. Invalid or unreadable per-user/group configuration files now
reject the affected session. The project's default IPv4 configuration needs
no changes.
Caddy 2.11.9 defaults to a 16 KiB request header limit and one-minute idle
read/write timeouts; custom applications that need larger headers or longer
stalls can override these in their Caddy configuration.

- Single instance
   ```shell
   git pull --rebase
   docker compose down --remove-orphans
   docker compose up -d --remove-orphans
   docker system prune -af
   ```
- Swarm mode: 
   ```shell
   git pull --rebase
   docker pull xtrime/antizapret-vpn:6
   docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:6 compose2swarm | docker stack deploy --prune -c - antizapret
   docker system prune -af
   ```

### Upgrade from v5

1. Upgrade containers:
- Docker Compose mode (single server):
   ```shell
   docker compose down --remove-orphans
   git fetch && git checkout v6 && git pull --rebase
   docker compose down --remove-orphans
   docker compose up -d --remove-orphans
   docker system prune -af
   ```
- Swarm mode:
   - master node:
  ```shell
  docker stack rm antizapret && sleep 10
  git fetch && git checkout v6 && git pull --rebase
  docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:6 compose2swarm | docker stack deploy --prune -c - antizapret
  docker system prune -af
   ```
  - worker nodes:
  ```shell
  git fetch && git checkout v6 && git pull --rebase
  ```

2. Update clients:
   - Wireguard/Amnezia 
     - Check if your password is longer than 12 symbols. Update if needed in docker-compose.override.yml
     - Download new client configs, or add `14.16.0.0/14` to AllowedIps manually in old configs.
   - OpenVPN 
     - Click save at openvpn-ui server config page: http://openvpn-ui.antizapret:8080/ov/config/ and then restart openvpn server.
     - Install new dkms module on host: `apt remove openvpn-dkms-dco` + https://github.com/xtrime-ru/antizapret-vpn-docker/blob/v6/README.md?tab=readme-ov-file#enable-openvpn-data-channel-offload-dco
   - Socks 
   Replace it with proxy container and rename ENV variables. See example: https://github.com/xtrime-ru/antizapret-vpn-docker/blob/v6/docker-compose.override.sample.yml#L75-L105
   Make sure you use strong password, because now HTTPS proxy accessible from internet.

If you added custom AdGuard Home rules that use `dnsrewrite=SERVFAIL` to skip a
VPN exit node, change those rules to `dnsrewrite=REFUSED`. AdGuard Home migrates
the two bundled rules automatically.

## Reset:
Remove all settings, vpn configs and return initial state of service:
```shell
docker stack rm antizapret || docker compose down --remove-orphans
rm -rf config/*
git restore config
```

# Documentation

## FAQ (Frequently Asked Questions)

1. How to get VPN configs?
    - OVPN:
        1. https://%your-server-ip%:3443/certificates
        1. Create Certificate
        1. Enter Any Name and leave all other fields as is
        1. Click "Create". New certificate will appear in the list.
        1. Click on certificate name in the list to download it.
    - Wireguard or Amnezia:
        1. Go to https://%your-server-ip%:4443 or https://%your-server-ip%:5443
        2. Click "New"
        3. Enter any name.
        4. Create client
        5. Click download button in the list.
        6. QR Codes dont work for Amnezia Wireguard, because config is too big for QR code
2. Which Amnezia Wireguard client to use?
   A recommended client for Amnezia Wireguard is AmneziaWG:
    - [Android (Google Play)](https://play.google.com/store/apps/details?id=org.amnezia.awg)
    - [iOS (App Store)](https://apps.apple.com/app/amneziawg/id6478942365)
    - [Windows (GitHub)](https://github.com/amnezia-vpn/amneziawg-windows-client/releases)
3. Why don't OpenVPN client connect to server?
   Most providers block openvpn protocol, especially to foreign IPs. 
   The symptoms are: client connects, but after few transferred bytes server stops responding and connection is terminated.
   
   - By default, an openvpn container uses light obfuscation of UDP packets.  
     It works on most clients (including routers) but still can be blocked by providers.  
     See [OBFUSCATE_TYPE](#openvpn) env.  
     Try to change it from default `1` (light) to `2` (strong) or `0` (off).
   - Use cascade connection or swarm mode [cascade](#vpn--hosting-block)
4. Why can VPN connection be slow and have a lot of dropped packets?
   1. First, use reproducible test to detect issues: [Test speed with iperf3](#test-speed-with-iperf3)
   2. Check if CPU on your hosting is not overloaded during iperf test. 
   3. Ensure kernel modules for your VPN are installed and working: [OVPN DCO](#enable-openvpn-data-channel-offload-dco),  [Amnezia Wireguard Kernel Extension](#enable-amnezia-wireguard-kernel-extension). 
   4. Some inexpensive hostings have very slow CPUs, so even with all kernel modules installed, connection speed will not exceed 100 Mbit/s.
   5. Most routers have slow CPUs and provide only 30-60 Mbit/s via openvpn. Try to use Wireguard or Amnezia Wireguard if router supports it or update router to newer model.
   6. By default, new wireguard and openvpn setups use low MTU `1280`,  to ensure stable connection in all conditions. You can increase up to `1480` to sligtly increase speed.
      
      First, check if your VPN connection has issues with default MTU.  
      - MacOs: `ping -D -s 1100 youtube.com`
      - Linux: `ping -M do -s 1100 youtube.com`
      - Windows: `ping youtube.com -f -l 1100`

      For old setups you need manually reduce MTU in settings:
      - Wireguard/Amezia:
        MTU Must be lower on both server and client.
          1. Go to http://wireguard.antizapret:51821 or http://wireguard-amnezia.antizapret:51821 
          1. Go to `/admin/interface` and set MTU there too.
          1. click on client config icon. Lower MTU to `1280` and save.
          1. Download and apply new config to your client.
          1. [Test speed with iperf3](#test-speed-with-iperf3)
      - OpenVPN:
          1. Go to http://openvpn-ui.antizapret:8080/ov/config and add `tun-mtu 1200` and `mssfix 1232` to your server config.
          1. Save Config and restart server.
          1. Add `tun-mtu 1200` and `mssfix 1232` to your client.conf
          1. `tun-mtu 1200` limits packets inside the tunnel, while `mssfix 1232` leaves room for OpenVPN and IPv6/UDP overhead on a 1280-byte path.
   7. If nothing helps, try another hosting and/or [cascade](#vpn--hosting-block)
5. How to debug issues with VPN?
   1. Check if the VPN connection is established and the DNS server is working:
      ```shell
      > nslookup youtube.com
      
      Server:		14.16.0.1
      Address:	14.16.0.1#53
      
      Non-authoritative answer:
      Name:	youtube.com
      Address: 14.16.13.209
      ```
   2. Check if browser dont use DoH/Secure DNS.
   3. Check DIST filters have loaded and have non 0 rule counters: http://adguard.antizapret:3000/#filters
   4. Check DNS resolution steps: http://adguard.antizapret:3000/#logs?response_status=all&search=youtube.com
      The number of requests depends on domain rules, ASN fallback, CNAME chains and caching.
      See: [DNS resolving algorithm](#dns-resolving-algorithm)
   5. For DNS timeouts, see [Swarm connectivity diagnostics](#dns-timeouts-in-adguard-checking-swarm-connectivity).

### DNS timeouts in AdGuard: checking Swarm connectivity

Run `docker node` and `docker service` commands on a manager.

#### 1. Identify the DNS server that is timing out

```shell
docker service logs --since 10m --tail 200 --timestamps antizapret_adguard
```

Check `upstream=` / `addr=` and the error text. A request to CoreDNS timing out:

```text
[error] dnsproxy: response received upstream_type=main addr=coredns:53 proto=udp status="exchanging with coredns:53 over udp: read udp 10.200.0.33:53380->10.200.0.18:53: i/o timeout"
```

If only `coredns:53` times out while external upstreams such as Google and Cloudflare respond, investigate `AdGuard → CoreDNS → az-world/az-local`. This does not yet prove packet loss: processing further down the chain may be slow, or a response may be lost on its return path.

Do not confuse the upstream server with the AdGuard client. An external upstream timing out:

```text
[error] dnsproxy: response received upstream_type=custom client_name=coredns addr=https://8.8.8.8:443/dns-query proto=tcp status="… Client.Timeout exceeded while awaiting headers"
```

Here `client_name=coredns` identifies the client; **Google DNS** timed out. Also check external DNS connectivity, outbound HTTPS and upstream errors in this case. Compare errors within the same time window, preferably for the same domain. Requests and responses are also available in the [AdGuard query log](http://adguard.antizapret:3000/#logs).

#### 2. Check node availability

```shell
docker node ls
```

```text
ID                         HOSTNAME   STATUS   AVAILABILITY   MANAGER STATUS   ENGINE VERSION
ce9ydb2mezb20hvdgtyksdec4 *  az-local   Ready    Active         Leader           29.9.0
x0ft0wbjotegkj0o6z51h47r8    az-world   Ready    Active                          29.9.0
```

Expect `Ready` and `Active`, with `Leader` or `Reachable` for managers. For `Down` / `Unknown`, check host connectivity and the Docker daemon; `Drain` / `Pause` affect task placement. `Ready` confirms Swarm management connectivity, but does not prove that the overlay data path works.

#### 3. Check services and task history

```shell
docker service ls
docker service ps --no-trunc antizapret_adguard antizapret_coredns antizapret_az-local antizapret_az-world
```

```text
NAME                  MODE         REPLICAS   IMAGE
antizapret_adguard     replicated   1/1        xtrime/antizapret-vpn-adguard:6.9.2
antizapret_az-local    replicated   1/1        xtrime/antizapret-vpn:6.9.4
antizapret_az-world    replicated   1/1        xtrime/antizapret-vpn:6.9.4
antizapret_coredns     replicated   1/1        xtrime/antizapret-vpn-coredns:6.6.4
```

```text
NAME                       NODE       CURRENT STATE       ERROR
antizapret_coredns.1        az-local   Running 2 days ago
 \_ antizapret_coredns.1   az-local   Failed 2 days ago   "task: non-zero exit (255)"
```

Expect `1/1` for these DNS services. Investigate `0/1`, `Pending`, `Rejected` or repeated recent `Failed` tasks using `ERROR` and service logs. `docker service ls` does not show restart history; [docker service ps](https://docs.docker.com/reference/cli/docker/service/ps/) does. Repeat after 30–60 seconds: current task IDs should remain the same and their running time should increase. An old failure after an update or reboot does not by itself indicate a current problem.

#### 4. Correlate logs with test queries

```shell
docker service logs --since 10m --tail 200 --timestamps antizapret_coredns
docker service logs --since 10m --tail 200 --timestamps antizapret_az-local
docker service logs --since 10m --tail 200 --timestamps antizapret_az-world
```

```text
antizapret_coredns.1.…@az-local | [INFO] 10.200.0.33:51045 - 47063 "A IN example.com. udp 52 false 1232" NOERROR qr,rd,ra,ad 94 0.071461249s
antizapret_az-local.1.…@az-local | Request: [10.200.0.33:38244] (udp) / 'example.com.' (A)
antizapret_az-local.1.…@az-local | Reply: [10.200.0.33:38244] (udp) / 'example.com.' (A) / REFUSED
antizapret_az-world.1.…@az-world | Request: [10.200.0.33:43260] (udp) / 'example.com.' (A)
antizapret_az-world.1.…@az-world | Reply: [10.200.0.33:43260] (udp) / 'example.com.' (A) / RRs: A,A
```

Look for DNS `Request:` / `Reply:` lines and CoreDNS query logs, rather than just HTTP `/config-md5/` requests. DNS logging is enabled by default in this project. An exit node may intentionally return `REFUSED` when a domain does not match its rules, causing CoreDNS to try the next upstream. When `az-world` answers successfully, the same query need not appear at `az-local`.

To test each DNS server separately, run these commands on the **host running the AdGuard container** (usually `az-local`):

```shell
ADGUARD_ID=$(docker ps -q --filter label=com.docker.swarm.service.name=antizapret_adguard --filter status=running | head -n 1)
docker exec "$ADGUARD_ID" busybox nslookup -type=a -retry=1 -timeout=5 example.com coredns.antizapret
docker exec "$ADGUARD_ID" busybox nslookup -type=a -retry=1 -timeout=5 example.com az-world.antizapret
docker exec "$ADGUARD_ID" busybox nslookup -type=a -retry=1 -timeout=5 example.com az-local.antizapret
```

```text
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 47063
example.com.  300  IN  A  14.18.138.112
example.com.  300  IN  A  14.18.138.111
```

If `ADGUARD_ID` is empty, find the correct host using `docker service ps antizapret_adguard`; `docker ps` only lists local containers. `NOERROR` and `SERVFAIL` both mean a DNS response arrived. `communications error … timed out` / `no servers could be reached` mean no response arrived within the configured timeout.

These probes bypass AdGuard's cache. To test the full chain, run `nslookup youtube.com 14.16.0.1` on a VPN client; a cached answer or domain-specific upstream may bypass CoreDNS. Direct exit-node probes test the path from AdGuard; check the path from CoreDNS using logs for the same query. CoreDNS may log a query only after processing completes, so wait for a response or timeout.

If `docker service logs` reports `incomplete log stream`, missing lines do not prove that queries are missing. Find the current task with `docker service ps` and read local logs on its host, for example for `az-world`:

```shell
docker ps --filter label=com.docker.swarm.service.name=antizapret_az-world
AZ_WORLD_ID=$(docker ps -q --filter label=com.docker.swarm.service.name=antizapret_az-world --filter status=running | head -n 1)
docker logs --since 10m --tail 200 --timestamps "$AZ_WORLD_ID"
```

#### 5. Check the firewall and network between servers

If the Docker Swarm overlay network is down, the DNS probes from step 4 to unreachable containers will time out: `communications error … timed out` / `no servers could be reached`. Nodes may still be `Ready` and services may have all replicas running.

Also check whether `az-world` is reachable from the AdGuard container on `az-local`:

```shell
docker exec "$ADGUARD_ID" ping -c 4 -W 2 az-world.antizapret
```

If the overlay network is down, ping will receive no replies either (`100% packet loss`). If DNS queries time out and ping fails, check the firewall and network between servers. A failed ping alone may also be caused by ICMP filtering.

1. Check the firewall on **both servers**: UFW, iptables rules or whichever firewall is in use. It must allow traffic between Swarm nodes, including forwarded container traffic.
2. For cloud servers, also check the provider's network rules (security groups).
3. Make sure the following [Docker Swarm ports and protocols](https://docs.docker.com/engine/swarm/swarm-tutorial/#open-protocols-and-ports-between-the-hosts) are allowed between nodes:
   - TCP `2377` — access to managers;
   - TCP and UDP `7946` — communication between nodes;
   - UDP `4789` — overlay network traffic (unless the data path port was changed);
   - IP protocol `50` (ESP) — encrypted overlay traffic. This is a protocol, not port `50`.
4. For Yandex Cloud / 1:1 NAT, check the [encrypted overlay network issue](#yandex-cloud-no-connectivity-between-az-local-and-az-world).

Allow these connections only between Swarm nodes. After correcting the rules, repeat the DNS probes from step 4 and check the logs.

### Yandex Cloud: no connectivity between az-local and az-world

If `az-local` runs in Yandex Cloud (yandex.cloud), missing connectivity to `az-world` may be caused by Docker Swarm overlay encryption with 1:1 NAT. According to the [Yandex Cloud documentation](https://yandex.cloud/en/docs/compute/concepts/network), a VM's public IP is mapped through NAT to its internal address, such as `10.128.0.22`. Docker/Moby has an [open issue #37115](https://github.com/moby/moby/issues/37115) describing similar symptoms on AWS/GCE: encrypted overlay traffic fails to transit 1:1 NAT. The workaround is to disable overlay network encryption.

An additional symptom is nonzero rule counters for `az-local` but zero counters for `az-world` in [AdGuard filters](http://adguard.antizapret:3000/#filters). This is a reason to check connectivity between nodes and filter loading; zero counters alone do not prove a NAT issue.

To apply the workaround:

1. Add this override to `docker-compose.override.yml`:
   ```yaml
   networks:
     default:
       driver_opts:
         encrypted: !reset null
   ```
   `!reset null` removes the inherited `encrypted` option while preserving the other network settings. Do not use `encrypted: "false"`: the presence of this option enables encryption.
2. On the primary/manager node, remove the stack:
   ```shell
   docker stack rm antizapret
   ```
3. Wait for the services and the `antizapret_default` overlay network to be removed. Check `docker stack ls` and `docker network ls`. If the network remains after the services are removed, delete it manually:
   ```shell
   docker network rm antizapret_default
   ```
4. Redeploy the entire stack with the updated configuration:
   ```shell
   docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:6 compose2swarm | docker stack deploy --prune -c - antizapret
   ```
5. Check connectivity to `az-world` and whether its AdGuard filters update.

Restarting containers or updating the stack alone is insufficient: the existing network must be recreated. VPN service will be unavailable while the stack is removed and redeployed. Removing `encrypted` disables Docker encryption of overlay traffic between servers; the client VPN connection remains encrypted.

## DNS resolving algorithm

The diagrams show IPv4 (`A`) queries. AdGuard uses the ClientIDs `az-local`, `az-world` and `az-resolver` to apply different rules and upstreams to internal requests. AdGuard's default configuration disables `AAAA` responses.

### Docker Swarm

```mermaid
flowchart TB
    client["VPN client"] --> adguard["AdGuard Home"]
    adguard -->|Blocked| blocked["Blocking response"]
    adguard -->|Domain-specific upstream| external["External DNS"]
    adguard -->|Ordinary query| core["CoreDNS"]
    core --> world["az-world (dnsmap)"]
    world -->|Domain or ASN match| world_ip["VPN address: 14.18.0.0/15"]
    world -->|REFUSED or upstream skipped| local_exit["az-local (dnsmap)"]
    local_exit -->|Domain or ASN match| local_ip["VPN address: 14.16.0.0/15"]
    local_exit -->|REFUSED or upstream skipped| direct_dns["AdGuard direct DNS (coredns client)"]
    direct_dns --> external
    adguard -.->|Primary upstream fails| fallback_dns["AdGuard fallback DNS"]
```

### Single node (Docker Compose)

```mermaid
flowchart TB
    client["VPN client"] --> adguard["AdGuard Home"]
    adguard -->|Blocked| blocked["Blocking response"]
    adguard -->|Domain-specific upstream| external["External DNS"]
    adguard -->|Ordinary query| core["CoreDNS"]
    core --> local_exit["az-local (dnsmap)"]
    local_exit -->|Domain or ASN match| local_ip["VPN address: 14.16.0.0/15"]
    local_exit -->|REFUSED or upstream skipped| direct_dns["AdGuard direct DNS (coredns client)"]
    direct_dns --> external
    adguard -.->|Primary upstream fails| fallback_dns["AdGuard fallback DNS"]
```

In Swarm, CoreDNS tries `az-world`, then `az-local`, then AdGuard via the `coredns` client, which uses external resolvers. A `REFUSED` reply immediately passes the query to the next upstream. CoreDNS returns an upstream `SERVFAIL` to the client. Any DNS response counts as reachable for health checks.

On a network error, `max_connect_attempts 1` stops the current query with `SERVFAIL`. CoreDNS starts background checks at a one-second interval. With `max_fails 3`, CoreDNS 1.15.0 skips the upstream after four consecutive failed checks and restores its priority after the first successful check. The delay depends on network timeouts.

CoreDNS preserves the upstream TTL, so cached fallback answers can outlive an outage. Every 5 seconds, the configuration job refreshes the list of upstreams from Docker DNS. If all addresses disappear, the last valid Corefile stays in use.

When upgrading separately, update CoreDNS first, then AdGuard and the exit nodes. On startup, the AdGuard entrypoint updates the two bundled routing rules for `az-local` and `az-world` to `REFUSED`. AdGuard refreshes subscriptions through its regular update process. Update custom routing rules separately if they still use `SERVFAIL` to skip an exit.

In single-server Compose, CoreDNS uses only `az-local` before falling back to AdGuard. Both local and world domain lists use the `az-local` ClientID, and `ASN_FILES` includes both generated ASN lists. If AdGuard cannot reach its primary upstream, it can use its own [fallback resolvers](#adguard-upstream-dns).

### Inside an exit node: domains and ASN

```mermaid
flowchart TB
    query["Original A query"] --> exit_query["AdGuard using az-local or az-world"]
    exit_query -->|NOERROR with A records| mapped["Virtual IPv4 addresses and DNAT"]
    exit_query -->|REFUSED| resolver["AdGuard using az-resolver"]
    exit_query -->|Other response| original["Return the response to CoreDNS"]
    resolver -->|NOERROR with A records| asn_match{"ASN or organization match?"}
    resolver -->|Other response| original
    asn_match -->|Yes| mapped
    asn_match -->|No| refused["Return REFUSED to CoreDNS"]
```

1. `dnsmap` sends the original query to AdGuard using the DoH protocol over internal HTTP at `/dns-query/<CLIENT>`, with `<CLIENT>` set to `az-local` or `az-world`. The default AdGuard DoH port is `3000`.
2. For that client, a matching domain include cancels AdGuard's default `REFUSED` rewrite unless an important exclusion also matches. If the response contains IPv4 addresses, `dnsmap` maps them immediately; it does not check ASN or query `az-resolver` in this branch.
3. If the first response is `REFUSED`, `dnsmap` sends the same original query with ClientID `az-resolver`. The default upstreams for this client are Cloudflare, Google and Quad9, rather than CoreDNS.
4. A matching domain exclusion also returns `REFUSED` for `az-resolver`, stopping the ASN check after blocking the ordinary include at the first request. Other resolver errors are also returned without creating mappings.
5. If direct resolution succeeds, `dnsmap` checks the returned IPv4 addresses in the MaxMind ASN database. If any address matches an ASN number, organization substring or organization regex, all IPv4 addresses in that response are mapped through this exit node. With no matching address, the original `REFUSED` is returned to CoreDNS.
6. When mapping addresses, `dnsmap` removes CNAME records, replaces A records with virtual addresses under the original query name, and sets their TTL to 300 seconds. It installs DNAT mappings from the virtual addresses to the real addresses.

For an `HTTPS` query, `dnsmap` uses a separate `A` lookup for ASN matching when the exit's ClientID returns `REFUSED`. It strips IPv4 and IPv6 address hints from returned HTTPS records and drops records that require those hints. An empty answer creates no mappings. A failure to install mappings returns `SERVFAIL`. The default address pools and rule files are described in [Routing rules: include, exclude and ASN](#routing-rules-include-exclude-and-asn).

### CNAME resolution and direct exceptions

CoreDNS forwards answers without re-querying each CNAME target. `dnsmap` checks the resolved IPv4 addresses against MaxMind ASN rules to route CDN traffic.

The bundled `lists/exclude.txt` loads Steam, PlayStation and Rockstar domain lists from v2fly. AdGuard's **Direct Access Rules** filter returns important `REFUSED` rewrites for `az-local`, `az-world` and `az-resolver`, overriding ordinary custom/dist includes and preventing ASN routing. CoreDNS then reaches the direct AdGuard upstream. Independent IP routes still apply. The new list supplies AdGuard rules only; it does not remove entries from include lists.

### Reading the query log

When inspecting domain and ASN routing, the AdGuard log can show:

| Client | Response | Meaning |
|---|---|---|
| `az-world` or `az-local` | `REFUSED` | No include matched, or an important exclusion overrode it; a resolver request follows |
| `az-resolver` | `NOERROR`, real IPv4 addresses | Direct resolution for the subsequent ASN check |
| `az-resolver` | `REFUSED` from an exclusion | Neither domain nor ASN routing is used for this query |
| Original VPN client | `NOERROR`, `14.18.*` or `14.16.*` | An exit node mapped the addresses through the VPN |

A `REFUSED` entry for an exit ClientID alone does not prove that the exit was skipped: inspect the following `az-resolver` request and the `ASN match` messages in the exit container's logs. If all exits return `REFUSED`, a query from `coredns` to an ordinary upstream provides the direct answer. Caching and CNAME chains change the number of log entries per client query.

## Routing rules: include, exclude and ASN

Distribution (`dist`) domain, IP and ASN lists are enabled by default. AdGuard Home automatically refreshes the bundled domain lists from GitHub through the list adapter. The antizapret container downloads and updates the IP and ASN lists from GitHub separately. No manual rules are needed for the standard setup. Custom files are optional: use them only to add your own entries or exclude entries from the supplied lists.

Use custom files to route domains and IP networks through the VPN or exclude them. Domain exclusions take priority over ordinary domain includes and ASN routing. IP and ASN exclusion files remove matching rule text from their respective lists; domain exclusions do not remove independent IP/CIDR routes.

### Custom rule files

Files are stored in `./config/antizapret/custom/` on the corresponding exit node and mounted into `/root/antizapret/config/custom/` inside the container. In Swarm mode, edit domain files on the node whose domain lists you want to change; `az-local` and `az-world` use the same filenames on their respective hosts.

| Include file | Exclude file | What it controls |
|---|---|---|
| `include-hosts-custom.txt` | `exclude-hosts-custom.txt` | Domain lists served by this exit node; exclusions also feed important AdGuard rules for `az-local`, `az-world` and `az-resolver` |
| `include-ips-custom.txt` | `exclude-ips-custom.txt` | Local IPv4 addresses and CIDR prefixes |
| `include-ips-world-custom.txt` | `exclude-ips-world-custom.txt` | World IPv4 addresses and CIDR prefixes |
| `include-asn-custom.txt` | `exclude-asn-custom.txt` | Local ASN and organization rules |
| `include-asn-world-custom.txt` | `exclude-asn-world-custom.txt` | World ASN and organization rules |

### Including domains

Add one hostname per line to `include-hosts-custom.txt`, without a URL scheme or path:

```text
example.com
subdomain.example.net
```

A hostname becomes an AdGuard rule such as `@@||example.com^$dnsrewrite,client=az-local` (or `client=az-world` on the world node). It enables VPN address rewriting for the domain and its subdomains. Include lists also accept slash-delimited regular expressions, for example `/^service[0-9]+\.example\.net$/`.

For custom AdGuard rules and external domain lists, see [Adding Domains](#adding-domains).

### Excluding domains

Add extended regular expressions to `exclude-hosts-custom.txt`. Use expressions without surrounding `/` so that the same pattern works for both list filtering and the generated AdGuard rule. For example:

```text
^example\.com$
(^|\.)example\.net$
^steampipe\.akamaized\.net$
```

The first pattern removes the exact `example.com` list entry; the second matches `example.net` and its subdomain entries. Dots are escaped because these files contain regex patterns. Domain list filtering is case-sensitive.

Domain exclusions have two effects:

1. The list adapter removes matching input lines from lists with `filter_custom=1` (the default).
2. AdGuard loads exclusions from both exit nodes as important `REFUSED` rewrite rules for `az-local`, `az-world` and `az-resolver`, overriding ordinary includes and stopping ASN fallback.

The adapter filters list entries, not all hostnames covered by the resulting AdGuard rules. Excluding `subdomain.example.com` does not remove an `example.com` entry, but the generated important AdGuard exclusion still overrides that parent-domain include for matching queries. The routing order is **exclude > include > ASN**. Rules entered directly in AdGuard retain its native semantics: an explicit `@@…$dnsrewrite,important` can override an exclusion. The two default `||*^$dnsrewrite=REFUSED` rules stay without `important` so ordinary includes can cancel them.

Because both exclusion filters target all three internal clients, an exclusion loaded from either node also applies to the other node. Excluding a hostname does not remove independent IP/CIDR routes. CoreDNS no longer re-queries CNAME targets separately.

The bundled `lists/exclude.txt` is separate from these custom regex files: it uses v2fly syntax and only supplies the **Direct Access Rules** AdGuard filter. It never removes input lines from include lists. The existing `filter_custom` option keeps its text-filtering behavior for `exclude-hosts-custom.txt`.

For example, an ordinary include for `example.com` can coexist with this generated exclusion:

```text
||direct.example.com^$dnsrewrite=REFUSED,client=az-local|az-world|az-resolver,important
```

Queries for `direct.example.com` and its subdomains bypass domain and ASN routing on both exit nodes. The final AdGuard request from `coredns` is outside the exclusion's client scope and returns the direct answer.

### Adding ASNs

ASN rules route domains through a VPN node based on the network that owns their resolved IPv4
addresses. When the regular AdGuard request for `az-local` or `az-world` returns `REFUSED`,
`dnsmap` resolves the domain directly through the `az-resolver` client and checks A
records in the MaxMind ASN database. If at least one address matches a rule, all IPv4 addresses
from that DNS response are mapped through the corresponding VPN node. If there are no A records
or none of their networks match, the original filtered response is preserved.

Each non-empty line may contain:

- An exact ASN number: `AS13335` or `13335`
- A case-insensitive substring of the raw MaxMind organization name: `Cloudflare`
- A case-insensitive regular expression enclosed in `/`: `/\bg-?core\b/`

An exact ASN can be restricted to a DNS query hostname with `domain:` or `regexp:`:

```text
AS15169 domain:googlevideo.com
AS15169 domain:youtube.com
AS21395 regexp:^rr?[0-9]+---sn-example\.googlevideo\.com$
```

`domain:` matches the domain and its subdomains. `regexp:` matches the queried hostname using Python regular expressions. Both ignore case and the final DNS dot. Each line requires both the ASN and hostname to match; separate lines are alternatives. Use one matcher per line, repeating the ASN to list multiple domains. Commas are part of a regular expression, not list separators. These prefixes follow the domain matcher notation used by v2fly; ASN conditions are a project extension.

Replace an unrestricted ASN entry when adding restrictions: a remaining `AS15169` or matching organization rule still routes all domains in that network. Invalid conditions reject the new list; a running resolver retains its previous rules.

Include lists support comments starting with `#`, on separate lines or after a rule. The same comment syntax is supported in exclude files. Distribution rules
from `ASN_URL` and `ASN_WORLD_URL` are combined with the respective custom include files. Exclude
files are applied case-insensitively before the runtime lists are generated.

ASN exclusions use literal, case-insensitive matching with word boundaries (`grep -F -i -w`). `AS15169` removes all lines containing that token, including `domain:` and `regexp:` rules, but does not match `AS151690` or the bare form `15169`. Use the number format written in the include list. A condition can narrow the excluded text; regex syntax in an exclusion is treated literally. Organization exclusions also match whole words: `Cloudflare` removes `Cloudflare Inc.` but not `NotCloudflare`. Remaining organization rules can still match the network. ASN exclusions do not remove independent domain or IP rules.

In single-server Compose mode, `ASN_FILES` points `az-local` to both resulting ASN files, so both
lists are routed through the local exit node. In Swarm mode, each exit service receives only its own
ASN file.

For filter debugging, `dnsmap` logs the IP address, ASN, and organization for both matching and
non-matching networks. `ASN data not found` means that MaxMind has no record for the address.
Empty addresses and `0.0.0.0` are ignored without a database lookup. A successful match also
prints the exact ASN, substring, or regex rule that triggered routing.

### Adding IPs/Subnets

Use these files for custom IP routes:

- Local networks: `./config/antizapret/custom/include-ips-custom.txt` and `./config/antizapret/custom/exclude-ips-custom.txt`.
- World networks: `./config/antizapret/custom/include-ips-world-custom.txt` and `./config/antizapret/custom/exclude-ips-world-custom.txt`.

Add IPv4 addresses or CIDR prefixes, one per line, to the corresponding include file:

```text
192.0.2.10
198.51.100.0/24
```

The custom include file is combined with the distribution list from `IPS_URL` (local) or `IPS_WORLD_URL` (world). The corresponding exclude file filters that combined list using extended regular expressions. To remove the two example entries, add:

```text
^192\.0\.2\.10$
^198\.51\.100\.0/24$
```

This is text filtering, not subnet subtraction: excluding `198.51.100.10` does not remove it from an included `198.51.100.0/24`. Unlike domain and ASN rules, IP lists create routes for real addresses without DNS address rewriting. Removing an IP entry does not disable VPN routing triggered by a domain or ASN rule, and `exclude-hosts-custom.txt` does not remove IP routes.

The VPN client also needs routes for these real addresses. OpenVPN generates push routes from the IP lists; WireGuard/AmneziaWG adds them to its default AllowedIPs when `WG_ALLOWED_IPS` is unset. After changes, reconnect OpenVPN clients and export/apply updated WireGuard configurations, or use BGP on supported routers.

### Direct DNS resolution for domains on VPN-listed CDN networks

The bundled **Direct Access Rules** filter loads `lists/exclude.txt` using `format=v2fly&exclude=1`. Steam, PlayStation and Rockstar use direct resolution even on VPN-listed CDN ASNs. On startup, the updated AdGuard container adds this filter when missing and migrates the standard **Excluded Custom Local/World Rules** URLs to `exclude=1&regex=1`, preserving filter IDs and enabled states. The next Docktinel maintenance run refreshes cached filters and clears AdGuard's DNS cache. User rules and Custom include filters are preserved. The old bundled Steam/Rockstar upstream entry is removed.

The separate **Direct Access Rules - IP Checkers** filter loads the v2fly `category-ip-geo-detect` list directly. It keeps IP-checking services direct and can be disabled independently of the gaming exclusions.

For your own exceptions, add a regular expression to `exclude-hosts-custom.txt`. This filters domain list entries and prevents ASN fallback for matching names. Important exclusions also override ordinary include rules covering a broader parent domain. Independent IP routes can still route traffic through VPN.

A domain-specific upstream remains an option for bypassing the complete exit chain: add `[/example.com/]https://1.1.1.1/dns-query` under **Settings → DNS settings → Upstream DNS servers**, keeping `coredns` and the other upstreams. Clear DNS caches after changing rules.

### Updating and checking rules

Exit containers check file metadata every 30 seconds and recalculate checksums only after changes. Rebuilding lists may take longer while remote lists are being downloaded. AdGuard detects configuration changes, refreshes its filters and clears its DNS cache. Edit files on the correct exit host in Swarm mode.

After an update, inspect the generated filter in AdGuard, clear the device's DNS cache and repeat the lookup. Addresses in `14.16.0.0/15` indicate the local VPN node; `14.18.0.0/15` indicate the world node. If an exclusion does not work, check the query log for both the original domain and its CNAME targets, the client (`az-local`, `az-world` or `az-resolver`), and the matching rule. ASN matches are also logged by `dnsmap`.

[Online DPI check](https://hyperion-cs.github.io/dpi-checkers/ru/tcp-16-20/)

You can also check blocked ASNs from a Docker host using DPI Detector. Run this command on the network you want to test:

```shell
docker run --rm -it --pull=always ghcr.io/runnin4ik/dpi-detector:latest --tests 3
```

Rebuild IP and ASN lists manually with `docker exec $(docker ps -q --filter=name=az | head -n1) doall`. Docktinel maintenance jobs refresh domain exclusion matchers and AdGuard filters. [Container health](#container-health)

## Adding Domains
For custom include/exclude files, see [Routing rules: include, exclude and ASN](#routing-rules-include-exclude-and-asn). The following sections explain manual AdGuard rules, external domain lists and routing for a specific client.

### Adding Domains via rules
Open adguard panel: http://adguard.antizapret:3000/#custom_rules
Rules/syntaxes: https://adguard-dns.io/kb/general/dns-filtering-syntax/#basic-examples

By default, AdGuard returns `REFUSED` for internal requests from `az-local` and `az-world`. A domain rule with `@@` and `$dnsrewrite` allows the exit node to resolve and map that domain through the VPN unless an important exclusion matches. If no include allows the request, `dnsmap` queries `az-resolver`; an exclusion stops this request too, otherwise ASN rules are checked. When neither path matches, CoreDNS tries the next upstream. Regular client queries keep the standard AdGuard filtering behavior.


Examples:
```
@@||subdomain.host.com^$dnsrewrite,client=az-local
@@||*.host.com^$dnsrewrite,client=az-local
# az-world rules apply only in Swarm mode
@@||host.com^$dnsrewrite,client=az-world
@@||de^$dnsrewrite,client=az-world

@@/some_.*_regex/$dnsrewrite,client=az-local
```

### Adding Domains via lists
Also you can add any urls to blocklist. http://adguard.antizapret:3000/#dns_blocklist
Need to use adapter, to parse and adapt list in different formats.
 - Add domains for local exit node: `http://az-local.antizapret/list/?url=<ANY_URL>`
 - Add domains for the separate world exit node in Swarm mode: `http://az-world.antizapret/list/?url=<ANY_URL>`
 - In single-server Compose mode, use `az-local` for both kinds of domains.
Use plain domain lists, slash-delimited regex lists or JSON arrays of domain strings. In plain domain lists, only the first whitespace-separated token is used; trailing attributes and comments are ignored. `raw=1` and regex rules preserve spaces. Use `raw=1` for already formatted AdGuard rules; hosts-file IP/name pairs must be converted to domain names before using this adapter.

### List adapter options

 - `url` - download list from url
 - `file` - read local file. Used for include-host-{custom,dist}.txt
 - `filter_custom=1` - filter lists with rules from exclude-hosts-custom.txt.
 - `filter_dist=0` - filter lists with rules from exclude-hosts-dist.txt
 - `format=list` - `list`, `json`, or `v2fly`. JSON is detected from the response Content-Type; without `format=`, each line is processed as v2fly when it starts with `include:`, `domain:`, `full:`, `keyword:` or `regexp:` after trimming. Other lines use plain list parsing. This streams the source and its includes without buffering whole lists. Explicit `format=` takes priority; `raw=1` and `regex=1` disable automatic parsing.
 - `exclude=0` - by default, `exclude=1` emits important `REFUSED` rewrites for `az-local|az-world|az-resolver`, overriding ordinary includes and disabling ASN fallback. It forces `allow=0`, `suffix=1`, `raw=0` and disables custom/dist filtering for this exclusion source.
 - `client=az-local` - override the default client. Separate multiple clients with `|`. By default, equals to current instance.
 - `important` - add the AdGuard `important` modifier with `important=1` or omit it with `important=0`. Defaults to `0` for ordinary lists and `1` for exclusions.
 - `allow=1` - disable this option, to block domains from list for this exit node.
 - `raw=0` - dont modify rules
 - `suffix=1` - add "$dnsrewrite,client=xxx" to rules
 - `dnsrewrite=REFUSED` - set custom dnsrewrite value
 - `regex=0` - use `regex=1` to wrap each input line as an AdGuard regular expression rule

Incompatible modes return HTTP 400 before loading the source: `v2fly` with `raw=1` or `regex=1`, `raw=1` with `regex=1`, and `exclude=1` with `raw=1`.

`format=v2fly` supports bare domains, `domain:`, exact `full:`, `keyword:`, `regexp:`, `#` comments and recursive `include:filename`. Include attributes require all `@attr` and exclude all `@-attr`. Filenames resolve relative to the source; absolute HTTP(S) includes are an adapter extension used by `lists/exclude.txt`. Invalid rules, cycles and excessive nesting fail the request; errors after output begins abort the response. Incoming `&list` affiliations are not discovered automatically; include those rules explicitly.

Example: `http://az-local.antizapret/list/?format=v2fly&exclude=1&url=https://raw.githubusercontent.com/v2fly/domain-list-community/master/data/steam`.

### Routing a website through VPN for a specific client

To route a specific website through VPN for only one client:

1. Find the client's internal IP address in the corresponding VPN server panel or in the AdGuard Home query log.
2. Open the AdGuard Home clients page: http://adguard.antizapret:3000/#clients, add the IP address to the client list, and configure the following upstream DNS servers for it:
   ```text
   coredns
   [/*.antizapret/]127.0.0.11
   [/example.com/]udp://coredns.antizapret
   ```
3. Open the AdGuard Home DNS settings: http://adguard.antizapret:3000/#dns and add an upstream for the required domain:
   ```text
   [/example.com/]https://1.1.1.1/dns-query
   ```
4. Add `example.com` to `include-hosts-custom.txt`, or add the following rule on the custom filtering rules page: http://adguard.antizapret:3000/#custom_rules
   ```text
   @@||example.com^$dnsrewrite,client=az-local
   ```

After configuration, a regular local query in AdGuard Home returns the website's real IP address, while a query from the specified VPN client returns a rewritten internal IP address whose traffic is routed through the VPN.

## SOCKS5 and HTTP(S) Proxy (per-application routing)

DNS address rewriting handles connections made through domain names. A connection to a real IP address uses the VPN only if the client's routes and the IP/CIDR lists cover that address. Use a proxy when you want to route an entire application through an exit node without maintaining domain or IP lists.

`proxy` service is based on [3proxy](https://github.com/3proxy/3proxy) [container](https://github.com/tarampampam/3proxy-docker)
It's a solution for per-application routing.

### How it works

1. Connect to VPN (OpenVPN, WireGuard or Amnezia WireGuard)
2. Configure your application to use SOCKS5 or HTTP/HTTPS proxy via proxy settings or tools like [AntizapretSOCKS5](https://github.com/danayer/AntizapretSOCKS5) (Windows), ProxyBridge, Proxifier or proxy settings in a web browser.
3. All traffic from that application (including direct IP connections) will exit through the selected server node

Two proxy containers are available:
- **`proxy-local.antizapret`** — traffic exits through the **local** server
    - SOCKS5 port: `8118`
    - HTTP port: `8180`
    - HTTPS (local) via `https` container: `https://%your_ip%:8143`
- **`proxy-world.antizapret`** — traffic exits through the **world** server
    - SOCKS5 port: `8118`
    - HTTP port: `8180`
    - HTTPS (world) via `https` container: `https://%your_ip%:8243`

Authentication: Basic (SOCKS5/HTTP/HTTPS) configured via environment variables.
Authentication is required because the HTTPS proxy is accessible from the internet.

### How to disable HTTPS access from the internet

Without HTTPS it's safe to use a proxy with an empty username and password.

There are two options:
- Make https container ENV variables for proxy-local.antizapret and proxy-world.antizapret empty.
- Change the hostname in your docker-compose.override.yml, so caddy/https can't reach them by default proxy-local.antizapret.


### When to use proxy instead of DNS-based routing

| Scenario | DNS routing | Proxy |
|---|---|--------------------------|
| Application connects by domain | ✅ Works | ✅ Works                  |
| Application connects by IP | ❌ Not routed | ✅ Works                  |
| Large number of IPs to route | ❌ OpenVPN push routes limit | ✅ No limit               |
| Per-application exit node selection | ❌ | ✅ Choose local or world per app |

### Configuration

Add proxy services to `docker-compose.override.yml`:
```yml
  proxy-local:
    hostname: proxy-local.antizapret
    extends:
      file: services/proxy/compose.yml
      service: proxy
    environment:
      - PROXY_LOGIN=admin
      - PROXY_PASSWORD=password
    deploy:
      mode: replicated
      replicas: 1
      endpoint_mode: dnsrr
      placement:
        constraints: [ node.labels.location == local ]

  proxy-world:
    hostname: proxy-world.antizapret
    extends:
      file: services/proxy/compose.yml
      service: proxy
    environment:
      - PROXY_LOGIN=admin
      - PROXY_PASSWORD=password
    deploy:
      mode: replicated
      replicas: 1
      endpoint_mode: dnsrr
      placement:
        constraints: [ node.labels.location == world ]
```

> **Note:** `proxy-world` requires [Docker Swarm mode](#docker-swarm-multiple-exit-nodes-advanced) with two nodes.
> On a single server only `proxy-local` will work.

### Client setup

1. Connect to VPN
2. Configure the HTTPS proxy exposed by the `https` container in your application or browser:
    - **Host:** your server IP address or domain name
    - **Local proxy port:** `8143`
    - **World proxy port:** `8243`
    - **Username:** value of `PROXY_LOGIN`
    - **Password:** value of `PROXY_PASSWORD`

When connected to the VPN, the proxy containers are also available directly as `proxy-local.antizapret` and `proxy-world.antizapret`: SOCKS5 on port `8118` and HTTP on port `8180`.

## zapret2
zapret2 support is based on [bol-van/zapret2](https://github.com/bol-van/zapret2), an anti-DPI toolkit that can modify HTTP, TLS, and QUIC traffic, and uses the Docker packaging from [vernette/ss-zapret2](https://github.com/vernette/ss-zapret2) as the source of the bundled zapret2 files. In this container it runs on antizapret exit-node traffic and can be tuned with the variables below.

It is disabled by default because it can cause problems on some hostings. To enable anti-DPI processing for HTTP, TLS, and QUIC traffic passing through the antizapret exit node, add it to `docker-compose.override.yml`:

```yaml
services:
  az-local:
    environment:
      - ZAPRET_ENABLED=1
```

If the `az-world` Swarm node also suffers from DPI, enable it there too:
```yaml
services:
  az-world:
    environment:
      - ZAPRET_ENABLED=1
```

On the first start, the default zapret2 config is created at `./config/antizapret/zapret2/zapret.conf`.

When zapret2 is enabled, unmodified standard configs from previous versions are automatically updated when the container starts. Configs with user changes are preserved.

### Changing configuration
Edit `NFQWS2_OPT` in this file to tune HTTP, TLS, and QUIC strategies. To disable zapret2 again, set `ZAPRET_ENABLED=0`.


Apply config changes with the command for your deployment mode:

- Compose mode:
```shell
# Docker Compose
docker compose up -d
docker compose restart az-local
```

- Swarm mode, run on the primary/manager node
```shell
docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:6 compose2swarm | docker stack deploy --prune -c - antizapret
docker service update --force antizapret_az-local
docker service update --force antizapret_az-world
```

### Strategy selection
To search for working strategies, stop zapret2, run `blockcheck2.sh`, then start zapret2 again. In Docker Compose mode:

```sh
docker exec $(docker ps -q --filter=name=az-local) sh /opt/zapret2/init.d/sysv/zapret2 stop
docker exec $(docker ps -q --filter=name=az-local) sh /opt/zapret2/blockcheck2.sh
docker exec $(docker ps -q --filter=name=az-local) sh /opt/zapret2/init.d/sysv/zapret2 start
```

For a faster targeted search, pass domains and search options:

```sh
docker exec $(docker ps -q --filter=name=az-local) sh -c 'REPEATS=8 DOMAINS="youtube.com discord.com" /opt/zapret2/blockcheck2.sh'
```

## Cloudflare WARP

The official Cloudflare WARP client is included in the `antizapret` image but is
disabled by default. Enable it for an exit node in
`docker-compose.override.yml`:

```yaml
services:
  az-local:
    environment:
      - WARP_ENABLED=1
      - WARP_PROTOCOL=WireGuard
      - WARP_PORT=500
```

Use `az-world` instead for the world exit node. Apply changes with
`docker compose up -d`.

The defaults are WireGuard on UDP/500. For MASQUE, set `WARP_PROTOCOL=MASQUE`
and `WARP_PORT=443` (HTTP/3 with HTTP/2 fallback). `WARP_PORT=0` lets the client
choose its endpoint automatically. No fixed IP is bundled; DNS stays under
Antizapret control. With zapret2, non-default MASQUE UDP ports must also be
added to its firewall and strategy filters.

Registration is stored in `./config/antizapret/warp`. When `WARP_PROTOCOL`
changes, startup automatically replaces the registration; any license
association may need to be restored. Changing only the port keeps it.

### Docker Swarm

The same `WARP_ENABLED=1` setting works for `az-local` and `az-world` in Swarm.
Apply the override using the regular deployment command:

```shell
docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:6 compose2swarm | docker stack deploy --prune -c - antizapret
```


## Environment Variables

You can define these variables in docker-compose.override.yml file for your needs:

### Antizapret:
- `DNS=adguard` - AdGuard host used for DNS-over-HTTPS requests (default: `adguard`; DoH port: `3000`).
- `CLIENT=az-local` - AdGuard ClientID used by dnsmap. Set to `az-world` on the world node.
- `AZ_SUBNET=14.16.0.0/15` - subnet for virtual addresses of blocked hosts. The world node uses `14.18.0.0/15`.
- `ROUTES` - container names and their routed addresses/subnets, used to maintain routes between VPN services, DNS and exit nodes.
- `DOALL_DISABLED=` - skip list generation inside the container. Run one generator per `result` directory. If multiple containers share a directory, set `DOALL_DISABLED=1` on every reader. Swarm nodes with separate local directories can generate lists independently.
- `IPTABLES_SAVE_DISABLED=` - skip iptables rules restore on startup and save on shutdown.
- `WARP_ENABLED=0` - set to `1` to route exit-node traffic through Cloudflare WARP.
- `WARP_PROTOCOL=WireGuard` - tunnel protocol: `WireGuard` or `MASQUE` (case-sensitive).
- `WARP_PORT=500` - endpoint port, `1`–`65535`; `0` lets the client select its endpoint automatically. For MASQUE, normally use `443`.
- `IPS_URL=` - semicolon-separated URLs with IP prefixes for the local node. The merged result is written to `result/ips.txt`.
- `IPS_WORLD_URL=` - semicolon-separated URLs with IP prefixes for the world node. The merged result is written to `result/ips-world.txt`.
- `ASN_URL=` - semicolon-separated URLs with ASN numbers or organization names for the local node. The merged result is written to `result/asn.txt`.
- `ASN_WORLD_URL=` - semicolon-separated URLs with ASN numbers or organization names for the world node. The merged result is written to `result/asn-world.txt`.
- `ASN_FILES=` - semicolon-separated runtime ASN files read by `dnsmap`. Compose sets both `asn.txt` and `asn-world.txt` for `az-local`; Swarm sets only the corresponding file for each exit service.
- `TUNDRA_SOCKET` - Unix socket path for the Tundra-NAT64 external address translation protocol. dnsmap acts as the server; Tundra connects to this socket to resolve SIIT address pairs per translated packet. Set to empty string (default) to disable IPv6 egress via Tundra.
- `TUNDRA_INTERFACE=tundra` - Tundra TUN interface name for VIP `/32` routes. Must match the interface configured in `tundra-nat64.conf`.
- `TUNDRA_ROUTER_IPV4` - Tundra service address (must differ from the first subnet address (DNS, e.g. `14.16.0.1`) and must never be assigned as a SIIT VIP by dnsmap). Computed dynamically from `AZ_SUBNET` (`.254` of the subnet), e.g. `14.16.0.254` for `az-local`, `14.18.0.254` for `az-world`.
- `AAAA_PRIORITY=0` - when set to `1`, dual-stack domains (A+AAAA) are routed via Tundra-NAT64 using the AAAA address without requiring AdGuard `az-ipv6-*` authorization. This gives different ingress/egress addresses to help avoid IP-based bans. Default: `0` (AdGuard authorization decides).
- `IPV6_EGRESS_MAP=` - comma-separated `domain:group` pairs for per-domain IPv6 egress selection. `group` values: `local` (use `az-ipv6-local` AdGuard client for authorization), `world` (use `az-ipv6-world` AdGuard client), `direct` (IPv4-only, no IPv6 egress). Domains not in the map use the default `ipv6_client_id`. Note: `local`/`world` select the AdGuard authorization client; actual IPv6 traffic still uses the current node's Tundra interface. True per-domain routing through different physical exit nodes requires separate Tundra instances per exit and is not implemented in this release.
- `ZAPRET_ENABLED=0` - set to `1` to enable zapret2 traffic modification for HTTP, HTTPS, and QUIC traffic passing through the container. 
- `ZAPRET_CONFIG=/opt/zapret2/config/zapret.conf` - path inside the container to the zapret2 configuration file. The default config is created automatically on first start and is persisted at `./config/antizapret/zapret2/zapret.conf`.

### Adguard: 
- `ROUTES` - container names and their routed addresses/subnets. The route updater provides reachability to VPN clients and exit nodes; ClientIDs and client IPs are configured separately by the AdGuard entrypoint and Docktinel maintenance job.
- `AZ_WORLD_ENABLED=` - enables the separate `az-world` client, IP tracking, and world configuration checksum. Set automatically to `1` by `compose.swarm.yml`; leave unset in single-server Compose mode.
- `ADGUARDHOME_PORT=3000`
- `ADGUARDHOME_USERNAME=admin`
- `ADGUARDHOME_PASSWORD=`
- `ADGUARDHOME_PASSWORD_HASH=` - hashed password, taken from the AdGuardHome.yaml file after the first run using `ADGUARDHOME_PASSWORD`. Dollar sign `$` in hash must be escaped with another dollar sign: `$$`

### CoreDNS: 
- None

### Filebrowser:
- `FILEBROWSER_USERNAME=admin`
- `FILEBROWSER_PASSWORD=antizapret-browser` — new users require a non-common password of at least 12 characters. Existing users keep their password; change an explicitly configured `password` before recreating the container.

### Https:
- `PROXY_DOMAIN=` - optional domain shared by the HTTPS services and ocserv. If empty, the public IPv4 address is detected at startup.
- `PROXY_EMAIL=` - optional email for the Let's Encrypt account.
- `PROXY_IP=` - optional public IPv4 override for environments where automatic detection is unavailable.
- `PROXY_CERT_MODE=auto` - certificate mode: `auto` keeps a self-signed fallback while requesting an ACME certificate; `selfsigned` disables ACME requests.
- `PROXY_ACME_CA=https://acme-v02.api.letsencrypt.org/directory` - ACME directory URL. Use the Let's Encrypt staging directory while testing certificate issuance.
- `PROXY_HTTPS_PORT=444` - HTTPS port for the Dashboard and custom Caddy sites. Port `443/tcp` is reserved for ocserv Layer 4 traffic.

### OpenConnect (ocserv)
- `ROUTES` - list of VPN containers and their virtual addresses.
- `OC_DEFAULT_ADDRESS=10.1.164.x` - client address range; the value must end in `.x`.
- `OC_PORT=443` - internal TCP and UDP port. Caddy forwards all public `443/tcp` connections to it; UDP is published directly.
- `OC_USER=admin` - user created on the first start.
- `OC_USERPASS=password` - password assigned on the first start.
- `OC_SECRET=kvn` - ocserv camouflage secret.

### Openvpn
- `ROUTES`
- `OBFUSCATE_TYPE=1` - custom obfuscation level of openvpn protocol.
   - 0 - disable. Regular openvpn client mode, supported by all clients.
   - 1 - light obfuscation. Works with microtic and old keenetic routers
   - 2 - strong obfuscation. Works with most of the clients: openvpn official gui client, asus routers, new keenetic routers, openwrt routers.
- `AZ_SUBNET=14.16.0.0/14` - subnet for virtual blocked ips.

### Openvpn-ui
- `AZ_SUBNET=14.16.0.0` - base address of the virtual `/14` route pushed to clients; this UI setting is an address without a CIDR suffix.
- `OPENVPN_ADMIN_USERNAME=` - replace default username with your username
- `OPENVPN_ADMIN_PASSWORD=` - replace default password with your password
- `OPENVPN_EXTERNAL_IP` - external ip of your server, by default detected automatically
- `OPENVPN_DNS=14.16.0.1` - DNS address for clients. Must be in `AZ_SUBNET`
- `OPENVPN_LOCAL_IP_RANGE=10.1.165.0` - subnet for ovpn clients. Subnet can be viewed in adguard journal or in ovpn-ui panel

### Wireguard/Wireguard Amnezia
- `ROUTES` 
- `WIREGUARD_PASSWORD=` - password for admin panel (used during initial setup only, change password via web UI afterwards)
- `WIREGUARD_USERNAME=admin` - username for admin panel (used during initial setup only)
- `AZ_SUBNET=14.16.0.0/14` - subnet for virtual blocked ips.
- `WG_DEFAULT_DNS=14.16.0.1` - DNS address for clients. Must be in `AZ_SUBNET`
- `WG_PERSISTENT_KEEPALIVE=25`
- `PORT=51821` - admin panel port
- `INSECURE=true` - allow HTTP access to admin panel
- `DISABLE_IPV6=true` - disable IPv6 support
- `WG_PORT=51820` - wireguard server port
- `MTU=1280` - default MTU for WireGuard interface and new clients
- `EXPERIMENTAL_AWG=true` - enable AmneziaWG support (wireguard-amnezia only)
- `OVERRIDE_AUTO_AWG=awg`- environment variable to force the tunnel type: `awg` to always use AmneziaWG, `wg` to always use standard WireGuard; by default it’s unset and automatic detection is used, useful to override auto-selection and lock the mode.
- `BGP_ENABLE=false` - start bird BGP server. Server will push routes to clients (some routers). Clients will receive route updates without updating wg/awg config.

### SOCKS5 Proxy (deprecated, use proxy below)
- `SOCKS_USERNAME` - legacy alias for `PROXY_LOGIN`, used by the compatibility `socks` service.
- `SOCKS_PASSWORD` - legacy alias for `PROXY_PASSWORD`, used by the compatibility `socks` service.

### Proxy (http + socks5)
- `PROXY_LOGIN` - username for HTTP and SOCKS5 authentication.
- `PROXY_PASSWORD` - password for HTTP and SOCKS5 authentication. If the login or password is empty, authentication is disabled.
- `PROXY_PORT=8180` - HTTP port to listen
- `SOCKS_PORT=8118` - SOCKS5 port to listen
- `EXTRA_ACCOUNTS` - Additional login:password pairs. Example: `login:password;login2:password2`
- `EXTRA_CONFIG` - Raw 3proxy config lines injected before proxy/socks directives (empty by default)

## Container health

Each supervised container runs a Docktinel daemon. The daemon runs the registered startup and runtime checks, schedules maintenance jobs, and supervises helper processes. It launches their commands as child processes and publishes the results in a local state file.

- **Docker health.** Docker runs `docktinel healthcheck` separately. It reads the daemon's state file and checks that the daemon is alive and still updating it. A fresh `degraded` state passes. Three consecutive counted failures set `unhealthy`. The healthcheck can also stop the application if the daemon exits, its heartbeat expires, or a critical deadline is missed. [Docker healthcheck reference](https://docs.docker.com/reference/dockerfile/#healthcheck)
- **Restart.** Docktinel stops the application when a required startup task misses its deadline or a runtime check reaches its failure threshold. Compose restarts the container after exit under `restart: unless-stopped`. Swarm can also replace an unhealthy task. The generated Swarm policy retries indefinitely with a 1s delay. An explicit `deploy.restart_policy` takes precedence. [Swarm task replacement](https://docs.docker.com/engine/swarm/how-swarm-mode-works/services/)
- **Background work.** Docktinel restarts supervised helpers on exit. Failed periodic jobs report `degraded` and retry with backoff.
- **Route updates.** Where configured, `routes` starts with the container and runs continuously, refreshing routes every 10s by default. If it fails to start or exits, Docktinel retries the helper and the container keeps running.

### Checks and jobs by service

| Service | Startup checks and deadlines | Runtime checks and restart triggers | Background processes and jobs |
| --- | --- | --- | --- |
| `az-local`, `az-world` | <ul><li>Wait up to 8m for the dnsmap initialization marker.</li></ul> | <ul><li>Once a minute, `nslookup` must get `127.0.0.1` for `healthcheck.invalid.` from local dnsmap.</li><li>If WARP is enabled, check that it is connected once a minute.</li><li>Three failures in either check trigger a restart.</li><li>dnsmap exit also stops the main process.</li></ul> | <ul><li>`routes`</li><li>API</li><li>iperf3</li><li>dnsmap, started by the startup script.</li><li>`warp-svc`, when WARP is enabled.</li><li>zapret2, when enabled.</li><li>Check for configuration and list changes every 30s.</li><li>Run `doall` every 6h, starting after 6h.</li></ul> |
| AdGuard | <ul><li>Wait up to 60s for dependency DNS registration, then start with the addresses available.</li><li>Wait up to 5m for initialization.</li><li>Wait up to 5m for the local TCP listener on port 53, within the overall startup budget.</li></ul> | <ul><li>Check the local TCP listener on port 53 once a minute.</li><li>Three consecutive listener failures trigger a restart. Upstream and fallback DNS outages alone do not fail this check.</li></ul> | <ul><li>`routes`.</li><li>Maintenance every 10s.<ul><li>Reconcile client addresses.</li><li>Reinitialize DNS when dependencies change.</li><li>Refresh filters when their configuration changes.</li></ul></li></ul> |
| CoreDNS | <ul><li>Generate a Corefile from available upstream addresses within 1m.</li><li>Check local HTTP `/health` on port 8080 within 30s.</li></ul> | <ul><li>Check `/health` every 5s.</li><li>Three failures trigger a restart.</li><li>The forwarder checks failing upstreams every 1s.</li><li>Recovered upstreams regain their priority automatically.</li></ul> | <ul><li>Rediscover upstream addresses every 5s.</li><li>Keep the previous Corefile if all addresses are missing.</li><li>Reload when the Corefile changes.</li></ul> |
| HTTPS | <ul><li>Configure Caddy within 2m.</li><li>Check local HTTP `/healthz` on port 2018 within 30s.</li></ul> | <ul><li>Check `/healthz` every 5s.</li><li>Three failures trigger a restart.</li></ul> | <ul><li>Synchronize the ocserv certificate every 10s.</li><li>Use a fallback certificate when needed.</li><li>Retry after failed Caddy reloads.</li></ul> |
| WireGuard and AmneziaWG | <ul><li>Wait up to 8m for the initialization marker.</li><li>First-time database setup requests a restart to load the generated settings.</li></ul> | <ul><li>Check the IP-list checksum every 10s.</li><li>One failed check triggers a restart to apply the new routes.</li></ul> | <ul><li>`routes --vpn`.</li><li>Supervise BIRD when `BGP_ENABLE=true`.</li></ul> |
| OpenVPN | <ul><li>Wait up to 8m for the initialization marker.</li></ul> | <ul><li>Check the blocked-ranges checksum every 10s.</li><li>One failed check triggers a restart to apply the new routes.</li><li>A renewed CRL also requests a restart.</li></ul> | <ul><li>`routes --vpn`</li><li>OpenVPN log follower.</li><li>Rotate logs every 24h.</li><li>Check for CRL renewal every 24h.</li></ul> |
| OpenConnect (`ocserv`) | <ul><li>Wait for the shared HTTPS certificate, up to 180s by default.</li><li>Wait up to 8m for the initialization marker.</li></ul> | <ul><li>Check the IP-list checksum every 10s.</li><li>Check the active certificate and server identity every 10s.</li><li>Three consecutive failures trigger a restart, including a changed or unavailable certificate.</li></ul> | <ul><li>`routes --vpn`.</li></ul> |
| OpenVPN UI | <ul><li>Configure SQLite and the UI within 2m.</li><li>Check the local login page within 30s.</li></ul> | <ul><li>Check the login page every 5s.</li><li>Three failures trigger a restart.</li></ul> | — |
| HTTP/SOCKS proxy (`proxy-local`, `proxy-world`) | <ul><li>Check the local HTTP proxy listener within 30s.</li><li>Check the local SOCKS listener within the same deadline.</li></ul> | <ul><li>Check the HTTP proxy listener every 5s.</li><li>Check the SOCKS listener on the same run.</li><li>Three failures trigger a restart.</li></ul> | <ul><li>`routes --vpn`.</li></ul> |
| Dashboard | <ul><li>Generate the configuration and set up authentication within 30s.</li><li>Check authenticated local HTTP access to `/config.json` within 30s.</li></ul> | <ul><li>Check `/config.json` every 5s.</li><li>Three failures trigger a restart.</li></ul> | — |
| File Browser | <ul><li>Check local HTTP `/health` on port 80 within 30s.</li></ul> | <ul><li>Check `/health` every 5s.</li><li>Three failures trigger a restart.</li></ul> | — |
| Firewall | <ul><li>Restore the last applied IPv4 and IPv6 lists from the node's `firewall-lists` volume or download them within 3m.</li><li>Verify the active ipsets and rules within 30s.</li></ul> | <ul><li>Check the ipset headers every 5s.</li><li>Check the required IPv4/IPv6 rules on the same run and reapply both families from the last working lists if needed.</li><li>Three failed checks trigger a restart.</li></ul> | <ul><li>Refresh both lists every `INTERVAL` (default `3h`, plain numbers are seconds).</li><li>Save the pair together after applying both lists successfully.</li><li>Failed updates keep the working rules.</li><li>When the container that last applied the rules stops, it removes them.</li></ul> |
| Cloak | <ul><li>Start `ck-server` under Docker init.</li></ul> | <ul><li>Docker applies the restart policy if the server exits.</li><li>No Docker healthcheck or Docktinel probes are configured.</li></ul> | — |

Inspect Docktinel tasks with `docker exec CONTAINER docktinel status` and Docker probe results with `docker inspect --format '{{json .State.Health}}' CONTAINER`.

## DNS

See [Container health](#container-health) for DNS probes and restart conditions. VPN containers start and keep running independently of AdGuard availability. DNS recovery uses AdGuard fallback servers, DNS cache reinitialization on dependency changes, and CoreDNS failover. Stopping a WireGuard server does not make clients disconnect or restore ordinary internet routing.

### Adguard Upstream DNS

The bundled upstream configuration uses DoH directly over IP: Cloudflare `https://1.1.1.1/dns-query`, Google `https://8.8.8.8/dns-query`, Quad9 ECS `https://9.9.9.11/dns-query` and Yandex Basic `https://77.88.8.8/dns-query`. Saved provider URLs are not automatically rewritten; regional rules also retain MSK-IX `62.76.76.62`.

AdGuard's upstream timeout is 5 seconds. When `fallback_dns` is empty, the entrypoint adds the fallback DoH servers `https://1.1.1.1/dns-query` and `https://8.8.8.8/dns-query`; existing custom fallback servers are retained. Names under `*.antizapret` also use Docker DNS at `127.0.0.11` in the fallback configuration. Fallback responses contain real IPs and cannot restore an unavailable exit or previously cached synthetic addresses.

Before starting AdGuard, the entrypoint waits up to 60 seconds for DNS registration of `az-local`, CoreDNS and, when `AZ_WORLD_ENABLED=1`, `az-world`. Startup continues when the deadline expires; the Docktinel maintenance job discovers addresses of recovered services. DNS registration does not establish readiness of their DNS and HTTP servers.

When these dependencies disappear, recover, or change IP, the Docktinel maintenance job reinitializes DNS through `/control/dns_config` before checking for filter updates. This also recreates the HTTP downloader's internal DNS cache, which `/control/cache_clear` does not clear. The new address snapshot is committed after successful reinitialization; failed attempts are retried. Address changes alone do not trigger filter refresh or change the filter configuration MD5.
AdGuard sends ordinary client queries through CoreDNS, except domains with a separately configured upstream. Bundled Steam/Rockstar direct access is now handled by exclusion filters rather than a dedicated upstream. The default `az-local`, `az-world`, `coredns` and `az-resolver` clients use Cloudflare, Google and Quad9, with additional domain-specific upstreams where configured. `az-resolver` is used for direct resolution before ASN checks. Existing saved client settings are retained; when adding a missing `az-resolver` client to an older configuration, the entrypoint copies the `az-local` upstreams. The generated configuration is stored in `./config/adguard/conf/AdGuardHome.yaml` and can be changed through the AdGuard Home UI.

The third-party `xbox-dns.ru` resolver can be configured manually as a domain-specific upstream when Gemini incorrectly detects the country from the exit server's IP address and refuses to work because of geographic restrictions. For example:

```text
[/gemini.google.com/generativelanguage.googleapis.com/ai.google.dev/aistudio.google.com/]https://xbox-dns.ru/dns-query
```

This resolver may return proxy addresses instead of the service's original addresses. These proxy endpoints do not support QUIC or UDP forwarding. Applications that require HTTP/3/QUIC and do not reliably fall back to TCP may therefore fail to connect. For this reason, `xbox-dns.ru` is not enabled in the default configuration.

### CDN + ECS
Some domains can resolve differently, depending on subnet (geoip) of client. In this case using of DNS located on remote server will break some services.
ECS allow to provide client IP in DNS requests to upstream server and get correct results.
ECS is disabled by default. The AdGuard entrypoint does not enable it automatically in either Docker Compose or Docker Swarm mode.

To enable ECS, open the AdGuard Home DNS settings at `http://your-server-ip:3000/#dns`, enable EDNS Client Subnet, and replace the preconfigured example address `77.88.8.8` with an address appropriate for your location.

## OpenConnect (ocserv)

The `ocserv` service is compatible with OpenConnect and Cisco AnyConnect clients. It uses the `10.1.164.0/24` subnet and listens on TCP and UDP port `443`. Caddy forwards every public `443/tcp` connection to ocserv over the internal Docker network with PROXY protocol v2, while Docker publishes the UDP channel directly from the ocserv container. The Dashboard is available separately on `444/tcp`; no ALPN-based multiplexing is performed on port 443.

The service is already enabled in the complete `docker-compose.override.sample.yml`. For an existing installation, add it to `docker-compose.override.yml` and set a user and a strong password before the first start:

```yaml
services:
  ocserv:
    extends:
      file: services/ocserv/compose.yml
      service: ocserv
    environment:
      - OC_USER=admin
      - OC_USERPASS=strongpassword
```

Without additional settings, the `https` service detects the server's public IPv4 address and creates a persistent self-signed fallback certificate. Caddy serves it on port 444 while independently requesting a public Let's Encrypt certificate containing an `IP Address` SAN, then switches to the managed certificate without stopping the services. Because port 443 is reserved for ocserv, ACME validation uses HTTP-01 on port 80. IP certificates use the mandatory `shortlived` profile, are valid for 160 hours, and are renewed automatically. Failed ACME attempts are retried while the services remain available with the fallback. For a local installation without a public IP, set `PROXY_CERT_MODE=selfsigned` to disable ACME attempts. To use a domain for both HTTPS services and ocserv, set `PROXY_DOMAIN` for the `https` service.

Allow incoming `443/tcp` and `443/udp`, then start the service:

```shell
docker compose up -d ocserv
```

### User management

`OC_USER` and `OC_USERPASS` create the initial user only when `./config/ocserv/ocpasswd` does not exist. To add a user or change an existing user's password, run the following command and enter the new password twice:

```shell
docker compose exec ocserv \
  ocpasswd -g az -c /etc/ocserv/ocpasswd username
```

To delete, lock, or unlock a user:

```shell
docker compose exec ocserv ocpasswd -d -c /etc/ocserv/ocpasswd username
docker compose exec ocserv ocpasswd -l -c /etc/ocserv/ocpasswd username
docker compose exec ocserv ocpasswd -u -c /etc/ocserv/ocpasswd username
```

To inspect the server and currently connected users:

```shell
docker compose exec ocserv occtl show status
docker compose exec ocserv occtl show users
```

The password database is persisted in `./config/ocserv/ocpasswd`.

`./config/ocserv/ocserv.tmpl` and `./config/ocserv/az.tmpl` are persistent, editable templates created only when absent. On every start, environment placeholders are rendered into `/run/ocserv/ocserv.conf` and `/run/ocserv/config-per-group/az`; the generated `az` file is then extended with the current IP routes. Edit the `.tmpl` files, not the generated runtime files, and restart the container to apply changes. Templates containing literal values continue to work; an environment variable changes a setting only when its placeholder is present in the template.

### Client setup

The server address has the following format:

```text
https://SERVER/?SECRET
```

Use `PROXY_DOMAIN` as `SERVER` when configured; otherwise use the server's public IP. `SECRET` is the configured `OC_SECRET` and defaults to `kvn`. The query string is required by ocserv camouflage mode.

For OpenConnect, specify the AnyConnect protocol and the user created above:

```shell
sudo openconnect --protocol=anyconnect --user username \
  'https://SERVER/?kvn'
```

In an OpenConnect GUI, select the Cisco AnyConnect protocol and enter the same complete URL. In Cisco Secure Client/AnyConnect, enter `SERVER/?kvn` in the connection field, connect, and provide the username and password. Port 443 is dedicated to ocserv regardless of ALPN; open the Dashboard at `https://SERVER:444`.

With a public ACME certificate, no additional certificate setup is needed. When the self-signed fallback is active, inspect the active certificate before accepting the client warning:

```shell
openssl x509 -in ./config/https/data/ocserv/certificate.crt \
  -noout -subject -issuer -fingerprint -sha256
```

OpenConnect can pin the fingerprint offered in its warning with the `--servercert` option. The pin changes when Caddy switches from the fallback to a managed certificate.

The `https` service stores the fallback, active certificate, and selected identity in `./config/https/data/ocserv`; the original public certificate remains in Caddy's managed storage. Caddy copies a valid managed certificate to the active path and uses the self-signed fallback until one is available. If the managed certificate expires or disappears before renewal succeeds, Caddy switches back to the fallback and automatically activates the managed certificate when it becomes available again. ocserv reads the same active certificate, and its Docktinel check restarts the container after renewal, certificate replacement, or an identity change. The fallback is retained between container restarts and regenerated only when the identity changes or it approaches expiration. If the server IP changes, restart the `https` service so it detects the new address.

Direct IP connections are supported by [OpenConnect](https://www.infradead.org/openconnect/manual.html) and [Cisco Secure Client](https://www.cisco.com/c/en/us/td/docs/security/vpn_client/anyconnect/Cisco-Secure-Client-5/admin/guide/b-cisco-secure-client-admin-guide-5-1/configure_vpn.html). A public IP certificate avoids the manual trust or certificate pinning required by a self-signed certificate.

## OpenVPN
### Create client certificates:
https://github.com/d3vilh/openvpn-ui?tab=readme-ov-file#generating-ovpn-client-profiles
1) go to `http://%your_ip%:8080/certificates`
2) click "create certificate"
3) enter unique name. Leave all other fields empty
4) click create
5) click on certificate name in list to download ovpn file.

### Enable OpenVPN Data Channel Offload (DCO)
[OpenVPN Data Channel Offload (DCO)](https://openvpn.net/as-docs/openvpn-dco/) provides performance improvements by moving the data channel handling to the kernel space, where it can be handled more efficiently and with multi-threading.
**tl;dr** it increases speed and reduces CPU usage on a server.

Kernel extensions can be installed only on <u>a host machine</u>, not in a container.

#### Ubuntu 26.04/24.04/22.04/20.04
Ubuntu 26.04 already includes the OpenVPN DCO kernel module in the stock kernel. Installing `ovpn-dkms` from the OpenVPN repository for 26.04 is optional and is needed only to get a newer module version.

```bash
sudo rm -f /etc/apt/sources.list.d/openvpn.list
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://swupdate.openvpn.net/repos/repo-public.gpg | sudo tee /etc/apt/keyrings/openvpn-repo-public.asc > /dev/null
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/openvpn-repo-public.asc] https://build.openvpn.net/debian/openvpn/release/2.7 $(lsb_release -sc) main" | sudo tee /etc/apt/sources.list.d/openvpn-aptrepo.list > /dev/null
sudo apt update
sudo apt install -y ovpn-dkms
```

### Legacy clients support
If your clients do not have GCM ciphers support you can use legacy CBC ciphers.
DCO is incompatible with legacy ciphers and will be disabled. This is also increase CPU load.


## Amnezia Wireguard

### Enable Amnezia Wireguard Kernel Extension

https://github.com/amnezia-vpn/amneziawg-linux-kernel-module?tab=readme-ov-file#ubuntu

The WireGuard image is based on stable `wg-easy` 15.5.0 with AmneziaWG 3.1 tools. Install only the matching DKMS kernel module on the host; `awg` and `awg-quick` are already included in the container image.

#### Ubuntu 26.04/24.04

```bash
sudo add-apt-repository ppa:amnezia/ppa
sudo apt update
sudo apt install -y linux-headers-$(uname -r) amneziawg-dkms
```

#### Ubuntu 22.04/20.04

1. Edit `/etc/apt/sources.list` and uncomment `deb-src http://archive.ubuntu.com/ubuntu ... main restricted`.
2. Run:

```bash
sudo apt update
sudo apt install -y software-properties-common python3-launchpadlib gnupg2 linux-headers-$(uname -r)
sudo apt-get source linux-image-$(uname -r)
sudo add-apt-repository ppa:amnezia/ppa
sudo apt update
sudo apt install -y amneziawg-dkms
```

Reboot the host after installing or updating the kernel module; restarting only the container does not replace a loaded module. Then verify that `dkms status` reports AmneziaWG as `installed` for the running kernel and that `lsmod | grep amneziawg` finds the loaded module.
   
### AmneziaWG Parameters

Parameter descriptions can be found in the [AmneziaWG documentation](https://docs.amnezia.org/documentation/amnezia-wg) and on the kernel module page.

Use [AmneziaWG Config Generator](https://architect.vai-rice.space/) to generate unique AmneziaWG parameters.

Parameters `Jc`, `Jmin`, `Jmax`, and `I1`-`I5` can be configured with environment variables. `JC`, `JMIN`, and `JMAX` have defaults; use the AmneziaWG documentation for valid `I1`-`I5` values.

- If an `I1`-`I5` parameter is **not set**, it will not be included in the configuration.
- If **all AmneziaWG-specific parameters are absent**, AmneziaWG is fully compatible with standard WireGuard.

Supported environment variables:

- `JC=3`
- `JMIN=20`
- `JMAX=100`
- `I1=...`
- `I2=...`
- `I3=...`
- `I4=...`
- `I5=...`

#### Parameter Compatibility Table

| Parameter | Can differ between server and client | Configurable on server | Configurable on client |
|-----------|-------------------------------------|----------------------|----------------------|
| Jc        | ✅ Yes                               | ✅ Yes               | ✅ Yes               |
| Jmin      | ✅ Yes                               | ✅ Yes               | ✅ Yes               |
| Jmax      | ✅ Yes                               | ✅ Yes               | ✅ Yes               |
| S1–S4     | ❌ No, must match                    | ✅ Yes               | ❌ No (copied from server) |
| H1–H4     | ❌ No, must match                    | ✅ Yes               | ❌ No (copied from server) |
| I1–I5     | ✅ Yes                               | ✅ Yes               | ✅ Yes               |

#### Notes

- Parameters Jc, Jmin, Jmax, I1–I5 can be configured independently on server and client if needed.
- Parameters S1–S4 and H1–H4 **must match** between server and client; client copies them automatically from the server.
- Use I1–I5 only if you need advanced customization. Otherwise, default automatic values are sufficient.

### Amnezia Wireguard Block Size
Amnezia adds random packets to change signature of wireguard protocol and bypass DPI. 
By default we use `JMIN=20; JMAX=100` for junk packet size in bytes.

Large junk packets can help to bypass DPI, but some firewalls can block them as DDOS attack.
Use env variables to change their size if you have issues with amnezia connection:

```
JC=3
JMIN=20
JMAX=100
```
or
```
JC=2
JMIN=10
JMAX=20
```
Example part of docker-compose.override.yml with JC, JMIN and JMAX:
```yml
  wireguard-amnezia:
    environment:
      - WIREGUARD_PASSWORD=xxxxx
      - JC=2
      - JMIN=10
      - JMAX=20
    extends:
      file: services/wireguard/docker-compose.yml
      service: wireguard-amnezia
```
Settings/env variables are saved in ./config/wireguard_amnezia/ folder. To update them remove folder and run container again.
This will also remove all existing clients/certificates.
```shell
docker compose down && rm -rf ./config/wireguard_amnezia/ && docker compose up -d
```


## Extra information
- [OpenWrt setup guide](./docs/guide_OpenWrt.md) - how to setup OpenWrt router with this solution to keep LAN clients happy.
- [Keenetic setup guide](./docs/guide_Keenetic.md) - instructions for configuring the server and connecting Keenetic routers to it [(на русском языке)](./docs/guide_Keenetic_RU.md)

## Test speed with iperf3
iperf3 server is included in antizapret-vpn container.
1. Connect to VPN
2. Use iperf3 client on your phone or computer to check upload/download speed.
    Example 10 threads for 10 seconds and report result every second:
    ```shell
    # local node
    iperf3 -c az-local.antizapret -i1 -t10 -P10
    iperf3 -c az-local.antizapret -i1 -t10 -P10 -R
   
   # world node
    iperf3 -c az-world.antizapret -i1 -t10 -P10
    iperf3 -c az-world.antizapret -i1 -t10 -P10 -R
    ```

## IPv6 Egress / Tundra-NAT64

IPv6 egress via Tundra-NAT64 replaces the legacy TCP/UDP relay (`ipv6_translator.py`) with packet-level SIIT translation. dnsmap now acts as the external address translation server; Tundra connects to dnsmap's Unix socket to resolve SIIT address pairs per translated packet.

**Opt-in by default**: IPv6 egress via Tundra-NAT64 is disabled unless `TUNDRA_SOCKET` is set to a non-empty value (e.g. `TUNDRA_SOCKET=/run/tundra/tundra.sock`). When `TUNDRA_SOCKET` is empty, dnsmap falls back to IPv4-only behavior.

Key features:

- **Selective IPv6 Egress**: Per-exit-node configuration. `az-local` uses `14.16.0.0/15` and `az-world` uses `14.18.0.0/15`. Virtual addresses are mapped through Tundra to real IPv6 destinations.
- **Strict IPv4/IPv6 selection matrix**:
  - Only `AAAA` → IPv6 via Tundra (no AdGuard check)
  - `A` and `AAAA` + AdGuard `az-ipv6-*` check authorized → IPv6 via Tundra
  - `A` and `AAAA` + AdGuard check returns `REFUSED` → existing IPv4 scheme
  - Only `A` → existing IPv4 scheme (no check)
- **Shared IPv4 pool with SIIT bindings**: Virtual IPv4 addresses (`14.16.x.x` / `14.18.x.x`) are allocated from a shared pool with SIIT bindings stored as `iptables` comments (`dnsmap:siit:v1:<ipv6>`). `/32` routes are installed to the Tundra TUN interface.
- **Correct 4TO6/6TO4 MAIN and ICMP_ERROR translation**: Inner packet direction is reversed for ICMP error messages. Fallback to `14.16.0.254` (TUNDRA_ROUTER_IPV4) with `cache_lifetime = 0` for unknown IPv6 sources (PMTUD support).
- **HTTPS/SVCB (QTYPE 64) filtering**: Removes `ipv4hint` (key 4) and `ipv6hint` (key 6) SvcParamKeys so clients never receive real IPv4/IPv6 addresses. Records with mandatory (key 0) requiring address hints or with invalid mandatory length are dropped entirely.
- **AAAA-only domain handling**: If AdGuard returns `REFUSED` and `az-resolver` returns `NOERROR` without `A` records but with `AAAA` records, the domain is routed through Tundra when authorized via `az-ipv6-*`. If Tundra is unavailable or not authorized, `REFUSED` is returned so CoreDNS can retry the next upstream.
- **Docktinel integration**: Tundra-NAT64 starts after init.sh creates the config, TUN interface, routes, and the `/run/tundra/ready` marker. `docktinel.sh` registers `tundra-nat64` only when `TUNDRA_SOCKET` is non-empty and parks it when `/run/tundra/disabled` appears.
- **Docker Compose / Swarm**: `docker-compose.yml` / `compose.swarm.yml` with IPv6 network setup, NAT66 MASQUERADE, and `!reset` / `!override` tags (requires Compose v2.24.4+).
  - **Swarm limitations**: Compose mode works out of the box (the `ipv6-egress` network is created automatically). In Swarm mode, `docker stack deploy` cannot automatically create a dual-stack `docker_gwbridge` — the administrator must pre-create `docker_gwbridge` with IPv6 enabled on every Swarm node running `az-local`/`az-world`, and ensure `/dev/net/tun` is accessible inside the container (sufficient host privileges). Without this, `init.sh` will not find an IPv6 default route and will safely disable Tundra (falling back to IPv4-only). `docker stack deploy` also does not support `devices:` for `/dev/net/tun` **and does not support `extends:`** — use `compose2swarm` to convert `compose.swarm.yml` before deploying:
  ```bash
  docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:7 compose2swarm | docker stack deploy --prune -c - antizapret
  ```
  Ensure `/dev/net/tun` access for Swarm tasks via a host bind-mount or device cgroup rule, since `compose2swarm` strips `devices:`.
  - **Swarm node preparation**: On each Swarm node running `az-local`/`az-world`, run:
    1. `./scripts/setup-swarm-ipv6-egress.sh [--stack <name>] --check` — verify node readiness (IPv6 forwarding, `/dev/net/tun`, dual-stack `docker_gwbridge`).
    2. `./scripts/setup-swarm-ipv6-egress.sh [--stack <name>] --apply` — enable IPv6 forwarding, ensure `/dev/net/tun`, create/reconcile dual-stack `docker_gwbridge`.
    3. `./scripts/diagnose-ipv6-egress.sh --swarm [--stack <name>] --check-external` — diagnose Tundra-NAT64 health inside Swarm task containers.
    Set `SWARM_STACK_NAME` env var (or pass `--stack <name>`) to match services in a named stack (e.g. `antizapret_az-local`).
- **Diagnostics**: `scripts/diagnose-ipv6-egress.sh` checks Tundra-NAT64 health (env vars, process, socket, TUN, SIIT bindings, routes, MASQUERADE, TCPMSS). Use `--swarm` for Swarm deployments.
- **Configuration**: `tundra-nat64.conf.template` with 22 required keys; pinned commit `ARG TUNDRA_COMMIT` for reproducible builds.

### aaaa_disabled note

In `AdGuardHome.yaml`, `aaaa_disabled: false` is required globally for internal `az-resolver` AAAA queries. However, `dnsmap` still returns empty `NOERROR` responses to clients on `AAAA` queries — real IPv6 addresses are never leaked to customers.

# Version v7 / Migration from v6

## What's new in v7

- **Tundra-NAT64 replaces `ipv6_translator.py`**: The legacy TCP/UDP relay is removed. IPv6 egress now uses packet-level SIIT translation via Tundra-NAT64, preserving TCP options, working UDP, fragmentation and PMTU correctly.
- **Opt-in IPv6 egress**: IPv6 egress via Tundra-NAT64 is disabled by default (`TUNDRA_SOCKET` empty). Set `TUNDRA_SOCKET=/run/tundra/tundra.sock` to enable.
- **Shared IPv4 pool**: IPv4 and SIIT bindings share the same `dnsmap` iptables chain. SIIT bindings are stored as comments (`dnsmap:siit:v1:<ipv6>`) and `/32` routes are installed to the Tundra TUN interface.
- **Strict IPv4/IPv6 selection matrix**: AAAA-only → Tundra without AdGuard check; dual-stack authorized → Tundra; dual-stack REFUSED/error → IPv4 scheme; A-only → IPv4 scheme.
- **Conntrack-based VIP eviction protection**: VIPs with active conntrack entries are not evicted. Fail-closed when conntrack is unavailable.
- **Quarantine/cooldown pool**: Evicted VIPs are held in quarantine for `vip_cooldown_ttl` seconds before reuse.
- **Per-domain IPv6 egress map**: `IPV6_EGRESS_MAP` selects AdGuard client ID (`az-ipv6-local`, `az-ipv6-world`) or `direct` (IPv4-only) per domain.
- **AAAA priority**: `AAAA_PRIORITY=1` routes dual-stack domains via Tundra using AAAA without AdGuard authorization.
- **New scripts**: `scripts/setup-swarm-ipv6-egress.sh` and `scripts/diagnose-ipv6-egress.sh` for Swarm node preparation and diagnostics.
- **New compose overlay**: `services/antizapret/docker-compose.tundra.yml` adds `/dev/net/tun` device and IPv6 sysctl only when Tundra is enabled.

## Breaking changes from v6

| Area | v6 | v7 |
|------|----|----|
| IPv6 translator | `ipv6_translator.py` TCP/UDP relay | Removed; replaced by Tundra-NAT64 SIIT |
| IPv6 egress | Enabled via `ipv6-egress` network in base compose | Opt-in via `TUNDRA_SOCKET` + `docker-compose.tundra.yml` overlay |
| `compose.swarm.yml` | `devices: /dev/net/tun` + `cap_add: NET_ADMIN` | `devices:` removed (stripped by compose2swarm); `cap_add: [NET_ADMIN, MKNOD]` |
| `docker-compose.yml` | `ipv6-egress` network attached to `az-local` | Removed from base; use `docker-compose.tundra.yml` overlay |
| Environment | No `AAAA_PRIORITY` / `IPV6_EGRESS_MAP` | New variables `AAAA_PRIORITY` and `IPV6_EGRESS_MAP` |

## Migration from v6 to v7

### 1. Checkout v7

```bash
git fetch
git checkout v7
git pull --rebase
```

### 2. Update `docker-compose.override.yml`

If you previously enabled IPv6 egress via the base `docker-compose.yml` (the `ipv6-egress` network was attached automatically), you now need to explicitly include the Tundra overlay:

```yaml
# docker-compose.override.yml (add or update)
services:
  az-local:
    environment:
      - TUNDRA_SOCKET=/run/tundra/tundra.sock
      - TUNDRA_INTERFACE=tundra
```

And deploy with the Tundra overlay:

```bash
docker compose -f docker-compose.yml -f services/antizapret/docker-compose.tundra.yml up -d
```

Or set `COMPOSE_FILES=docker-compose.yml:services/antizapret/docker-compose.tundra.yml`.

### 3. Swarm nodes

On each Swarm node running `az-local`/`az-world`, run:

```bash
./scripts/setup-swarm-ipv6-egress.sh --check
./scripts/setup-swarm-ipv6-egress.sh --apply
```

This enables IPv6 forwarding, ensures `/dev/net/tun`, and creates/reconciles a dual-stack `docker_gwbridge`.

### 4. Verify

```bash
./scripts/diagnose-ipv6-egress.sh --swarm --check-external
```

All checks should pass. If `/run/tundra/disabled` appears, IPv6 egress is disabled and the container falls back to IPv4-only.

## Deploying IPv6 Egress from Scratch

### Docker Compose (single server)

1. Clone and checkout v7:
   ```bash
   git clone https://github.com/xtrime-ru/antizapret-vpn-docker.git antizapret
   cd antizapret
   git checkout v7
   ```

2. Create `docker-compose.override.yml` with your services and Tundra settings:
   ```yaml
   services:
     adguard:
       environment:
         - ADGUARDHOME_PASSWORD=somestrongpassword
     wireguard:
       environment:
         - WIREGUARD_PASSWORD=somestrongpassword
       extends:
         file: services/wireguard/docker-compose.yml
         service: wireguard
     az-local:
       environment:
         - TUNDRA_SOCKET=/run/tundra/tundra.sock
         - TUNDRA_INTERFACE=tundra
         - AAAA_PRIORITY=0
         - IPV6_EGRESS_MAP=
   ```

3. Deploy with the Tundra overlay:
   ```bash
   docker compose -f docker-compose.yml -f services/antizapret/docker-compose.tundra.yml up -d
   ```

4. Verify:
   ```bash
   ./scripts/diagnose-ipv6-egress.sh --check-external
   ```

### Docker Swarm (multiple exit nodes)

1. Clone and checkout v7 on **both servers**:
   ```bash
   git clone https://github.com/xtrime-ru/antizapret-vpn-docker.git antizapret
   cd antizapret
   git checkout v7
   ```

2. Prepare each Swarm node (run on every node that will run `az-local`/`az-world`):
   ```bash
   ./scripts/setup-swarm-ipv6-egress.sh --apply
   ```

3. Initialize Swarm on primary node:
   ```bash
   docker swarm init --advertise-addr <PRIMARY_IP>
   ```

4. Join secondary node:
   ```bash
   docker swarm join --token <TOKEN> <MANAGER_IP>:<PORT>
   ```

5. Add node labels:
   ```bash
   docker node update --label-add location=local az-local
   docker node update --label-add location=world az-world
   ```

6. Deploy the stack:
   ```bash
   docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:7 compose2swarm | docker stack deploy --prune -c - antizapret
   ```
   ```

7. Verify on each node:
   ```bash
   ./scripts/setup-swarm-ipv6-egress.sh --check
   ./scripts/diagnose-ipv6-egress.sh --swarm --check-external
   ```

# Credits

- [ProstoVPN](https://antizapret.prostovpn.org) — the original project
- [AntiZapret VPN Container](https://bitbucket.org/anticensority/antizapret-vpn-container/src/master/) — source code of the LXD-based container
- [AntiZapret PAC Generator](https://bitbucket.org/anticensority/antizapret-pac-generator-light/src/master/) — proxy auto-configuration generator to bypass censorship of Russian Federation
- [WireGuard](https://www.wireguard.com/) — VPN protocol and tools
- [wg-easy](https://github.com/wg-easy/wg-easy) — WireGuard container and web UI
- [AmneziaWG](https://github.com/amnezia-vpn/amneziawg-linux-kernel-module) — kernel module
- [AmneziaWG tools](https://github.com/amnezia-vpn/amneziawg-tools) — command-line tools
- [OpenVPN](https://github.com/OpenVPN/openvpn) — VPN server
- [d3vilh/openvpn-server](https://github.com/d3vilh/openvpn-server) — OpenVPN base image
- [d3vilh/openvpn-ui](https://github.com/d3vilh/openvpn-ui) — OpenVPN management interface
- [ocserv](https://gitlab.com/openconnect/ocserv) — OpenConnect server
- [AdGuard Home](https://github.com/AdguardTeam/AdGuardHome) — DNS resolver and filtering
- [CoreDNS](https://github.com/coredns/coredns) — DNS forwarding and failover
- [Cloudflare WARP](https://developers.cloudflare.com/cloudflare-one/team-and-resources/devices/cloudflare-one-client/download/#linux) — optional outbound tunnel
- [zapret2](https://github.com/bol-van/zapret2) — DPI workarounds
- [ss-zapret2](https://github.com/vernette/ss-zapret2) — source of the bundled zapret2 files
- [Cloak](https://github.com/cbeuw/Cloak) — optional proxy transport
- [Docktinel](https://github.com/xtrime-ru/docktinel) — container health checks and process supervision
- [File Browser](https://github.com/filebrowser/filebrowser) — web file manager and editor
- [lighttpd](https://github.com/lighttpd/lighttpd1.4) — dashboard web server
- [jitesoft/lighttpd](https://hub.docker.com/r/jitesoft/lighttpd) — dashboard base image
- [Caddy](https://github.com/caddyserver/caddy) — HTTPS reverse proxy
- [caddy-l4](https://github.com/mholt/caddy-l4) — TCP forwarding to ocserv
- [3proxy](https://github.com/3proxy/3proxy) — HTTP and SOCKS5 proxy
- [3proxy-docker](https://github.com/tarampampam/3proxy-docker) — source image for 3proxy
- [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) — domain lists used by the routing rules
- [MaxMind GeoLite2 ASN](https://dev.maxmind.com/geoip/geolite2-free-geolocation-data/) — ASN data distributed in the image via P3TERX/GeoLite.mmdb
- [P3TERX/GeoLite.mmdb](https://github.com/P3TERX/GeoLite.mmdb) — distribution of the GeoLite2 ASN database
- [iperf3](https://github.com/esnet/iperf) — network throughput testing
- [No Thought Is a Crime](https://github.com/net4people/bbs/issues/11) — the founder’s announcement of the internet censorship research forum
