[English](README.md) | [Русский](README_RU.md)

# AntiZapret VPN в Docker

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

Версии компонентов, используемых в проекте.

Antizapret создан для того, чтобы перенаправлять только заблокированные домены через VPN-туннель. Это называется раздельное туннелирование (split tunneling).
Этот репозиторий основан на идее оригинального [AntiZapret LXD image](https://bitbucket.org/anticensority/antizapret-vpn-container/src/master/).

## Содержание

- [Группа поддержки и обсуждений](#группа-поддержки-и-обсуждений)
- [Возможности](#возможности)
- [Как это работает](#как-это-работает)
- [Установка](#установка)
  - [Один сервер (Просто)](#один-сервер-просто)
  - [Docker Swarm, несколько узлов выхода (Продвинутый)](#docker-swarm-несколько-узлов-выхода-продвинутый)
  - [Блокировка VPN / Хостинга](#блокировка-vpn--хостинга)
  - [Потребление памяти](#потребление-памяти)
    - [Память компонентов](#память-компонентов)
    - [Стресс-тест при ограниченной RAM](#стресс-тест-при-ограниченной-ram)
    - [Установка и настройка zram](#установка-и-настройка-zram)
      - [Проверка swap](#проверка-swap)
      - [Установка на Ubuntu 24.04](#установка-на-ubuntu-2404)
      - [Установка на Ubuntu 26.04](#установка-на-ubuntu-2604)
      - [Размер и приоритет zram](#размер-и-приоритет-zram)
      - [Проверка zram](#проверка-zram)
  - [После установки](#после-установки)
  - [Доступ к админ-панелям](#доступ-к-админ-панелям)
    - [HTTPS](#https)
      - [Собственные сайты на портах 80 и 444](#собственные-сайты-на-портах-80-и-444)
    - [Локальная сеть](#локальная-сеть)
    - [HTTP](#http)
  - [Обновление](#обновление)
    - [Обновление с v5](#обновление-с-v5)
  - [Сброс](#сброс)
- [Документация](#документация)
  - [FAQ (Часто задаваемые вопросы)](#faq-часто-задаваемые-вопросы)
    - [Таймауты DNS в AdGuard: как проверить связность Swarm](#таймауты-dns-в-adguard-как-проверить-связность-swarm)
    - [Яндекс Облако: нет связи между az-local и az-world](#яндекс-облако-нет-связи-между-az-local-и-az-world)
  - [Алгоритм разрешения DNS](#алгоритм-разрешения-dns)
    - [Docker Swarm](#docker-swarm)
    - [Один сервер (Docker Compose)](#один-сервер-docker-compose)
    - [Внутри узла выхода: домены и ASN](#внутри-узла-выхода-домены-и-asn)
    - [Разрешение CNAME и прямые исключения](#разрешение-cname-и-прямые-исключения)
    - [Как читать журнал запросов](#как-читать-журнал-запросов)
  - [Правила маршрутизации: include, exclude и ASN](#правила-маршрутизации-include-exclude-и-asn)
    - [Файлы пользовательских правил](#файлы-пользовательских-правил)
    - [Включение доменов](#включение-доменов)
    - [Исключение доменов](#исключение-доменов)
    - [Добавление ASN](#добавление-asn)
    - [Добавление IP/подсетей](#добавление-ipподсетей)
    - [Прямое разрешение доменов на CDN из VPN-списков](#прямое-разрешение-доменов-на-cdn-из-vpn-списков)
    - [Обновление и проверка правил](#обновление-и-проверка-правил)
  - [Добавление доменов](#добавление-доменов)
    - [Добавление доменов через правила](#добавление-доменов-через-правила)
    - [Добавление доменов через списки](#добавление-доменов-через-списки)
    - [Опции адаптера списков](#опции-адаптера-списков)
    - [Перенаправление сайта через VPN для отдельного клиента](#перенаправление-сайта-через-vpn-для-отдельного-клиента)
  - [SOCKS5 и HTTP(S) прокси (маршрутизация для конкретных приложений)](#socks5-и-https-прокси-маршрутизация-для-конкретных-приложений)
    - [Как это работает](#как-это-работает-1)
    - [Как отключить HTTPS-доступ из интернета](#как-отключить-https-доступ-из-интернета)
    - [Когда использовать proxy вместо DNS-маршрутизации](#когда-использовать-proxy-вместо-dns-маршрутизации)
    - [Конфигурация](#конфигурация)
    - [Настройка клиента](#настройка-клиента)
  - [zapret2](#zapret2)
    - [Изменение конфигураций](#изменение-конфигураций)
    - [Подбор стратегий](#подбор-стратегий)
  - [Cloudflare WARP](#cloudflare-warp)
    - [Docker Swarm](#docker-swarm-1)
  - [Переменные окружения](#переменные-окружения)
    - [Antizapret](#antizapret)
    - [Adguard](#adguard)
    - [CoreDNS](#coredns)
    - [Filebrowser](#filebrowser)
    - [Https](#https-1)
    - [OpenConnect (ocserv)](#openconnect-ocserv)
    - [Openvpn](#openvpn)
    - [Openvpn-ui](#openvpn-ui)
    - [Wireguard/Wireguard Amnezia](#wireguardwireguard-amnezia)
    - [SOCKS5 прокси (устарело, используйте proxy ниже)](#socks5-прокси-устарело-используйте-proxy-ниже)
    - [Proxy (http + socks5)](#proxy-http--socks5)
  - [Состояние контейнеров](#состояние-контейнеров)
    - [Проверки и задачи по сервисам](#проверки-и-задачи-по-сервисам)
  - [DNS](#dns)
    - [Upstream DNS для Adguard](#upstream-dns-для-adguard)
    - [CDN + ECS](#cdn--ecs)
  - [OpenConnect (ocserv)](#openconnect-ocserv-1)
    - [Управление пользователями](#управление-пользователями)
    - [Настройка клиента](#настройка-клиента-1)
  - [OpenVPN](#openvpn-1)
    - [Создание клиентских сертификатов](#создание-клиентских-сертификатов)
    - [Включение OpenVPN Data Channel Offload (DCO)](#включение-openvpn-data-channel-offload-dco)
      - [Ubuntu 26.04/24.04/22.04/20.04](#ubuntu-2604240422042004)
    - [Поддержка устаревших клиентов](#поддержка-устаревших-клиентов)
  - [Amnezia Wireguard](#amnezia-wireguard)
    - [Включение расширения ядра Amnezia Wireguard](#включение-расширения-ядра-amnezia-wireguard)
      - [Ubuntu 26.04/24.04](#ubuntu-26042404)
      - [Ubuntu 22.04/20.04](#ubuntu-22042004)
    - [Параметры AmneziaWG](#параметры-amneziawg)
      - [Таблица совместимости параметров](#таблица-совместимости-параметров)
      - [Примечания](#примечания)
    - [Размер блока Amnezia Wireguard](#размер-блока-amnezia-wireguard)
  - [Дополнительная информация](#дополнительная-информация)
  - [Тест скорости с iperf3](#тест-скорости-с-iperf3)
  - [Селективный IPv6 Egress / Tundra-NAT64](#селективный-ipv6-egress--tundra-nat64)
- [Версия v7 / Миграция с v6](#версия-v7--миграция-с-v6)
- [Благодарности](#благодарности)

# Группа поддержки и обсуждений:
https://t.me/antizapret_support

# Возможности

- Модульный дизайн. В качестве строительных блоков нашей системы используются внешние высококачественные open-source модули/контейнеры.
- Удобные веб-панели для администрирования VPN и DNS.
- Множество VPN-транспортов: WireGuard, AmneziaWG, OpenVPN и OpenConnect (ocserv).
- AdguardHome в качестве основного DNS-резолвера и менеджера заблокированных доменов.
- Многосерверная архитектура для обхода гео-ограничений сервисов. Разные домены используют разные серверы в качестве узлов выхода.
- Файрвол для защиты от сканирования портов.
- Поддержка модулей ядра для OpenVPN и Amnezia Wireguard для снижения нагрузки на процессор.
- SOCKS5 и HTTP(S) прокси для маршрутизации конкретных приложений через локальные или зарубежные узлы выхода.
- Встроенная поддержка anti-DPI через [bol-van/zapret2](https://github.com/bol-van/zapret2) для HTTP-, TLS- и QUIC-трафика. Конфигурация от [vernette/ss-zapret2](https://github.com/vernette/ss-zapret2).

# Как это работает?

1. AdGuard Home применяет DNS-фильтры и направляет обычные запросы в CoreDNS. Адресные upstream могут разрешать отдельные домены напрямую.
2. CoreDNS последовательно опрашивает VPN-узлы: `az-world` → `az-local` в Swarm или только `az-local` в односерверном Compose.
3. Каждый узел выхода обращается к AdGuard со своим ClientID. Доменные исключения имеют приоритет над обычными include. Без исключения include включает VPN-маршрутизацию; иначе `dnsmap` разрешает имя через `az-resolver` и проверяет полученные IPv4-адреса по правилам ASN и организаций.
4. При совпадении `dnsmap` выделяет виртуальные IPv4-адреса и создаёт правила DNAT к реальным адресам. Пулы по умолчанию: `14.16.0.0/15` для локального узла и `14.18.0.0/15` для зарубежного.
5. CoreDNS опрашивает доступные узлы по порядку. При отказе по правилу маршрутизации запрос переходит к следующему серверу. При сетевом таймауте клиент получает `SERVFAIL`, пока фоновые проверки не исключат недоступный узел.
6. VPN-клиенты направляют виртуальные адреса через туннель. Явные IP/CIDR-списки могут дополнительно создавать маршруты для реальных адресов. См. [Правила маршрутизации: include, exclude и ASN](#правила-маршрутизации-include-exclude-и-asn).


# Установка

> [!IMPORTANT]
> Команды должны выполняться от имени root пользователя. Иначе у конфигурационных файлов будут некорректные права, и некоторые контейнеры будут бесконечно перезапускаться.

## Один сервер (Просто)

Рекомендуется использовать сервер, расположенный в западных странах. Некоторые сайты будут блокировать пользователей из других стран.
По умолчанию Compose запускает один контейнер выхода `az-local`. Он обслуживает
и локальный, и мировой списки доменов в диапазоне `14.16.0.0/15`.

> Минимальные версии: Docker Engine 20.10+ и Compose v2 (Compose CLI v2.24.4+). Тег `!reset` в `compose.swarm.yml` требует Compose v2.24.4+.

0. Установите [Docker Engine](https://docs.docker.com/engine/install/):
   ```bash
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   ```
1. Клонируйте репозиторий и запустите контейнер:
   ```bash
   git clone https://github.com/xtrime-ru/antizapret-vpn-docker.git antizapret
   cd antizapret
   git checkout v7
   ```
2. Создайте docker-compose.override.yml с нужными вам сервисами. Минимальный пример только с wireguard:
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
Полный пример можно найти в [docker-compose.override.sample.yml](./docker-compose.override.sample.yml)

3. Запустите сервисы:
```shell
   docker compose up -d
   docker system prune -f
```

## Docker Swarm, несколько узлов выхода (Продвинутый)

Версии 5 и 6 обладают возможностью перенаправлять трафик на разные узлы выхода для разных доменов.
Например, YouTube лучше всего работает, если узел выхода находится близко к клиенту, а другие сервисы требуют зарубежный IP для работы.
Docker swarm используется для построения единой сети между контейнерами.

> **Яндекс Облако (Yandex Cloud) и 1:1 NAT:** шифрованная overlay-сеть Swarm может не передавать трафик между `az-local` и `az-world`, если один из серверов находится за NAT. Для обхода проблемы отключите шифрование через `docker-compose.override.yml` и пересоздайте сеть и стек. Подробности и команды: [FAQ](#яндекс-облако-нет-связи-между-az-local-и-az-world).

Рекомендуется использовать локальный сервер в качестве менеджера/первичного узла для VPN, DNS и контейнеров az-local.
Зарубежный сервер — в качестве вторичного/воркер-узла для контейнера az-world.

Большинство доменов будут проксироваться через **локальный** сервер для максимальной скорости и производительности.
Некоторые сайты, использующие geoip для блокировки пользователей, будут проксироваться через **зарубежный** сервер.

0. Повторите шаги 0 и 1 из установки на одном сервере на **обоих серверах**:
   - Установите docker
   - Зачекаутьте проект в том же месте на обоих серверах (`git checkout v7`).
1. [Первичный] Создайте docker-compose.override.yml на первичном узле и определите, какие сервисы вам нужны. См. шаг 2 из установки на одном сервере.
2. [Первичный] Измените имена хостов серверов на az-local и az-world для удобства: `hostnamectl set-hostname az-local`
3. [Вторичный] Измените имена хостов серверов на az-local и az-world для удобства: `hostnamectl set-hostname az-world`
4. [Опционально] hub.docker.com может быть недоступен на локальных хостингах. Можно использовать прокси. См. инструкции: https://dockerhub.timeweb.cloud
   Альтернативно образы можно собрать локально на **обоих серверах**: `docker compose --env-file compose.swarm.env build`
5. [Первичный]: `docker swarm init --advertise-addr <PRIMARY_SERVER_PUBLIC_IP_ADDRESS>`
6. [Вторичный]: Скопируйте команду из результатов и выполните ее на вторичном узле: `docker swarm join --token <TOKEN> <MANAGER_IP_ADDRESS>:<PORT>`
7. [Первичный]: Проверьте swarm `docker node ls`
    ```text
    ID                            HOSTNAME   STATUS    AVAILABILITY   MANAGER STATUS   ENGINE VERSION
    6dzagr08r8d2iidkcumjjz3q7 *   az-local   Ready     Active         Leader           29.0.1
    vspy2m6w4tf7uv4ywgdnzttvr     az-world   Ready     Active                          29.0.1
    ```
8. [Первичный] Добавьте метки для узлов `docker node update --label-add location=local az-local && docker node update --label-add location=world az-world`
9. [Первичный]: запустите swarm. Последний Compose-файл добавляет `az-world` и разделяет диапазон адресов между двумя узлами выхода:
   ```shell
   docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:7 compose2swarm | docker stack deploy --prune -c - antizapret
   ```
10. [Первичный]: Docker Swarm не поддерживает передачу устройств хоста в сервисы так же, как Docker Compose, поэтому для работы VPN-контейнеров требуются DKMS-модули ядра:
    - [Включение OpenVPN Data Channel Offload (DCO)](#включение-openvpn-data-channel-offload-dco)
    - [Включение расширения ядра Amnezia Wireguard](#включение-расширения-ядра-amnezia-wireguard)

## Блокировка VPN / Хостинга
Большинство провайдеров сейчас блокируют VPN-соединения с зарубежными IP-адресами. Обфускация в Amnezia или OpenVpn не всегда решает проблему.
Для стабильной работы VPN вы можете попробовать подключиться к VPS внутри вашей страны, а затем проксировать трафик на зарубежный сервер.

Есть два способа:
1. [Рекомендуется] Установка в режиме [docker swarm](#docker-swarm-несколько-узлов-выхода-продвинутый)
2. Проксирование всего трафика через локальный прокси. См. ниже.

Пример скрипта запуска.
Замените <SERVER_IP> на IP-адрес вашего сервера и запустите его на чистой VPS (рекомендуется ubuntu 24.04):

```shell
#!/bin/sh

# Укажите ip вашего зарубежного сервера
export VPN_IP=<SERVER_IP>

echo "net.ipv4.ip_forward=1" >> /etc/sysctl.d/99-sysctl.conf
sysctl -w net.ipv4.ip_forward=1

# DNAT правила
iptables -t nat -A PREROUTING -p tcp ! --dport 22 -j DNAT --to-destination "$VPN_IP"
iptables -t nat -A PREROUTING -p udp ! --dport 22 -j DNAT --to-destination "$VPN_IP"
# MASQUERADE правила
iptables -t nat -A POSTROUTING -p tcp -d "$VPN_IP" -j MASQUERADE
iptables -t nat -A POSTROUTING -p udp -d "$VPN_IP"  -j MASQUERADE

echo iptables-persistent iptables-persistent/autosave_v4 boolean true | sudo debconf-set-selections
echo iptables-persistent iptables-persistent/autosave_v6 boolean false | sudo debconf-set-selections
apt install -y iptables-persistent
```

## Потребление памяти

Для запуска рекомендуем **1 ГБ RAM с настроенным zram или 2 ГБ без zram**.
Zram — сжатый swap в оперативной памяти: он сжимает редко используемые
страницы без обращения к диску, выделяя память по мере заполнения.
Сжатие расходует CPU; при сильной нехватке RAM возможны задержки.
Оставляйте запас на VPN-нагрузку и обновление списков AdGuard — его расход
памяти может вырасти до 500 МиБ.

### Память компонентов

AdGuard хранит фильтры, индексы и DNS-кеш; VPN-сервисы — соединения и сетевые
буферы. RAM также нужна Docker, ядру Linux и файловому кешу. Linux может
освобождать файловый кеш при необходимости.

Примерное потребление на production (13 контейнеров, VPS с 1,8 ГиБ RAM):

| Компонент | Память, МиБ |
| --- | ---: |
| AdGuard | ≈270 |
| AdGuard при обновлении списков | до 500 |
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
| Docker и служебные процессы | ≈275 |
| Ядро Linux (частичная оценка) | ≈400 |

Суммарно проект и система занимали **около 1041 МиБ (1,02 ГиБ)** без кешей,
считая данные zram до сжатия. Значения в таблице ориентировочные;
строки нельзя складывать из-за частичного пересечения учёта памяти ядра.

### Стресс-тест при ограниченной RAM

Обычно используется один AdGuard. В тесте запустили **два экземпляра**
с одинаковыми фильтрами, имитируя повышенный расход памяти при обновлении
списков. Вместе с ними работали `az-local`, `coredns`, `firewall`, `https`,
`wireguard`, `wireguard-amnezia`, `openvpn`, `openvpn-ui` — десять контейнеров.

Один CPU, zram около 1 ГБ со сжатием `lzo-rle`. Доступную системе RAM
искусственно ограничивали, занимая её тестовыми данными, закреплёнными
в памяти и недоступными для выгрузки в swap. Тест длился около четырёх минут
с небольшой DNS-нагрузкой, без активных VPN-клиентов.

| Примерная RAM | Логически занято, МиБ | Время ответа AdGuard, мс: медиана / p95 | Результат |
| --- | ---: | ---: | --- |
| 1 ГБ | 828 | 1,06 / 4,84 | Средний CPU — 17,7% |
| 650 МБ | 826 | 1,25 / 7,51 | Без ошибок DNS, OOM и рестартов AdGuard; средний CPU — 24% |
| 500 МБ | ≈872 | — | Сильные задержки; наблюдались 100% CPU |

Время ответа измерено для обоих AdGuard повторными DNS-запросами к одному
домену, преимущественно из кеша, без VPN. p95 — 95% ответов быстрее этого значения.
Для режима 500 МБ достоверных данных о времени ответа нет.

Логически занято — RAM без кешей и самого zram плюс данные zram до сжатия,
за вычетом тестовых данных. Сумма включает проект, Docker и ядро.

При 650 МБ RAM zram хранил **616 МиБ данных в 144 МиБ RAM** — экономия
около **472 МиБ**.

### Установка и настройка zram

#### Проверка swap

```bash
swapon --show
zramctl
```

Если `/dev/zram0` уже активен, создавать его заново не нужно. Всё равно
проверьте наличие метапакета из инструкции для вашей версии Ubuntu:
работающий zram сам по себе не гарантирует наличие модуля после обновления ядра.
Команды ниже выполняйте от root на VPS со стандартным ядром Ubuntu.

#### Установка на Ubuntu 24.04

```bash
apt update
apt install --no-install-recommends \
    systemd-zram-generator linux-modules-extra-$(uname -r) \
    linux-image-generic linux-firmware-minimal
```

`linux-image-generic` будет подтягивать модули для новых ядер;
`linux-firmware-minimal` позволяет избежать большого набора прошивок.

#### Установка на Ubuntu 26.04

```bash
apt update
apt install --no-install-recommends systemd-zram-generator linux-image-virtual
```

Zram входит в обычные модули ядра. `linux-image-virtual` обеспечивает их
обновление вместе с ядром; дополнительные модули и прошивки для zram не нужны.
Если уже установлен `linux-image-generic`, его можно оставить.

#### Размер и приоритет zram

Для обеих версий задайте ёмкость, равную RAM, и приоритет 100.
Ёмкость — предел данных до сжатия:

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

Если zram уже активен, перезагрузите VPS для применения нового размера и алгоритма.
Используем `zstd` со стандартным уровнем сжатия 3 ради экономии RAM.
В сравнительном стресс-тесте около 850 МиБ данных занимали 142 МиБ RAM
с `zstd` против 202 МиБ с `lzo-rle`, при сопоставимой нагрузке на CPU.
Zram будет автоматически запускаться при загрузке.

#### Проверка zram

Проверьте `free -h`, `swapon --show` и `zramctl`: размер zram должен быть равен RAM,
приоритет swap — 100, алгоритм — `zstd`.
В выводе `free` поле `available` показывает доступную RAM;
в `zramctl` поле `DATA` — размер данных до сжатия, `TOTAL` — занятую RAM с накладными
расходами.

## После установки
1. Убедитесь, что безопасный DNS отключен в настройках вашего браузера.
   В chrome: Перейдите в Настройки > Конфиденциальность и безопасность > Безопасность, прокрутите до раздела "Дополнительные" и выключите "Использовать безопасный DNS"
2. Установите модули DKMS для openvpn и/или amnezia wireguard (если вы их используете):
    - [Включение OpenVPN Data Channel Offload (DCO)](#включение-openvpn-data-channel-offload-dco)
    - [Включение расширения ядра Amnezia Wireguard](#включение-расширения-ядра-amnezia-wireguard)

## Доступ к админ-панелям

### HTTPS
По умолчанию все контейнеры доступны через https. Для управления сертификатами используется отдельный контейнер `https`.
Если домен не задан, Caddy определяет публичный IPv4 сервера и запрашивает для него краткосрочный сертификат Let's Encrypt. До успешной проверки ACME используется постоянный самоподписанный сертификат, поэтому HTTPS и ocserv запускаются, даже когда `80/tcp` недоступен из Интернета.
Caddy передаёт все соединения со своего Layer 4 listener на `443/tcp` в ocserv и сообщает исходный адрес клиента через PROXY protocol v2. Dashboard использует отдельный HTTPS-порт `444/tcp`, а канал DTLS ocserv публикуется напрямую на `443/udp`.

- dashboard: https://%your-server-ip%:444
- adguard: https://%your-server-ip%:1443
- filebrowser: https://%your-server-ip%:2443
- openvpn: https://%your-server-ip%:3443
- wireguard: https://%your-server-ip%:4443
- wireguard-amnezia: https://%your-server-ip%:5443

#### Собственные сайты на портах 80 и 444

Дополнительные конфигурации Caddy можно сохранять в каталоге `config/https/config/sites-enabled`. Каталог создаётся автоматически при запуске контейнера `https`, а все файлы из него подключаются к основному Caddyfile.

Например, чтобы опубликовать сервис `my-app`, доступный в Docker-сети на порту `8080`, создайте файл `config/https/config/sites-enabled/my-app.caddy`:

```caddyfile
example.com {
  reverse_proxy my-app:8080
}
```

Caddy будет принимать запросы к `example.com` на портах 80 и 444, автоматически перенаправлять HTTP на HTTPS-порт 444 и управлять TLS-сертификатом. Домен должен указывать на сервер, а сервис `my-app` должен быть доступен контейнеру `https` в общей Docker-сети.

После добавления или изменения конфигурации перезапустите контейнер:

```shell
docker service update --force antizapret_https || docker compose restart https
```


### Локальная сеть
Когда вы подключены к VPN, вы можете получить доступ к контейнерам, не открывая порты в интернет:
- http://adguard.antizapret:3000
- http://dashboard.antizapret:80
- http://wireguard-amnezia.antizapret:51821
- http://wireguard.antizapret:51821
- http://openvpn-ui.antizapret:8080
- http://filebrowser.antizapret:80

### HTTP:
По умолчанию контейнеры не открывают веб-панели в интернет. Все веб-панели проксируются через контейнер `https`.
Если вы хотите открыть HTTP в интернет, добавьте перенаправление портов в docker-compose.override.yml.
Пример:
```yml
services:
   adguard:
      #...
      ports:
        - "3000:3000/tcp"
```

Список портов по умолчанию:

- adguard: http://%your-server-ip%:3000
- dashboard: http://%your-server-ip%:80
- wireguard-amnezia: http://%your-server-ip%:51821
- wireguard: http://%your-server-ip%:51821
- openvpn-ui: http://%your-server-ip%:8080
- filebrowser: http://%your-server-ip%:80

Некоторые контейнеры используют одинаковые порты. Поэтому вам нужно выбрать уникальный внешний порт в docker-compose.override.yml.

## Обновление

При обновлении ocserv до 1.6 в собственных IPv6-конфигах учтите смену адреса
сервера: теперь это адрес сети, а не адрес сети плюс один. Ошибочные или
недоступные конфиги пользователей/групп теперь приводят к отказу в подключении
для соответствующей сессии. Стандартный IPv4-конфиг проекта менять не нужно.
В Caddy 2.11.9 лимит заголовков запроса по умолчанию составляет 16 КиБ, а
таймауты простоя чтения/записи — одну минуту; для собственных приложений эти
значения можно переопределить в конфигурации Caddy.

- Одиночный экземпляр
   ```shell
   git pull --rebase
   docker compose down --remove-orphans
   docker compose up -d --remove-orphans
   docker system prune -af
   ```
- Режим Swarm:
   ```shell
   git pull --rebase
   docker pull xtrime/antizapret-vpn:6
   docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:6 compose2swarm | docker stack deploy --prune -c - antizapret
   docker system prune -af
   ```

### Обновление с v5

1. Обновите контейнеры:
- Режим Docker Compose (один сервер):
   ```shell
   docker compose down --remove-orphans
   git fetch && git checkout v6 && git pull --rebase
   docker compose down --remove-orphans
   docker compose up -d --remove-orphans
   docker system prune -af
   ```
- Режим Swarm:
   ```shell
   docker stack rm antizapret && sleep 10
   git fetch && git checkout v6 && git pull --rebase
   docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:6 compose2swarm | docker stack deploy --prune -c - antizapret
   docker system prune -af
   ```
2. Обновите клиентов:
   - Wireguard/Amnezia
     - Проверьте, что ваш пароль длиннее 12 символов. Обновите при необходимости в docker-compose.override.yml
     - Скачайте новые конфигурации клиентов или вручную добавьте `14.16.0.0/14` в AllowedIps в старых конфигурациях.
   - OpenVPN
     - Нажмите save на странице конфигурации сервера openvpn-ui: http://openvpn-ui.antizapret:8080/ov/config/ а затем перезапустите сервер openvpn.
     - Установите новый dkms модуль на хост: `apt remove openvpn-dkms-dco` + https://github.com/xtrime-ru/antizapret-vpn-docker/blob/v6/README.md?tab=readme-ov-file#enable-openvpn-data-channel-offload-dco
   - Socks
   Замените его на контейнер proxy и переименуйте переменные окружения. См. пример: https://github.com/xtrime-ru/antizapret-vpn-docker/blob/v6/docker-compose.override.sample.yml#L75-L105
   Убедитесь, что используете надежный пароль, потому что теперь HTTPS прокси доступен из интернета.

Если вы добавляли в AdGuard Home свои правила с `dnsrewrite=SERVFAIL` для
пропуска узла выхода VPN, замените в них `dnsrewrite=SERVFAIL` на
`dnsrewrite=REFUSED`. Два штатных правила обновляются автоматически.

## Сброс:
Удалить все настройки, VPN-конфигурации и вернуть начальное состояние сервиса:
```shell
docker stack rm antizapret || docker compose down --remove-orphans
rm -rf config/*
git restore config
```

# Документация

## FAQ (Часто задаваемые вопросы)

1. Как получить VPN-конфигурации?
    - OVPN:
        1. https://%your-server-ip%:3443/certificates
        1. Создать сертификат
        1. Введите любое имя и оставьте остальные поля как есть
        1. Нажмите "Create". Новый сертификат появится в списке.
        1. Нажмите на имя сертификата в списке, чтобы скачать его.
    - Wireguard или Amnezia:
        1. Перейдите на https://%your-server-ip%:4443 или https://%your-server-ip%:5443
        2. Нажмите "New"
        3. Введите любое имя.
        4. Создайте клиента
        5. Нажмите кнопку скачивания в списке.
        6. QR-коды не работают для Amnezia Wireguard, так как конфиг слишком большой для QR-кода
2. Какой клиент Amnezia Wireguard использовать?
   Рекомендуемый клиент для Amnezia Wireguard - AmneziaWG:
    - [Android (Google Play)](https://play.google.com/store/apps/details?id=org.amnezia.awg)
    - [iOS (App Store)](https://apps.apple.com/app/amneziawg/id6478942365)
    - [Windows (GitHub)](https://github.com/amnezia-vpn/amneziawg-windows-client/releases)
3. Почему OpenVPN-клиент не подключается к серверу?
   Большинство провайдеров блокируют протокол openvpn, особенно к зарубежным IP.
   Симптомы: клиент подключается, но после передачи нескольких байт сервер перестает отвечать, и соединение разрывается.

   - По умолчанию контейнер openvpn использует легкую обфускацию UDP-пакетов.
     Это работает на большинстве клиентов (включая роутеры), но все еще может блокироваться провайдерами.
     См. переменную окружения [OBFUSCATE_TYPE](#openvpn).
     Попробуйте изменить ее со значения по умолчанию `1` (легкая) на `2` (сильная) или `0` (выкл).
   - Используйте каскадное соединение или swarm-режим [cascade](#блокировка-vpn--хостинга)
4. Почему VPN-соединение может быть медленным и иметь много потерянных пакетов?
   1. Сначала используйте воспроизводимый тест для обнаружения проблем: [Тест скорости с iperf3](#тест-скорости-с-iperf3)
   2. Проверьте, не перегружен ли процессор на вашем хостинге во время iperf-теста.
   3. Убедитесь, что модули ядра для вашего VPN установлены и работают: [OVPN DCO](#включение-openvpn-data-channel-offload-dco), [расширение ядра Amnezia Wireguard](#включение-расширения-ядра-amnezia-wireguard).
   4. Некоторые недорогие хостинги имеют очень медленные процессоры, поэтому даже с установленными модулями ядра скорость соединения не превысит 100 Мбит/с.
   5. Большинство роутеров имеют медленные процессоры и обеспечивают только 30-60 Мбит/с через openvpn. Попробуйте использовать Wireguard или Amnezia Wireguard, если роутер поддерживает это, или обновите роутер до более новой модели.
   6. По умолчанию новые установки wireguard и openvpn используют низкий MTU `1280` для стабильного соединения в любых условиях. Можно увеличить до `1480`, чтобы немного повысить скорость.
      
      Сначала проверьте, есть ли у вашего VPN-соединения проблемы со стандартным MTU.
      - MacOs: `ping -D -s 1100 youtube.com`
      - Linux: `ping -M do -s 1100 youtube.com`
      - Windows: `ping youtube.com -f -l 1100`

      Для старых установок нужно вручную уменьшить MTU в настройках:
      - Wireguard/Amezia:
        MTU должен быть меньше на сервере и клиенте.
          1. Перейдите на http://wireguard.antizapret:51821 или http://wireguard-amnezia.antizapret:51821
          1. Перейдите в `/admin/interface` и задайте MTU там тоже.
          1. Нажмите на иконку конфига клиента. Уменьшите MTU до `1280` и сохраните.
          1. Скачайте и примените новый конфиг к вашему клиенту.
          1. [Тест скорости с iperf3](#тест-скорости-с-iperf3)
      - OpenVPN:
          1. Перейдите на http://openvpn-ui.antizapret:8080/ov/config и добавьте `tun-mtu 1200` и `mssfix 1232` в конфиг сервера.
          1. Сохраните конфигурацию и перезапустите сервер.
          1. Добавьте `tun-mtu 1200` и `mssfix 1232` в ваш client.conf
          1. `tun-mtu 1200` ограничивает пакеты внутри туннеля, а `mssfix 1232` оставляет место для служебных данных OpenVPN и IPv6/UDP при MTU пути 1280 байт.
   7. Если ничего не помогает, попробуйте другой хостинг и/или [каскад](#блокировка-vpn--хостинга)
5. Как отладить проблемы с VPN?
    1. Проверьте, установлено ли VPN-соединение и работает ли DNS-сервер:
       ```shell
       > nslookup youtube.com
       
       Server:         14.16.0.1
       Address:        14.16.0.1#53
       
       Non-authoritative answer:
       Name:   youtube.com
       Address: 14.16.13.209
       ```
    2. Убедитесь, что браузер не использует DoH/Secure DNS.
    3. Проверьте, загружены ли DIST-фильтры и имеют ли они ненулевые счетчики правил: http://adguard.antizapret:3000/#filters
    4. Проверьте этапы разрешения DNS: http://adguard.antizapret:3000/#logs?response_status=all&search=youtube.com  
       Число запросов зависит от доменных правил, проверки ASN, CNAME-цепочек и кэширования. Подробнее: [Алгоритм разрешения DNS](#алгоритм-разрешения-dns)
    5. При DNS-таймаутах см. [диагностику связности Swarm](#таймауты-dns-в-adguard-как-проверить-связность-swarm).

### Таймауты DNS в AdGuard: как проверить связность Swarm

Команды `docker node` и `docker service` выполняйте на manager-узле.

#### 1. Определите, какой DNS-сервер не отвечает

```shell
docker service logs --since 10m --tail 200 --timestamps antizapret_adguard
```

Смотрите поля `upstream=` / `addr=` и текст ошибки. Таймаут обращения к CoreDNS:

```text
[error] dnsproxy: response received upstream_type=main addr=coredns:53 proto=udp status="exchanging with coredns:53 over udp: read udp 10.200.0.33:53380->10.200.0.18:53: i/o timeout"
```

Если таймауты есть только для `coredns:53`, а внешние upstream Google, Cloudflare и другие отвечают, проверяйте внутреннюю цепочку `AdGuard → CoreDNS → az-world/az-local`. Это ещё не доказывает потерю пакетов: запрос может дойти, но ответ задержаться при дальнейшей обработке или потеряться на обратном пути.

Не путайте DNS-сервер с клиентом AdGuard. Таймаут внешнего upstream:

```text
[error] dnsproxy: response received upstream_type=custom client_name=coredns addr=https://8.8.8.8:443/dns-query proto=tcp status="… Client.Timeout exceeded while awaiting headers"
```

Здесь `client_name=coredns` — имя клиента, а таймаут произошёл при обращении к **Google DNS**. В таком случае проверяйте также доступ к внешним DNS, исходящий HTTPS и ошибки upstream. Сопоставляйте ошибки за один период времени, желательно для одного домена. Запросы и ответы также доступны в [журнале AdGuard](http://adguard.antizapret:3000/#logs).

#### 2. Проверьте доступность нод

```shell
docker node ls
```

```text
ID                         HOSTNAME   STATUS   AVAILABILITY   MANAGER STATUS   ENGINE VERSION
ce9ydb2mezb20hvdgtyksdec4 *  az-local   Ready    Active         Leader           29.9.0
x0ft0wbjotegkj0o6z51h47r8    az-world   Ready    Active                          29.9.0
```

Ожидаются `Ready` и `Active`; manager должен иметь статус `Leader` или `Reachable`. `Down` / `Unknown` требуют проверки связи между хостами и Docker daemon, `Drain` / `Pause` влияют на размещение задач. `Ready` подтверждает связь управления Swarm, но не исправность overlay-сети для трафика контейнеров.

#### 3. Проверьте сервисы и историю задач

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

Для указанных DNS-сервисов ожидается `1/1`. `0/1`, `Pending`, `Rejected` или повторяющиеся свежие `Failed` требуют изучения `ERROR` и логов сервиса. `docker service ls` не показывает историю перезапусков: её показывает [docker service ps](https://docs.docker.com/reference/cli/docker/service/ps/). Повторите проверку через 30–60 секунд: текущие задачи должны оставаться теми же, а время `Running` — расти. Старый `Failed` после обновления или перезагрузки сам по себе не означает текущую проблему.

#### 4. Сопоставьте логи с тестовыми запросами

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

Ищите DNS-строки `Request:` / `Reply:` и записи CoreDNS, а не только HTTP-запросы `/config-md5/`. В проекте логирование DNS включено по умолчанию. `REFUSED` от `az-local` или `az-world` может быть штатным ответом, если домен не соответствует правилам этого узла: CoreDNS переходит к следующему upstream. При успешном ответе `az-world` тот же запрос не обязан появляться у `az-local`.

Чтобы проверить каждый сервер отдельно, выполните на **хосте, где запущен контейнер AdGuard** (обычно `az-local`):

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

Если `ADGUARD_ID` пуст, найдите нужный хост через `docker service ps antizapret_adguard`; `docker ps` видит только локальные контейнеры. `NOERROR` и `SERVFAIL` означают, что DNS-ответ получен. `communications error … timed out` / `no servers could be reached` означают, что за заданное время ответ не пришёл.

Эти пробы обходят кэш AdGuard. Для проверки полной цепочки выполните на VPN-клиенте `nslookup youtube.com 14.16.0.1`; при попадании в кэш или адресный upstream запрос не обязан идти в CoreDNS. Прямые пробы к узлам выхода проверяют путь от AdGuard; путь от CoreDNS проверяйте по логам одного запроса. Запись CoreDNS может появиться только после завершения обработки — дождитесь ответа или таймаута.

Если `docker service logs` сообщает `incomplete log stream`, отсутствие строк не доказывает отсутствие запросов. Найдите текущую задачу через `docker service ps` и прочитайте локальные логи на её хосте, например для `az-world`:

```shell
docker ps --filter label=com.docker.swarm.service.name=antizapret_az-world
AZ_WORLD_ID=$(docker ps -q --filter label=com.docker.swarm.service.name=antizapret_az-world --filter status=running | head -n 1)
docker logs --since 10m --tail 200 --timestamps "$AZ_WORLD_ID"
```

#### 5. Проверьте firewall и сеть между серверами

Если overlay-сеть Docker Swarm не работает, тестовые DNS-запросы из шага 4 к недоступным контейнерам завершатся таймаутом: `communications error … timed out` / `no servers could be reached`. Ноды при этом могут быть `Ready`, а сервисы — иметь все запущенные реплики.

Дополнительно проверьте доступность `az-world` из контейнера AdGuard на `az-local`:

```shell
docker exec "$ADGUARD_ID" ping -c 4 -W 2 az-world.antizapret
```

При неработающей overlay-сети ответы на ping также не придут (`100% packet loss`). Если DNS-запросы завершаются таймаутом и ping не проходит, проверьте firewall и сеть между серверами. Отсутствие ответа на ping само по себе может быть вызвано блокировкой ICMP.

1. Проверьте firewall на **обоих серверах**: UFW, правила iptables или другой используемый firewall. Убедитесь, что он разрешает трафик между нодами Swarm, включая пересылку трафика контейнеров.
2. Если серверы находятся в облаке, проверьте также сетевые правила в панели провайдера (security groups).
3. Убедитесь, что между нодами разрешены [порты и протоколы Docker Swarm](https://docs.docker.com/engine/swarm/swarm-tutorial/#open-protocols-and-ports-between-the-hosts):
   - TCP `2377` — доступ к manager;
   - TCP и UDP `7946` — обмен между нодами;
   - UDP `4789` — трафик overlay-сети (если data path port не изменён);
   - IP-протокол `50` (ESP) — для шифрованной overlay-сети. Это протокол, а не порт `50`.
4. Если используется Яндекс Облако / 1:1 NAT, проверьте [проблему с шифрованной overlay-сетью](#яндекс-облако-нет-связи-между-az-local-и-az-world).

Разрешайте эти подключения только между нодами Swarm. После исправления правил повторите DNS-пробы из шага 4 и проверьте логи.

### Яндекс Облако: нет связи между az-local и az-world

Если `az-local` размещён в Яндекс Облаке (Яндекс.Облако / Yandex Cloud, yandex.cloud), причиной отсутствия связи с `az-world` может быть шифрование overlay-сети Docker Swarm при 1:1 NAT. По [документации Yandex Cloud](https://yandex.cloud/en/docs/compute/concepts/network), публичный IP виртуальной машины отображается через NAT на внутренний адрес, например `10.128.0.22`. В Docker/Moby есть [открытая проблема #37115](https://github.com/moby/moby/issues/37115) с похожими симптомами для AWS/GCE: шифрованный overlay не передаёт трафик через 1:1 NAT. Обход проблемы — отключение шифрования overlay-сети.

Дополнительный симптом: в [фильтрах AdGuard](http://adguard.antizapret:3000/#filters) у правил `az-local` есть ненулевые счётчики, а у `az-world` — нули. Это повод проверить связность узлов и загрузку фильтров; само по себе такое состояние не доказывает проблему с NAT.

Чтобы применить обход:

1. В `docker-compose.override.yml` добавьте переопределение:
   ```yaml
   networks:
     default:
       driver_opts:
         encrypted: !reset null
   ```
   `!reset null` удаляет унаследованную опцию `encrypted`, сохраняя остальные параметры сети. Не используйте `encrypted: "false"`: наличие этой опции включает шифрование.
2. На первичном/manager-узле удалите стек:
   ```shell
   docker stack rm antizapret
   ```
3. Дождитесь удаления сервисов и overlay-сети `antizapret_default`. Проверьте `docker stack ls` и `docker network ls`. Если сеть осталась после удаления сервисов, удалите её вручную:
   ```shell
   docker network rm antizapret_default
   ```
4. Заново разверните весь стек с изменённой конфигурацией:
   ```shell
   docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:6 compose2swarm | docker stack deploy --prune -c - antizapret
   ```
5. Проверьте связь с `az-world` и обновление его фильтров в AdGuard.

Простого перезапуска контейнеров или обновления стека недостаточно: существующую сеть нужно пересоздать. Во время удаления и повторного развёртывания стека VPN будет недоступен. После удаления `encrypted` трафик overlay-сети между серверами больше не шифруется Docker; шифрование клиентского VPN-соединения сохраняется.

## Алгоритм разрешения DNS

Схемы показывают IPv4-запросы (`A`). AdGuard использует ClientID `az-local`, `az-world` и `az-resolver`, чтобы применять разные правила и upstream к внутренним запросам. Конфигурация AdGuard по умолчанию отключает ответы `AAAA`.

### Docker Swarm

```mermaid
flowchart TB
    client["VPN-клиент"] --> adguard["AdGuard Home"]
    adguard -->|Блокировка| blocked["Ответ блокировки"]
    adguard -->|Upstream для домена| external["Внешний DNS"]
    adguard -->|Обычный запрос| core["CoreDNS"]
    core --> world["az-world (dnsmap)"]
    world -->|Совпал домен или ASN| world_ip["VPN-адрес: 14.18.0.0/15"]
    world -->|REFUSED или узел исключён| local_exit["az-local (dnsmap)"]
    local_exit -->|Совпал домен или ASN| local_ip["VPN-адрес: 14.16.0.0/15"]
    local_exit -->|REFUSED или узел исключён| direct_dns["Прямой DNS через AdGuard (клиент coredns)"]
    direct_dns --> external
    adguard -.->|Сбой основного upstream| fallback_dns["Резервный DNS AdGuard"]
```

### Один сервер (Docker Compose)

```mermaid
flowchart TB
    client["VPN-клиент"] --> adguard["AdGuard Home"]
    adguard -->|Блокировка| blocked["Ответ блокировки"]
    adguard -->|Upstream для домена| external["Внешний DNS"]
    adguard -->|Обычный запрос| core["CoreDNS"]
    core --> local_exit["az-local (dnsmap)"]
    local_exit -->|Совпал домен или ASN| local_ip["VPN-адрес: 14.16.0.0/15"]
    local_exit -->|REFUSED или узел исключён| direct_dns["Прямой DNS через AdGuard (клиент coredns)"]
    direct_dns --> external
    adguard -.->|Сбой основного upstream| fallback_dns["Резервный DNS AdGuard"]
```

В Swarm CoreDNS опрашивает сначала `az-world`, затем `az-local`, затем AdGuard от имени клиента `coredns`, который использует внешние DNS-серверы. При ответе `REFUSED` запрос сразу переходит к следующему серверу. Ответ `SERVFAIL` от upstream передаётся клиенту. Для проверки доступности подходит любой DNS-ответ.

При сетевой ошибке `max_connect_attempts 1` завершает текущий запрос с `SERVFAIL`. CoreDNS запускает фоновые проверки с интервалом в одну секунду. С настройкой `max_fails 3` CoreDNS 1.15.0 пропускает узел после четырёх неудачных проверок подряд и возвращает ему приоритет после первой успешной проверки. Время переключения зависит от сетевых таймаутов.

CoreDNS сохраняет исходный TTL, поэтому резервный ответ может остаться в кэше после восстановления связи. Каждые 5 секунд скрипт обновляет список узлов по данным Docker DNS. Если исчезли все адреса, сохраняется последний рабочий Corefile.

При раздельном обновлении сначала обновите CoreDNS, затем AdGuard и узлы выхода. При запуске entrypoint AdGuard переводит на `REFUSED` два штатных правила для `az-local` и `az-world`. Подписки обновляются штатным механизмом AdGuard. Если пользовательское правило использует `SERVFAIL` для пропуска узла, обновите его отдельно.

В односерверном Compose CoreDNS использует только `az-local` перед переходом к AdGuard. Локальные и зарубежные доменные списки применяются к ClientID `az-local`, а `ASN_FILES` включает оба итоговых ASN-списка. Если основной upstream AdGuard недоступен, AdGuard может обратиться к своим [резервным DNS-серверам](#upstream-dns-для-adguard).

### Внутри узла выхода: домены и ASN

```mermaid
flowchart TB
    query["Исходный A-запрос"] --> exit_query["AdGuard с ClientID az-local или az-world"]
    exit_query -->|NOERROR с A-записями| mapped["Виртуальные IPv4-адреса и DNAT"]
    exit_query -->|REFUSED| resolver["AdGuard с ClientID az-resolver"]
    exit_query -->|Другой ответ| original["Вернуть ответ в CoreDNS"]
    resolver -->|NOERROR с A-записями| asn_match{"Совпала ASN или организация?"}
    resolver -->|Другой ответ| original
    asn_match -->|Да| mapped
    asn_match -->|Нет| refused["Вернуть REFUSED в CoreDNS"]
```

1. `dnsmap` отправляет исходный запрос в AdGuard по протоколу DoH через внутренний HTTP на `/dns-query/<CLIENT>`, где `<CLIENT>` — `az-local` или `az-world`. Порт DoH AdGuard по умолчанию — `3000`.
2. Совпавшее доменное include-правило отменяет стандартный rewrite `REFUSED` для этого клиента, если одновременно не совпало исключение с `important`. Если ответ содержит IPv4-адреса, `dnsmap` сразу подменяет их: в этой ветке ASN не проверяется и запрос к `az-resolver` не выполняется.
3. Если первый ответ — `REFUSED`, `dnsmap` повторяет тот же исходный запрос с ClientID `az-resolver`. Для этого клиента по умолчанию используются Cloudflare, Google и Quad9 вместо CoreDNS.
4. Совпавшее доменное исключение также возвращает `REFUSED` для `az-resolver`, останавливая проверку ASN после запрета обычного include на первом запросе. Другие ошибки резолвера также возвращаются без создания подменных адресов.
5. При успешном прямом разрешении `dnsmap` проверяет IPv4-адреса по базе ASN MaxMind. Если хотя бы один адрес совпал с номером ASN, подстрокой организации или regex организации, все IPv4-адреса ответа подменяются для этого узла выхода. При отсутствии совпадений CoreDNS получает исходный `REFUSED`.
6. При подмене `dnsmap` удаляет CNAME-записи, заменяет A-записи виртуальными адресами под исходным именем запроса и устанавливает TTL 300 секунд. Для виртуальных адресов создаются DNAT-правила к реальным адресам.

Для запроса `HTTPS` при ответе `REFUSED` от ClientID узла `dnsmap` выполняет отдельный запрос `A` для проверки ASN. Из возвращаемых записей HTTPS удаляются подсказки IPv4 и IPv6. Записи, для которых эти подсказки обязательны, отбрасываются. Пустой ответ не создаёт подменных адресов. Ошибка установки правил подмены возвращает `SERVFAIL`. Пулы адресов и файлы правил описаны в разделе [Правила маршрутизации: include, exclude и ASN](#правила-маршрутизации-include-exclude-и-asn).

### Разрешение CNAME и прямые исключения

CoreDNS передаёт ответы без повторных запросов каждой CNAME-цели. Для маршрутизации CDN `dnsmap` проверяет полученные IPv4-адреса по правилам ASN MaxMind.

Общий `lists/exclude.txt` подключает списки Steam, PlayStation и Rockstar из v2fly. Фильтр AdGuard **Direct Access Rules** создаёт rewrite-правила `REFUSED` с `important` для `az-local`, `az-world` и `az-resolver`, перекрывая обычные Custom/Dist include и останавливая ASN-маршрутизацию. Затем CoreDNS получает прямой ответ через AdGuard. Независимые IP-маршруты продолжают действовать. Новый список служит только источником правил AdGuard и не удаляет строки из include-списков.

### Как читать журнал запросов

При разборе доменной и ASN-маршрутизации журнал AdGuard может показывать:

| Клиент | Ответ | Что означает |
|---|---|---|
| `az-world` или `az-local` | `REFUSED` | Include не совпал или был перекрыт исключением с `important`; далее следует запрос резолвера |
| `az-resolver` | `NOERROR`, реальные IPv4-адреса | Прямое разрешение для последующей проверки ASN |
| `az-resolver` | `REFUSED` от исключения | Для запроса не применяется ни доменная, ни ASN-маршрутизация |
| Исходный VPN-клиент | `NOERROR`, `14.18.*` или `14.16.*` | Узел выхода подменил адреса для VPN |

Одна запись `REFUSED` для ClientID узла выхода не доказывает, что узел пропущен: проверьте последующий запрос `az-resolver` и сообщения `ASN match` в логах контейнера выхода. Если все узлы вернули `REFUSED`, запрос от `coredns` к обычному upstream даёт прямой ответ. Кэширование и CNAME-цепочки меняют число записей в журнале для одного клиентского запроса.

## Правила маршрутизации: include, exclude и ASN

По умолчанию подключены дистрибутивные (`dist`) списки доменов, IP и ASN. Доменные списки проекта автоматически обновляются самим AdGuard Home через GitHub с использованием адаптера списков. IP- и ASN-списки отдельно загружает и обновляет контейнер antizapret из GitHub. Для стандартной настройки вручную добавлять правила не нужно. Пользовательские файлы необязательны: используйте их только для своих дополнений или исключений из готовых списков.

Пользовательские файлы позволяют направлять домены и IP-сети через VPN или исключать их. Доменные исключения имеют приоритет над обычными доменными include и ASN-маршрутизацией. Файлы исключений IP и ASN удаляют совпавшие строки из соответствующих списков; доменные исключения не удаляют независимые IP/CIDR-маршруты.

### Файлы пользовательских правил

Файлы находятся в `./config/antizapret/custom/` на соответствующем узле выхода и подключаются в `/root/antizapret/config/custom/` внутри контейнера. В Swarm-режиме доменные файлы редактируются на том узле, чьи списки нужно изменить: `az-local` и `az-world` используют одинаковые имена файлов на своих хостах.

| Файл включений | Файл исключений | Что настраивает |
|---|---|---|
| `include-hosts-custom.txt` | `exclude-hosts-custom.txt` | Доменные списки этого узла; исключения также создают правила AdGuard с `important` для `az-local`, `az-world` и `az-resolver` |
| `include-ips-custom.txt` | `exclude-ips-custom.txt` | Локальные IPv4-адреса и CIDR-префиксы |
| `include-ips-world-custom.txt` | `exclude-ips-world-custom.txt` | Зарубежные IPv4-адреса и CIDR-префиксы |
| `include-asn-custom.txt` | `exclude-asn-custom.txt` | Локальные правила ASN и организаций |
| `include-asn-world-custom.txt` | `exclude-asn-world-custom.txt` | Зарубежные правила ASN и организаций |

### Включение доменов

Добавьте в `include-hosts-custom.txt` по одному домену на строку, без схемы URL и пути:

```text
example.com
subdomain.example.net
```

Домен преобразуется в правило AdGuard вида `@@||example.com^$dnsrewrite,client=az-local` (или `client=az-world` на зарубежном узле). Оно включает подмену адресов для маршрутизации домена и его поддоменов через VPN. Списки включений также принимают регулярные выражения между символами `/`, например `/^service[0-9]+\.example\.net$/`.

Пользовательские правила AdGuard и внешние доменные списки описаны в разделе [Добавление доменов](#добавление-доменов).

### Исключение доменов

Добавьте в `exclude-hosts-custom.txt` расширенные регулярные выражения. Используйте выражения без обрамления символами `/`, чтобы один шаблон работал и при фильтрации списков, и в создаваемом правиле AdGuard. Например:

```text
^example\.com$
(^|\.)example\.net$
^steampipe\.akamaized\.net$
```

Первый шаблон удаляет точную запись `example.com` из списка, второй совпадает с `example.net` и записями его поддоменов. Точки экранируются, потому что файл содержит regex-шаблоны. Фильтрация доменных списков учитывает регистр.

Доменные исключения действуют двумя способами:

1. Адаптер удаляет совпавшие входные строки из списков с `filter_custom=1` — это значение по умолчанию.
2. AdGuard загружает исключения обоих узлов как rewrite-правила `REFUSED` с `important` для `az-local`, `az-world` и `az-resolver`, перекрывая обычные include и останавливая проверку ASN.

Адаптер фильтрует записи списка, а не все имена, охваченные итоговыми правилами AdGuard. Исключение `subdomain.example.com` не удаляет запись `example.com`, но создаваемое правило AdGuard с `important` всё равно перекрывает такой include для совпавших запросов. Порядок маршрутизации: **exclude > include > ASN**. Правила, введённые прямо в AdGuard, сохраняют его штатную семантику: явное `@@…$dnsrewrite,important` может переопределить исключение. Два базовых правила `||*^$dnsrewrite=REFUSED` остаются без `important`, чтобы обычные include могли их отменять.

Оба фильтра исключений относятся ко всем трём внутренним клиентам, поэтому исключение с одного узла действует и на другом. Исключение домена не удаляет независимые IP/CIDR-маршруты. CoreDNS больше не запрашивает CNAME-цели отдельно.

Общий `lists/exclude.txt` отличается от этих пользовательских regex-файлов: он использует синтаксис v2fly и служит только источником фильтра AdGuard **Direct Access Rules**. Он не удаляет входные строки из include-списков. Существующий параметр `filter_custom` сохраняет текстовую фильтрацию по `exclude-hosts-custom.txt`.

Например, обычный include для `example.com` может сосуществовать с таким создаваемым исключением:

```text
||direct.example.com^$dnsrewrite=REFUSED,client=az-local|az-world|az-resolver,important
```

Запросы для `direct.example.com` и его поддоменов обходят доменную и ASN-маршрутизацию на обоих узлах выхода. Финальный запрос AdGuard от клиента `coredns` не входит в область действия исключения и возвращает прямой ответ.

### Добавление ASN

Правила ASN позволяют направлять домены через VPN-узел на основании сети, которой принадлежат
разрешённые IPv4-адреса. Если обычный запрос AdGuard для `az-local` или `az-world` вернул
`REFUSED`, `dnsmap` разрешает домен напрямую через клиента `az-resolver` и проверяет
A-записи по базе ASN MaxMind. Если хотя бы один адрес совпал с правилом, все IPv4-адреса из
этого DNS-ответа заменяются внутренними адресами `dnsmap`, трафик к которым направляется через
соответствующий VPN-узел. Если A-записей нет или ни одна сеть не совпала, сохраняется исходный
отфильтрованный ответ.

Каждая непустая строка может содержать:

- Точный номер ASN: `AS13335` или `13335`
- Регистронезависимую подстроку исходного названия организации MaxMind: `Cloudflare`
- Регистронезависимое регулярное выражение между символами `/`: `/\bg-?core\b/`

Точный ASN можно ограничить именем из DNS-запроса через `domain:` или `regexp:`:

```text
AS15169 domain:googlevideo.com
AS15169 domain:youtube.com
AS21395 regexp:^rr?[0-9]+---sn-example\.googlevideo\.com$
```

`domain:` охватывает домен и его поддомены. `regexp:` проверяет имя из запроса регулярным выражением Python. Оба варианта игнорируют регистр и завершающую DNS-точку. В строке должны совпасть и ASN, и домен; отдельные строки работают как альтернативы. Указывайте один шаблон на строку, повторяя ASN для перечисления доменов. Запятые остаются частью регулярного выражения, а не разделителем списка. Префиксы соответствуют обозначениям доменных шаблонов v2fly; условия ASN — расширение проекта.

При добавлении ограничений замените прежнее правило без условия: оставшийся `AS15169` или совпадающее правило организации продолжит направлять все домены этой сети через узел. Ошибка в условии отклоняет новый список; работающий резолвер сохраняет прежние правила.

Списки включений поддерживают комментарии с `#` на отдельных строках или после правила. В файлах исключений поддерживаются такие же комментарии.
Дистрибутивные правила из `ASN_URL` и `ASN_WORLD_URL` объединяются с соответствующими файлами
пользовательских включений. Исключения применяются без учёта регистра до создания рабочих списков.

ASN-исключения ищут буквальный текст без учёта регистра по границам слов (`grep -F -i -w`). `AS15169` удаляет все строки с этим обозначением, включая правила с `domain:` и `regexp:`, но не совпадает с `AS151690` или формой `15169`. Используйте формат номера из списка включений. Условие позволяет сузить исключаемый текст; регулярные выражения в исключениях воспринимаются буквально. Названия организаций также сравниваются по границам слов: `Cloudflare` удалит `Cloudflare Inc.`, но не `NotCloudflare`. Оставшиеся правила организаций всё ещё могут совпасть с сетью. ASN-исключения не удаляют независимые доменные и IP-правила.

В односерверном Compose-режиме `ASN_FILES` передаёт `az-local` оба итоговых ASN-файла, поэтому
оба списка маршрутизируются через локальный узел выхода. В Swarm-режиме каждый сервис выхода
получает только собственный ASN-файл.

Для отладки фильтров `dnsmap` записывает в лог IP-адрес, ASN и организацию как для совпавших,
так и для несовпавших сетей. Сообщение `ASN data not found` означает, что в MaxMind нет записи
для адреса. Пустые адреса и `0.0.0.0` игнорируются без обращения к базе. При успешном совпадении
в лог также выводится конкретное правило ASN, подстрока или регулярное выражение, запустившее
маршрутизацию.

### Добавление IP/подсетей

Для пользовательских IP-маршрутов используются следующие файлы:

- Локальные сети: `./config/antizapret/custom/include-ips-custom.txt` и `./config/antizapret/custom/exclude-ips-custom.txt`.
- Зарубежные сети: `./config/antizapret/custom/include-ips-world-custom.txt` и `./config/antizapret/custom/exclude-ips-world-custom.txt`.

Добавьте IPv4-адреса или CIDR-префиксы, по одному на строку, в соответствующий файл включений:

```text
192.0.2.10
198.51.100.0/24
```

Пользовательский файл включений объединяется с дистрибутивным списком из `IPS_URL` для локальных сетей или `IPS_WORLD_URL` для зарубежных. Соответствующий файл исключений фильтрует объединённый список расширенными регулярными выражениями. Чтобы удалить обе записи из примера, добавьте:

```text
^192\.0\.2\.10$
^198\.51\.100\.0/24$
```

Это фильтрация текста, а не вычитание подсетей: исключение `198.51.100.10` не исключает адрес из включённой подсети `198.51.100.0/24`. В отличие от доменных правил и ASN, IP-списки создают маршруты для реальных адресов без подмены DNS-ответов. Удаление IP-записи не отключает маршрутизацию через VPN, включённую доменным правилом или ASN, а `exclude-hosts-custom.txt` не удаляет IP-маршруты.

VPN-клиенту также нужны маршруты для этих реальных адресов. OpenVPN создаёт push-маршруты из IP-списков; WireGuard/AmneziaWG добавляет их в AllowedIPs по умолчанию, если `WG_ALLOWED_IPS` не задан. После изменений переподключите OpenVPN-клиенты и скачайте/примените обновлённые конфигурации WireGuard либо используйте BGP на поддерживаемых роутерах.

### Прямое разрешение доменов на CDN из VPN-списков

Общий фильтр **Direct Access Rules** загружает `lists/exclude.txt` через `format=v2fly&exclude=1`. Steam, PlayStation и Rockstar используют прямое разрешение даже на CDN с ASN из VPN-списков. При запуске обновлённого контейнера AdGuard добавляется отсутствующий фильтр, а штатные URL **Excluded Custom Local/World Rules** переводятся на `exclude=1&regex=1` с сохранением ID и включённости фильтров. Следующая фоновая задача Docktinel обновляет кешированные фильтры и очищает DNS-кэш AdGuard. Пользовательские правила и Custom include-фильтры сохраняются. Старая общая upstream-запись Steam/Rockstar удаляется.

Отдельный фильтр **Direct Access Rules - IP Checkers** загружает список v2fly `category-ip-geo-detect` напрямую. Он направляет сервисы проверки IP напрямую; его можно отключить независимо от игровых исключений.

Для собственных исключений добавьте регулярное выражение в `exclude-hosts-custom.txt`. Оно удаляет совпавшие строки доменных списков и останавливает проверку ASN для совпавших имён. Исключения с `important` также перекрывают обычные include для родительского домена. Независимые IP-маршруты всё ещё могут направлять трафик через VPN.

Чтобы обойти всю цепочку узлов выхода, можно задать отдельный upstream: добавьте `[/example.com/]https://1.1.1.1/dns-query` в **Настройки → Настройки DNS → Upstream DNS-серверы**, сохранив `coredns` и остальные upstream. После изменения правил очистите DNS-кэши.

### Обновление и проверка правил

Контейнеры выхода проверяют метаданные файлов каждые 30 секунд и пересчитывают контрольные суммы только после изменений. Пересборка списков может занять больше времени из-за загрузки внешних списков. AdGuard обнаруживает изменения конфигурации, обновляет фильтры и очищает свой DNS-кэш. В Swarm-режиме редактируйте файлы на нужном узле выхода.

После обновления проверьте созданный фильтр в AdGuard, очистите DNS-кэш устройства и повторите запрос. Адреса из `14.16.0.0/15` обозначают локальный VPN-узел, а из `14.18.0.0/15` — зарубежный. Если исключение не работает, проверьте журнал запросов для исходного домена и его CNAME-целей, клиента (`az-local`, `az-world` или `az-resolver`) и сработавшее правило. Совпадения ASN также записываются в лог `dnsmap`.

[Онлайн-проверка DPI](https://hyperion-cs.github.io/dpi-checkers/ru/tcp-16-20/)

Для проверки заблокированных ASN также можно использовать DPI Detector на хосте с Docker. Запустите команду в той сети, которую хотите проверить:

```shell
docker run --rm -it --pull=always ghcr.io/runnin4ik/dpi-detector:latest --tests 3
```

Для ручной пересборки списков IP и ASN выполните `docker exec $(docker ps -q --filter=name=az | head -n1) doall`. Правила доменных исключений и фильтры AdGuard обновляются фоновыми задачами Docktinel. [Состояние контейнеров](#состояние-контейнеров)

## Добавление доменов
Пользовательские файлы включений и исключений описаны в разделе [Правила маршрутизации: include, exclude и ASN](#правила-маршрутизации-include-exclude-и-asn). Ниже описаны ручные правила AdGuard, внешние доменные списки и маршрутизация для отдельного клиента.

### Добавление доменов через правила
Откройте панель adguard: http://adguard.antizapret:3000/#custom_rules
Правила/синтаксис: https://adguard-dns.io/kb/general/dns-filtering-syntax/#basic-examples

По умолчанию AdGuard возвращает `REFUSED` для внутренних запросов от `az-local` и `az-world`. Доменное правило с `@@` и `$dnsrewrite` разрешает узлу выхода получить адреса и направить домен через VPN, если не совпало исключение с `important`. Если include не разрешил запрос, `dnsmap` обращается к `az-resolver`: исключение останавливает и этот запрос, иначе проверяются ASN. Если ни один способ не дал совпадения, CoreDNS пробует следующий upstream. Для обычных клиентских запросов сохраняется стандартная фильтрация AdGuard.


Примеры:
```
@@||subdomain.host.com^$dnsrewrite,client=az-local
@@||*.host.com^$dnsrewrite,client=az-local
# правила az-world применяются только в Swarm-режиме
@@||host.com^$dnsrewrite,client=az-world
@@||de^$dnsrewrite,client=az-world

@@/some_.*_regex/$dnsrewrite,client=az-local
```

### Добавление доменов через списки
Также вы можете добавить любые url в blocklist. http://adguard.antizapret:3000/#dns_blocklist
Необходимо использовать адаптер для парсинга и адаптации списка в различных форматах.
 - Добавить домены для локального узла выхода: `http://az-local.antizapret/list/?url=<ANY_URL>`
 - Добавить домены для отдельного мирового узла выхода в Swarm-режиме: `http://az-world.antizapret/list/?url=<ANY_URL>`
 - В односерверном Compose-режиме для обоих типов доменов используйте `az-local`.
Используйте обычные доменные списки, regex-списки с обрамлением `/` или JSON-массивы доменных строк. В обычном доменном списке берётся только первое слово до пробельного символа; атрибуты и комментарии после домена игнорируются. При `raw=1` и в regex-правилах пробелы сохраняются. Для готовых правил AdGuard задайте `raw=1`; пары IP/имя из hosts-файлов нужно предварительно преобразовать в доменные имена.

### Опции адаптера списков

 - `url` - скачать список по url
 - `file` - прочитать локальный файл. Используется для include-host-{custom,dist}.txt
 - `filter_custom=1` - фильтровать списки правилами из exclude-hosts-custom.txt.
 - `filter_dist=0` - фильтровать списки правилами из exclude-hosts-dist.txt
 - `format=list` - `list`, `json` или `v2fly`. JSON определяется по Content-Type ответа; без `format=` каждая строка обрабатывается как v2fly, если начинается с `include:`, `domain:`, `full:`, `keyword:` или `regexp:` после удаления отступов. Остальные строки обрабатываются как обычный list. Источник и вложенные include читаются потоком без накопления целых списков. Явный `format=` имеет приоритет; при `raw=1` и `regex=1` автоматический разбор отключён.
 - `exclude=0` - по умолчанию `exclude=1` создаёт rewrite-правила `REFUSED` с `important` для `az-local|az-world|az-resolver`, перекрывая обычные include и останавливая ASN fallback. Принудительно включает `allow=0`, `suffix=1`, `raw=0` и отключает custom/dist-фильтрацию источника исключений.
 - `client=az-local` - переопределить клиента даже при `exclude=1`. Несколько клиентов разделяйте символом `|`. По умолчанию для обычных списков клиент определяется автоматически, для исключений используется `az-local|az-world|az-resolver`.
 - `important` - добавить модификатор AdGuard `important` при `important=1` или отключить его при `important=0`. По умолчанию для обычных списков действует `0`, для исключений — `1`. Например, `exclude=1&client=az-resolver&important=0` создаёт правило `REFUSED` только для `az-resolver` без `important`.
 - `allow=1` - отключить эту опцию, чтобы блокировать домены из списка для этого узла выхода.
 - `raw=0` - не изменять правила
 - `suffix=1` - добавить "$dnsrewrite,client=xxx" в правила
 - `dnsrewrite=REFUSED` - указать зачение директивы dnsrewrite
 - `regex=0` - задайте `regex=1`, чтобы обернуть каждую входную строку как регулярное выражение AdGuard

Несовместимые режимы возвращают HTTP 400 до загрузки источника: `v2fly` с `raw=1` или `regex=1`, `raw=1` с `regex=1` и `exclude=1` с `raw=1`.

`format=v2fly` поддерживает домены без префикса, `domain:`, точный `full:`, `keyword:`, `regexp:`, комментарии `#` и рекурсивные `include:filename`. Атрибуты include требуют все `@attr` и исключают все `@-attr`. Имена файлов разрешаются относительно источника; абсолютные HTTP(S) include — расширение адаптера для `lists/exclude.txt`. Ошибочные правила, циклы и чрезмерная вложенность прерывают запрос; если выдача уже началась, соединение обрывается. Входящие affiliations `&list` автоматически не обнаруживаются; подключайте такие правила явно.

Пример: `http://az-local.antizapret/list/?format=v2fly&exclude=1&url=https://raw.githubusercontent.com/v2fly/domain-list-community/master/data/steam`.

### Перенаправление сайта через VPN для отдельного клиента

Чтобы направить определенный сайт через VPN только для одного клиента:

1. Найдите внутренний IP-адрес клиента в панели соответствующего VPN-сервера или в журнале запросов AdGuard Home.
2. Откройте страницу клиентов AdGuard Home: http://adguard.antizapret:3000/#clients, добавьте найденный IP-адрес в список клиентов и задайте для него следующие upstream DNS-серверы:
   ```text
   coredns
   [/*.antizapret/]127.0.0.11
   [/example.com/]udp://coredns.antizapret
   ```
3. Откройте настройки DNS AdGuard Home: http://adguard.antizapret:3000/#dns и добавьте upstream для нужного домена:
   ```text
   [/example.com/]https://1.1.1.1/dns-query
   ```
4. Добавьте `example.com` в файл `include-hosts-custom.txt`, либо добавьте на странице пользовательских правил http://adguard.antizapret:3000/#custom_rules следующее правило:
   ```text
   @@||example.com^$dnsrewrite,client=az-local
   ```

После настройки обычный локальный запрос в AdGuard Home будет возвращать реальный IP-адрес сайта, а запрос от указанного VPN-клиента — подменный внутренний IP-адрес, трафик к которому направляется через VPN.

## SOCKS5 и HTTP(S) прокси (маршрутизация для конкретных приложений)

Подмена DNS-адресов обрабатывает соединения по доменным именам. Соединение с реальным IP использует VPN, только если маршруты клиента и IP/CIDR-списки охватывают этот адрес. Используйте прокси, если нужно направить всё приложение через узел выхода без ведения доменных и IP-списков.

Сервис `proxy` основан на [3proxy](https://github.com/3proxy/3proxy) [контейнере](https://github.com/tarampampam/3proxy-docker).
Это решение для маршрутизации конкретных приложений.

### Как это работает

1. Подключитесь к VPN (OpenVPN, WireGuard или Amnezia WireGuard)
2. Настройте приложение на использование SOCKS5 или HTTP/HTTPS прокси через настройки прокси или инструменты вроде [AntizapretSOCKS5](https://github.com/danayer/AntizapretSOCKS5) (Windows), ProxyBridge, Proxifier или настроек прокси в браузере.
3. Весь трафик от этого приложения (включая прямые IP-соединения) будет выходить через выбранный серверный узел.

Доступны два контейнера прокси:
- **`proxy-local.antizapret`** — трафик выходит через **локальный** сервер
    - SOCKS5 порт: `8118`
    - HTTP порт: `8180`
    - HTTPS (local) через контейнер `https`: `https://%your_ip%:8143`
- **`proxy-world.antizapret`** — трафик выходит через **зарубежный** сервер
    - SOCKS5 порт: `8118`
    - HTTP порт: `8180`
    - HTTPS (world) через контейнер `https`: `https://%your_ip%:8243`

Аутентификация: Basic (SOCKS5/HTTP/HTTPS), настраивается через переменные окружения.
Аутентификация обязательна, потому что HTTPS-прокси доступен из интернета.

### Как отключить HTTPS-доступ из интернета
Есть два варианта:
- Очистите переменные окружения контейнера `https` для `proxy-local.antizapret` и `proxy-world.antizapret`.
- Измените `hostname` в `docker-compose.override.yml`, чтобы `caddy`/`https` не мог обращаться к ним по стандартным именам `proxy-local.antizapret` и `proxy-world.antizapret`.
Без HTTPS безопасно использовать прокси с пустыми именем пользователя и паролем.

### Когда использовать proxy вместо DNS-маршрутизации

| Сценарий | DNS-маршрутизация | Proxy |
|---|---|---|
| Приложение соединяется по домену | ✅ Работает | ✅ Работает                            |
| Приложение соединяется по IP | ❌ Не маршрутизируется | ✅ Работает                            |
| Большое количество IP для маршрутизации | ❌ Лимит OpenVPN push routes | ✅ Без лимитов                         |
| Выбор узла выхода для приложения | ❌ | ✅ Выбор local или world для приложения |

### Конфигурация

Добавьте proxy-сервисы в `docker-compose.override.yml`:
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

> **Примечание:** `proxy-world` требует режима [Docker Swarm](#docker-swarm-несколько-узлов-выхода-продвинутый) с двумя узлами.
> На одном сервере будет работать только `proxy-local`.

### Настройка клиента

1. Подключитесь к VPN
2. Настройте HTTPS-прокси, опубликованный контейнером `https`, в вашем приложении или браузере:
    - **Хост:** IP-адрес или доменное имя вашего сервера
    - **Порт локального прокси:** `8143`
    - **Порт зарубежного прокси:** `8243`
    - **Имя пользователя:** значение `PROXY_LOGIN`
    - **Пароль:** значение `PROXY_PASSWORD`

После подключения к VPN контейнеры прокси также доступны напрямую как `proxy-local.antizapret` и `proxy-world.antizapret`: SOCKS5 на порту `8118` и HTTP на порту `8180`.

## zapret2

Поддержка zapret2 основана на [bol-van/zapret2](https://github.com/bol-van/zapret2), наборе инструментов anti-DPI для модификации HTTP-, TLS- и QUIC-трафика, и использует Docker-упаковку из [vernette/ss-zapret2](https://github.com/vernette/ss-zapret2) как источник встроенных файлов zapret2. В этом контейнере zapret2 работает с трафиком узлов выхода antizapret и настраивается переменными ниже.

По умолчанию zapret2 отключен, так как может вызывать проблемы на некоторых хостингах. Чтобы включить anti-DPI обработку HTTP-, TLS- и QUIC-трафика, проходящего через узел выхода antizapret, добавьте настройку в `docker-compose.override.yml`:

```yaml
services:
  az-local:
    environment:
      - ZAPRET_ENABLED=1
```
Если Swarm-узел `az-world` также страдает от DPI, включите настройку и для него:
```yaml
services:
  az-world:
    environment:
      - ZAPRET_ENABLED=1
```

При первом запуске конфигурация zapret2 создается в `./config/antizapret/zapret2/zapret.conf`. 

При включённом zapret2 неизменённые стандартные конфиги предыдущих версий автоматически обновляются при запуске контейнера. Конфиги с пользовательскими изменениями сохраняются.

### Изменение конфигураций
Изменяйте `NFQWS2_OPT` в этом файле, чтобы подобрать стратегии для HTTP, TLS и QUIC. Чтобы снова отключить zapret2, установите `ZAPRET_ENABLED=0`.


Примените изменения командой для вашего режима запуска:

- Режим Compose:
```shell
# Docker Compose
docker compose up -d
docker compose restart az-local
```

- Режим Swarm, выполнять на primary/manager-узле
```shell
docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:6 compose2swarm | docker stack deploy --prune -c - antizapret
docker service update --force antizapret_az-local
docker service update --force antizapret_az-world
```

### Подбор стратегий
Для поиска рабочих стратегий остановите zapret2, запустите `blockcheck2.sh`, затем снова запустите zapret2. В режиме Docker Compose:

```sh
docker exec $(docker ps -q --filter=name=az-local) sh /opt/zapret2/init.d/sysv/zapret2 stop
docker exec $(docker ps -q --filter=name=az-local) sh /opt/zapret2/blockcheck2.sh
docker exec $(docker ps -q --filter=name=az-local) sh /opt/zapret2/init.d/sysv/zapret2 start
```

Для более быстрого точечного поиска передайте домены и параметры поиска:

```sh
docker exec $(docker ps -q --filter=name=az-local) sh -c 'REPEATS=8 DOMAINS="youtube.com discord.com" /opt/zapret2/blockcheck2.sh'
```

## Cloudflare WARP

Официальный клиент Cloudflare WARP установлен в образ `antizapret`, но по
умолчанию выключен. Включите его для нужного узла выхода в
`docker-compose.override.yml`:

```yaml
services:
  az-local:
    environment:
      - WARP_ENABLED=1
      - WARP_PROTOCOL=WireGuard
      - WARP_PORT=500
```

Для зарубежного узла используйте `az-world`. Примените настройки командой
`docker compose up -d`.

По умолчанию используется WireGuard на UDP/500. Для MASQUE задайте
`WARP_PROTOCOL=MASQUE` и `WARP_PORT=443` (HTTP/3 с резервным HTTP/2).
`WARP_PORT=0` включает автоматический выбор endpoint. Фиксированного IP нет,
DNS остаётся под управлением Antizapret. При включённом zapret2 нестандартные
UDP-порты MASQUE нужно добавить в его firewall-фильтр и фильтр стратегии.

Регистрация хранится в `./config/antizapret/warp` и автоматически пересоздаётся
при смене `WARP_PROTOCOL`; привязку лицензии может потребоваться восстановить.
Смена только порта сохраняет регистрацию.

### Docker Swarm

Та же настройка `WARP_ENABLED=1` работает для `az-local` и `az-world` в Swarm.
Примените override обычной командой развёртывания:

```shell
docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:6 compose2swarm | docker stack deploy --prune -c - antizapret
```

## Переменные окружения

Вы можете определить эти переменные в файле docker-compose.override.yml для своих нужд:

### Antizapret:
- `DNS=adguard` - адрес AdGuard для DNS-over-HTTPS запросов (по умолчанию `adguard`, порт DoH — `3000`).
- `CLIENT=az-local` - ClientID AdGuard, используемый dnsmap. Для зарубежного узла задаётся `az-world`.
- `AZ_SUBNET=14.16.0.0/15` - подсеть виртуальных адресов заблокированных хостов. На зарубежном узле используется `14.18.0.0/15`.
- `ROUTES` - имена контейнеров и маршрутизируемые адреса/подсети; используются для поддержания маршрутов между VPN-сервисами, DNS и узлами выхода.
- `DOALL_DISABLED=` - пропустить генерацию списков внутри контейнера. На каждый каталог `result` должен приходиться один генератор. Если каталог используют несколько контейнеров, задайте `DOALL_DISABLED=1` для всех читателей. Узлы Swarm с отдельными локальными каталогами могут генерировать списки независимо.
- `IPTABLES_SAVE_DISABLED=` - пропустить восстановление правил iptables при запуске и сохранение при остановке.
- `WARP_ENABLED=0` - задайте `1`, чтобы направить трафик узла выхода через Cloudflare WARP.
- `WARP_PROTOCOL=WireGuard` - протокол туннеля: `WireGuard` или `MASQUE` (регистр важен).
- `WARP_PORT=500` - порт входа, `1`–`65535`; `0` включает автоматический выбор endpoint клиентом. Для MASQUE обычно задаётся `443`.
- `IPS_URL=` - URL списков IP-префиксов для локального узла, разделённые точкой с запятой. Объединённый результат записывается в `result/ips.txt`.
- `IPS_WORLD_URL=` - URL списков IP-префиксов для зарубежного узла, разделённые точкой с запятой. Объединённый результат записывается в `result/ips-world.txt`.
- `ASN_URL=` - URL списков номеров ASN или названий организаций для локального узла, разделённые точкой с запятой. Объединённый результат записывается в `result/asn.txt`.
- `ASN_WORLD_URL=` - URL списков номеров ASN или названий организаций для зарубежного узла, разделённые точкой с запятой. Объединённый результат записывается в `result/asn-world.txt`.
- `ASN_FILES=` - рабочие ASN-файлы, разделённые точкой с запятой, которые читает `dnsmap`. Compose задаёт для `az-local` оба файла — `asn.txt` и `asn-world.txt`; Swarm задаёт каждому узлу выхода только соответствующий файл.
- `TUNDRA_SOCKET` - путь к Unix-сокету для внешнего протокола адресного перевода Tundra-NAT64. dnsmap выступает в роли сервера; Tundra подключается к этому сокету для разрешения пар SIIT на каждый переданный пакет. Пустая строка (по умолчанию) отключает IPv6-выход через Tundra.
- `TUNDRA_INTERFACE=tundra` - имя TUN-интерфейса Tundra для маршрутов `/32` VIP. Должно совпадать с интерфейсом, настроенным в `tundra-nat64.conf`.
- `TUNDRA_ROUTER_IPV4` - адрес службы Tundra (должен отличаться от первого адреса подсети (DNS, например `14.16.0.1`) и никогда не назначаться как SIIT VIP dnsmap). Вычисляется динамически из `AZ_SUBNET` (`.254` подсети), например `14.16.0.254` для `az-local`, `14.18.0.254` для `az-world`.
- `AAAA_PRIORITY=0` - при значении `1` домены с записями A и AAAA маршрутизируются через Tundra-NAT64, используя адрес AAAA без необходимости авторизации через AdGuard `az-ipv6-*`. Это дает разные адреса входа и выхода трафика, помогая избегать IP-банов. По умолчанию: `0` (решает авторизация AdGuard).
- `IPV6_EGRESS_MAP=` - пары `домен:группа`, разделённые запятой, для выбора IPv6-выхода по домену. Значения группы: `local` (использовать клиент AdGuard `az-ipv6-local` для авторизации), `world` (использовать клиент AdGuard `az-ipv6-world`), `direct` (только IPv4, без IPv6-выхода). Домены, не входящие в карту, используют дефолтный `ipv6_client_id`. Примечание: `local`/`world` выбирают клиент авторизации AdGuard; фактический IPv6-трафик всё равно использует Tundra-интерфейс текущего узла. Истинная маршрутизация по разным физическим узлам выхода требует отдельных экземпляров Tundra на каждом узле и не реализована в этом релизе.
- `ZAPRET_ENABLED=0` - установите `1`, чтобы включить модификацию проходящего через контейнер HTTP-, HTTPS- и QUIC-трафика с помощью zapret2.
- `ZAPRET_CONFIG=/opt/zapret2/config/zapret.conf` - путь внутри контейнера к файлу конфигурации zapret2. Конфигурация по умолчанию создается автоматически при первом запуске и сохраняется в `./config/antizapret/zapret2/zapret.conf`.

### Adguard:
- `ROUTES` - имена контейнеров и маршрутизируемые адреса/подсети. Обновление маршрутов обеспечивает доступность VPN-клиентов и узлов выхода; ClientID и IP клиентов отдельно настраиваются entrypoint и фоновой задачей Docktinel в AdGuard.
- `AZ_WORLD_ENABLED=` - включает отдельного клиента `az-world`, отслеживание его IP и checksum мировой конфигурации. Автоматически устанавливается в `1` файлом `compose.swarm.yml`; в односерверном Compose-режиме оставьте переменную пустой.
- `ADGUARDHOME_PORT=3000`
- `ADGUARDHOME_USERNAME=admin`
- `ADGUARDHOME_PASSWORD=`
- `ADGUARDHOME_PASSWORD_HASH=` - хешированный пароль, берется из файла AdGuardHome.yaml после первого запуска с использованием `ADGUARDHOME_PASSWORD`. Знак доллара `$` в хеше должен быть экранирован вторым знаком доллара: `$$`

### CoreDNS:
- Нет

### Filebrowser:
- `FILEBROWSER_USERNAME=admin`
- `FILEBROWSER_PASSWORD=antizapret-browser` — для новых пользователей нужен пароль не короче 12 символов, отсутствующий в списке распространённых. Пароли существующих пользователей сохраняются; явно заданное значение `password` нужно заменить перед пересозданием контейнера.

### Https:
- `PROXY_DOMAIN=` - необязательный общий домен HTTPS-сервисов и ocserv. Если значение пустое, при запуске определяется публичный IPv4 сервера.
- `PROXY_EMAIL=` - необязательный email учётной записи Let's Encrypt.
- `PROXY_IP=` - необязательное переопределение публичного IPv4 для окружений, где автоматическое определение недоступно.
- `PROXY_CERT_MODE=auto` - режим сертификата: `auto` сохраняет самоподписанный fallback и запрашивает сертификат через ACME; `selfsigned` отключает ACME-запросы.
- `PROXY_ACME_CA=https://acme-v02.api.letsencrypt.org/directory` - URL каталога ACME. Для тестирования выпуска сертификатов используйте staging-каталог Let's Encrypt.
- `PROXY_HTTPS_PORT=444` - HTTPS-порт Dashboard и пользовательских сайтов Caddy. Порт `443/tcp` зарезервирован для Layer 4-трафика ocserv.

### OpenConnect (ocserv)
- `ROUTES` - список VPN-контейнеров и их виртуальных адресов.
- `OC_DEFAULT_ADDRESS=10.1.164.x` - диапазон адресов клиентов; значение должно оканчиваться на `.x`.
- `OC_PORT=443` - внутренний TCP- и UDP-порт. Caddy передаёт на него все публичные соединения с `443/tcp`, UDP публикуется напрямую.
- `OC_USER=admin` - пользователь, создаваемый при первом запуске.
- `OC_USERPASS=password` - пароль пользователя, задаваемый при первом запуске.
- `OC_SECRET=kvn` - секрет маскировки ocserv.

### Openvpn
- `ROUTES`
- `OBFUSCATE_TYPE=1` - уровень кастомной обфускации протокола openvpn.
   - 0 - отключить. Обычный режим openvpn-клиента, поддерживается всеми клиентами.
   - 1 - легкая обфускация. Работает с роутерами microtic и старыми keenetic
   - 2 - сильная обфускация. Работает с большинством клиентов: официальный openvpn gui клиент, роутеры asus, новые роутеры keenetic, роутеры openwrt.
- `AZ_SUBNET=14.16.0.0/14` - подсеть для виртуальных заблокированных ip.

### Openvpn-ui
- `AZ_SUBNET=14.16.0.0` - базовый адрес виртуального маршрута `/14`, передаваемого клиентам; для UI указывается адрес без CIDR-суффикса.
- `OPENVPN_ADMIN_USERNAME=` - замените имя пользователя по умолчанию на свое
- `OPENVPN_ADMIN_PASSWORD=` - замените пароль по умолчанию на свой
- `OPENVPN_EXTERNAL_IP` - внешний ip вашего сервера, по умолчанию определяется автоматически
- `OPENVPN_DNS=14.16.0.1` - DNS-адрес для клиентов. Должен быть в `AZ_SUBNET`
- `OPENVPN_LOCAL_IP_RANGE=10.1.165.0` - подсеть для ovpn-клиентов. Подсеть можно увидеть в журнале adguard или в панели ovpn-ui

### Wireguard/Wireguard Amnezia
- `ROUTES`
- `WIREGUARD_PASSWORD=` - пароль для админ-панели (используется только во время первичной настройки, пароль можно изменить через веб-интерфейс позже)
- `WIREGUARD_USERNAME=admin` - имя пользователя для админ-панели (используется только во время первичной настройки)
- `AZ_SUBNET=14.16.0.0/14` - подсеть для виртуальных заблокированных ip.
- `WG_DEFAULT_DNS=14.16.0.1` - DNS-адрес для клиентов. Должен быть в `AZ_SUBNET`
- `WG_PERSISTENT_KEEPALIVE=25`
- `PORT=51821` - порт админ-панели
- `INSECURE=true` - разрешить доступ к админ-панели по HTTP
- `DISABLE_IPV6=true` - отключить поддержку IPv6
- `WG_PORT=51820` - порт сервера wireguard
- `MTU=1280` - MTU по умолчанию для интерфейса WireGuard и новых клиентов
- `EXPERIMENTAL_AWG=true` - включить поддержку AmneziaWG (только wireguard-amnezia)
- `OVERRIDE_AUTO_AWG=awg`- переменная окружения для принудительного типа туннеля: `awg` для всегда AmneziaWG, `wg` для всегда стандартного WireGuard; по умолчанию не задано и используется автоматическое определение, полезно для переопределения автовыбора и фиксации режима.
- `BGP_ENABLE=false` - запустить bird BGP сервер. Сервер будет передавать маршруты клиентам (некоторым роутерам). Клиенты будут получать обновления маршрутов без обновления конфига wg/awg.

### SOCKS5 прокси (устарело, используйте proxy ниже)
- `SOCKS_USERNAME` - прежнее имя переменной `PROXY_LOGIN` для совместимого сервиса `socks`.
- `SOCKS_PASSWORD` - прежнее имя переменной `PROXY_PASSWORD` для совместимого сервиса `socks`.

### Proxy (http + socks5)
- `PROXY_LOGIN` - имя пользователя для HTTP- и SOCKS5-аутентификации.
- `PROXY_PASSWORD` - пароль для HTTP- и SOCKS5-аутентификации. Если логин или пароль пустой, аутентификация отключена.
- `PROXY_PORT=8180` - HTTP порт для прослушивания
- `SOCKS_PORT=8118` - SOCKS5 порт для прослушивания
- `EXTRA_ACCOUNTS` - Дополнительные пары логин:пароль. Пример: `login:password;login2:password2`
- `EXTRA_CONFIG` - Сырые строки конфигурации 3proxy, внедряемые перед директивами proxy/socks (по умолчанию пусто)

## Состояние контейнеров

В каждом контейнере под управлением Docktinel работает свой демон. Он выполняет зарегистрированные проверки при запуске и в работе, планирует фоновые задания и следит за вспомогательными процессами. Команды запускаются дочерними процессами демона, а результаты он записывает в локальный файл состояния.

- **Статус Docker.** Docker отдельно запускает `docktinel healthcheck`. Команда читает файл состояния и проверяет, что демон жив и продолжает его обновлять. Актуальный статус `degraded` проходит проверку. Три учтённые ошибки подряд дают `unhealthy`. Если демон завершился, перестал обновлять состояние или критическая задача не уложилась в срок, команда может остановить приложение. [Документация Docker healthcheck](https://docs.docker.com/reference/dockerfile/#healthcheck)
- **Перезапуск.** Docktinel останавливает приложение, если обязательная задача запуска не уложилась в срок или проверка достигла порога ошибок. Compose перезапускает контейнер после выхода приложения по политике `restart: unless-stopped`. Swarm также может заменить задачу со статусом `unhealthy`. Сгенерированная проектом политика задаёт неограниченное число попыток с задержкой 1 с. Явно заданная политика `deploy.restart_policy` имеет приоритет. [Замена задач в Swarm](https://docs.docker.com/engine/swarm/how-swarm-mode-works/services/)
- **Фоновые задачи.** Docktinel перезапускает вспомогательные процессы после их выхода. Сбой периодической задачи даёт `degraded` и повтор с увеличением задержки.
- **Обновление маршрутов.** В сервисах с `routes` процесс запускается вместе с контейнером, постоянно работает в фоне и по умолчанию обновляет маршруты каждые 10 с. Если процесс не запустился или завершился, Docktinel повторяет его запуск, а контейнер продолжает работать.

### Проверки и задачи по сервисам

| Сервис | Проверки и сроки при запуске | Проверки в работе и причины перезапуска | Фоновые процессы и задачи |
| --- | --- | --- | --- |
| `az-local`, `az-world` | <ul><li>До 8 мин на появление маркера инициализации dnsmap.</li></ul> | <ul><li>Раз в минуту `nslookup` ждёт от локального dnsmap ответ `127.0.0.1` на запрос `healthcheck.invalid.`.</li><li>Если WARP включён, его подключение тоже проверяется раз в минуту.</li><li>Три ошибки подряд в любой из проверок вызывают перезапуск.</li><li>Выход dnsmap также завершает основной процесс.</li></ul> | <ul><li>`routes`</li><li>API</li><li>iperf3</li><li>dnsmap, запускаемый скриптом приложения.</li><li>`warp-svc`, если включён WARP.</li><li>zapret2, если он включён.</li><li>Проверка изменений конфигурации и списков каждые 30 с.</li><li>Запуск `doall` каждые 6 ч с первой попыткой через 6 ч.</li></ul> |
| AdGuard | <ul><li>До 60 с на DNS-регистрацию зависимостей, затем запуск с доступными адресами.</li><li>До 5 мин на инициализацию.</li><li>До 5 мин на проверку локального TCP-порта 53 в рамках общего лимита.</li></ul> | <ul><li>Проверка локального TCP-порта 53 раз в минуту.</li><li>Три ошибки подключения подряд вызывают перезапуск. Недоступность основных и резервных DNS-серверов сама по себе не влияет на эту проверку.</li></ul> | <ul><li>`routes`.</li><li>Фоновое обслуживание каждые 10 с.<ul><li>Сверка адресов клиентов.</li><li>Переинициализация DNS при изменении зависимостей.</li><li>Обновление фильтров при изменении их конфигурации.</li></ul></li></ul> |
| CoreDNS | <ul><li>До 1 мин на формирование Corefile из доступных адресов.</li><li>До 30 с на проверку локального HTTP `/health` на порту 8080.</li></ul> | <ul><li>Проверка `/health` каждые 5 с.</li><li>Три ошибки подряд вызывают перезапуск.</li><li>CoreDNS проверяет сбойные upstream-серверы каждую секунду.</li><li>После восстановления связи серверы автоматически получают прежний приоритет.</li></ul> | <ul><li>Поиск адресов upstream-серверов каждые 5 с.</li><li>Если все адреса недоступны, сохраняется прежний Corefile.</li><li>При изменении файла CoreDNS перечитывает его.</li></ul> |
| HTTPS | <ul><li>До 2 мин на настройку Caddy.</li><li>До 30 с на проверку локального HTTP `/healthz` на порту 2018.</li></ul> | <ul><li>Проверка `/healthz` каждые 5 с.</li><li>Три ошибки подряд вызывают перезапуск.</li></ul> | <ul><li>Синхронизация сертификата ocserv каждые 10 с.</li><li>При необходимости используется резервный сертификат.</li><li>При ошибке перезагрузки конфигурации Caddy попытка повторяется.</li></ul> |
| WireGuard и AmneziaWG | <ul><li>До 8 мин на появление маркера инициализации.</li><li>После первичной настройки базы запрашивается перезапуск, чтобы загрузить настройки.</li></ul> | <ul><li>Проверка контрольной суммы списков IP каждые 10 с.</li><li>Одна ошибка вызывает перезапуск для применения маршрутов.</li></ul> | <ul><li>`routes --vpn`.</li><li>Docktinel следит за BIRD при `BGP_ENABLE=true`.</li></ul> |
| OpenVPN | <ul><li>До 8 мин на появление маркера инициализации.</li></ul> | <ul><li>Проверка контрольной суммы списка блокируемых подсетей каждые 10 с.</li><li>Одна ошибка вызывает перезапуск для применения маршрутов.</li><li>Обновление CRL также запрашивает перезапуск.</li></ul> | <ul><li>`routes --vpn`</li><li>Процесс чтения журнала OpenVPN.</li><li>Ротация журналов каждые 24 ч.</li><li>Проверка необходимости обновить CRL каждые 24 ч.</li></ul> |
| OpenConnect (`ocserv`) | <ul><li>Ожидание общего сертификата HTTPS, по умолчанию до 180 с.</li><li>До 8 мин на появление маркера инициализации.</li></ul> | <ul><li>Проверка контрольной суммы списков IP каждые 10 с.</li><li>Проверка активного сертификата и имени или IP сервера каждые 10 с.</li><li>Три ошибки подряд вызывают перезапуск, в том числе при изменении или недоступности сертификата.</li></ul> | <ul><li>`routes --vpn`.</li></ul> |
| OpenVPN UI | <ul><li>До 2 мин на настройку SQLite и интерфейса.</li><li>До 30 с на проверку локальной страницы входа.</li></ul> | <ul><li>Проверка страницы входа каждые 5 с.</li><li>Три ошибки подряд вызывают перезапуск.</li></ul> | — |
| HTTP/SOCKS-прокси (`proxy-local`, `proxy-world`) | <ul><li>До 30 с на проверку локального порта HTTP-прокси.</li><li>Проверка локального порта SOCKS в тот же срок.</li></ul> | <ul><li>Проверка порта HTTP-прокси каждые 5 с.</li><li>Проверка порта SOCKS в том же цикле.</li><li>Три ошибки подряд вызывают перезапуск.</li></ul> | <ul><li>`routes --vpn`.</li></ul> |
| Dashboard | <ul><li>До 30 с на генерацию конфигурации и настройку аутентификации.</li><li>До 30 с на проверку локального HTTP-доступа к `/config.json` с учётными данными.</li></ul> | <ul><li>Проверка `/config.json` каждые 5 с.</li><li>Три ошибки подряд вызывают перезапуск.</li></ul> | — |
| File Browser | <ul><li>До 30 с на проверку локального HTTP `/health` на порту 80.</li></ul> | <ul><li>Проверка `/health` каждые 5 с.</li><li>Три ошибки подряд вызывают перезапуск.</li></ul> | — |
| Firewall | <ul><li>До 3 мин на восстановление последних рабочих списков IPv4 и IPv6 из локального тома `firewall-lists` или их загрузку.</li><li>До 30 с на проверку активных ipset и правил.</li></ul> | <ul><li>Проверка заголовков ipset каждые 5 с.</li><li>Проверка обязательных правил IPv4/IPv6 в том же цикле. При сбое оба набора восстанавливаются из последних рабочих списков.</li><li>Три неудачные проверки подряд вызывают перезапуск.</li></ul> | <ul><li>Обновление обоих списков с интервалом `INTERVAL` (по умолчанию `3h`, простое число означает секунды).</li><li>Сохранение пары после успешного применения обоих списков.</li><li>При сбое обновления рабочие правила сохраняются.</li><li>Правила удаляются при остановке контейнера, который применил их последним.</li></ul> |
| Cloak | <ul><li>Запуск `ck-server` под Docker init.</li></ul> | <ul><li>При выходе сервера действует политика перезапуска Docker.</li><li>Для Cloak проверки Docker и Docktinel отсутствуют.</li></ul> | — |

Задачи Docktinel можно посмотреть командой `docker exec CONTAINER docktinel status`, а результаты проверок Docker — командой `docker inspect --format '{{json .State.Health}}' CONTAINER`.

## DNS

Проверки DNS и причины перезапуска перечислены в разделе [Состояние контейнеров](#состояние-контейнеров). Запуск и работа VPN-контейнеров не зависят от доступности AdGuard. Восстановление DNS обеспечивают резервные серверы AdGuard, переинициализация DNS-кэшей при изменении зависимостей и переключение upstream-серверов CoreDNS. Остановка сервера WireGuard не отключает клиентов и не возвращает им обычную интернет-маршрутизацию.

### Upstream DNS для Adguard

В штатной конфигурации внешние upstream используют DoH напрямую по IP: Cloudflare `https://1.1.1.1/dns-query`, Google `https://8.8.8.8/dns-query`, Quad9 ECS `https://9.9.9.11/dns-query` и Яндекс Базовый `https://77.88.8.8/dns-query`. Сохранённые адреса провайдеров автоматически не переписываются; в региональных правилах остаётся также MSK-IX `62.76.76.62`.

Таймаут upstream в AdGuard составляет 5 секунд. При пустом `fallback_dns` entrypoint добавляет резервные DoH-серверы `https://1.1.1.1/dns-query` и `https://8.8.8.8/dns-query`; заданные пользователем fallback-серверы сохраняются. Имена `*.antizapret` направляются в Docker DNS `127.0.0.11` также в резервной конфигурации. Резервный ответ содержит реальные IP и не восстанавливает недоступный узел выхода или уже закэшированные синтетические адреса.

Перед запуском AdGuard ожидает регистрацию `az-local`, CoreDNS и, при включённом `AZ_WORLD_ENABLED=1`, `az-world` в DNS не более 60 секунд. После истечения этого времени запуск продолжается; фоновая задача Docktinel обнаруживает адреса восстановившихся сервисов. Ожидание регистрации не проверяет готовность их DNS- и HTTP-серверов.

При исчезновении, восстановлении или смене IP этих зависимостей фоновая задача Docktinel переинициализирует DNS через `/control/dns_config` перед проверкой обновлений фильтров. Это пересоздаёт также внутренний DNS-кэш HTTP-загрузчика, который не очищается обычным `/control/cache_clear`. Новый снимок адресов сохраняется после успешной переинициализации; при ошибке попытка повторяется. Смена адресов сама по себе не запускает обновление фильтров и не меняет MD5 их конфигурации.
AdGuard направляет обычные клиентские запросы через CoreDNS, кроме доменов с отдельно настроенным upstream. Прямой доступ Steam/Rockstar в штатной конфигурации теперь обеспечивают фильтры исключений вместо отдельного upstream. Клиенты `az-local`, `az-world`, `coredns` и `az-resolver` по умолчанию используют Cloudflare, Google и Quad9, с дополнительными upstream для отдельных доменов. `az-resolver` используется для прямого разрешения перед проверкой ASN. Сохранённые настройки клиентов остаются прежними; при добавлении отсутствующего `az-resolver` в старую конфигурацию entrypoint копирует upstream клиента `az-local`. Сгенерированная конфигурация хранится в `./config/adguard/conf/AdGuardHome.yaml`; её можно изменить через интерфейс AdGuard Home.

Сторонний резолвер `xbox-dns.ru` можно настроить вручную как доменный upstream, если Gemini неправильно определяет страну по IP-адресу exit-сервера и не работает из-за географических ограничений. Например:

```text
[/gemini.google.com/generativelanguage.googleapis.com/ai.google.dev/aistudio.google.com/]https://xbox-dns.ru/dns-query
```

Этот резолвер может возвращать адреса прокси вместо исходных адресов сервиса. Эти прокси не поддерживают QUIC и перенаправление UDP. Поэтому приложения, которым требуется HTTP/3/QUIC и которые не умеют надёжно переключаться на TCP, могут не подключаться. По этой причине `xbox-dns.ru` не включён в конфигурацию по умолчанию.

### CDN + ECS
Некоторые домены могут разрешаться по-разному в зависимости от подсети (geoip) клиента. В этом случае использование DNS, расположенного на удаленном сервере, сломает некоторые сервисы.
ECS позволяет предоставить IP клиента в DNS-запросах к upstream-серверу и получить корректные результаты.
По умолчанию ECS отключён. Entrypoint AdGuard не включает его автоматически ни в режиме Docker Compose, ни в режиме Docker Swarm.

Чтобы включить ECS, откройте настройки DNS AdGuard Home по адресу `http://your-server-ip:3000/#dns`, включите EDNS Client Subnet и замените предзаполненный пример `77.88.8.8` на адрес, подходящий для вашего региона.

## OpenConnect (ocserv)

Сервис `ocserv` совместим с клиентами OpenConnect и Cisco AnyConnect. Он использует подсеть `10.1.164.0/24` и принимает TCP- и UDP-соединения на порту `443`. Caddy передаёт в ocserv все публичные соединения с `443/tcp` по внутренней Docker-сети с PROXY protocol v2, а Docker напрямую публикует UDP-канал контейнера ocserv. Dashboard доступен отдельно на `444/tcp`; разделение трафика на порту 443 по ALPN не выполняется.

В полном примере `docker-compose.override.sample.yml` сервис уже включён. Для существующей установки добавьте его в `docker-compose.override.yml` и задайте пользователя и надёжный пароль до первого запуска:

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

Без дополнительных настроек сервис `https` определяет публичный IPv4 сервера и создаёт постоянный резервный самоподписанный сертификат. Caddy обслуживает им соединения на порту 444, независимо запрашивает публичный сертификат Let's Encrypt с SAN типа `IP Address`, а затем переключается на managed-сертификат без остановки сервисов. Поскольку порт 443 зарезервирован для ocserv, проверка ACME выполняется методом HTTP-01 через порт 80. Сертификаты на IP используют обязательный профиль `shortlived`, действуют 160 часов и обновляются автоматически. Неудачные ACME-попытки повторяются, а сервисы в это время остаются доступны с резервным сертификатом. Для локальной установки без публичного IP задайте `PROXY_CERT_MODE=selfsigned`, чтобы отключить ACME-запросы. Чтобы использовать один домен для HTTPS-сервисов и ocserv, задайте `PROXY_DOMAIN` сервису `https`.

Разрешите входящие `443/tcp` и `443/udp`, затем запустите сервис:

```shell
docker compose up -d ocserv
```

### Управление пользователями

`OC_USER` и `OC_USERPASS` создают начального пользователя, только если файла `./config/ocserv/ocpasswd` ещё нет. Чтобы добавить пользователя или сменить пароль существующего пользователя, выполните команду и дважды введите новый пароль:

```shell
docker compose exec ocserv \
  ocpasswd -g az -c /etc/ocserv/ocpasswd username
```

Удаление, блокировка и разблокировка пользователя:

```shell
docker compose exec ocserv ocpasswd -d -c /etc/ocserv/ocpasswd username
docker compose exec ocserv ocpasswd -l -c /etc/ocserv/ocpasswd username
docker compose exec ocserv ocpasswd -u -c /etc/ocserv/ocpasswd username
```

Проверка состояния сервера и подключённых пользователей:

```shell
docker compose exec ocserv occtl show status
docker compose exec ocserv occtl show users
```

База паролей сохраняется в `./config/ocserv/ocpasswd`.

`./config/ocserv/ocserv.tmpl` и `./config/ocserv/az.tmpl` — постоянные редактируемые шаблоны, которые создаются только при отсутствии. При каждом запуске ENV-плейсхолдеры подставляются в `/run/ocserv/ocserv.conf` и `/run/ocserv/config-per-group/az`, после чего в сгенерированный `az` добавляются актуальные IP-маршруты. Редактировать нужно `.tmpl`-файлы, а не runtime-файлы; для применения изменений перезапустите контейнер. Шаблоны с уже подставленными значениями продолжат работать; ENV меняет параметр, только если в шаблоне оставлен соответствующий плейсхолдер.

### Настройка клиента

Адрес сервера имеет следующий формат:

```text
https://SERVER/?SECRET
```

Если настроен `PROXY_DOMAIN`, используйте его вместо `SERVER`; иначе укажите публичный IP сервера. `SECRET` — значение `OC_SECRET`, по умолчанию `kvn`. Строка запроса обязательна из-за режима маскировки ocserv.

Для OpenConnect укажите протокол AnyConnect и созданного выше пользователя:

```shell
sudo openconnect --protocol=anyconnect --user username \
  'https://SERVER/?kvn'
```

В графическом клиенте OpenConnect выберите протокол Cisco AnyConnect и укажите тот же полный URL. В Cisco Secure Client/AnyConnect введите `SERVER/?kvn` в поле подключения, подключитесь и укажите имя пользователя и пароль. Порт 443 выделен ocserv независимо от ALPN; Dashboard открывается по адресу `https://SERVER:444`.

При использовании публичного ACME-сертификата дополнительная настройка сертификатов не нужна. Если активен резервный самоподписанный сертификат, перед подтверждением предупреждения проверьте активный сертификат:

```shell
openssl x509 -in ./config/https/data/ocserv/certificate.crt \
  -noout -subject -issuer -fingerprint -sha256
```

OpenConnect позволяет закрепить fingerprint из предупреждения параметром `--servercert`. После переключения Caddy с fallback на managed-сертификат pin изменится.

Сервис `https` хранит резервный, активный сертификат и выбранный identity в `./config/https/data/ocserv`; оригинал публичного сертификата остаётся в управляемом хранилище Caddy. Caddy копирует действующий управляемый сертификат в активный путь, а до его появления использует самоподписанный fallback. Если managed-сертификат истёк или исчез до успешного продления, Caddy возвращается на fallback и автоматически активирует managed-сертификат, когда тот снова появляется. ocserv читает тот же активный сертификат, а проверка Docktinel перезапускает контейнер после продления, замены сертификата или изменения identity. Резервный сертификат сохраняется между перезапусками и генерируется заново только при изменении identity или приближении срока окончания. Если IP сервера изменился, перезапустите сервис `https`, чтобы он определил новый адрес.

Подключение напрямую по IP поддерживается [OpenConnect](https://www.infradead.org/openconnect/manual.html) и [Cisco Secure Client](https://www.cisco.com/c/en/us/td/docs/security/vpn_client/anyconnect/Cisco-Secure-Client-5/admin/guide/b-cisco-secure-client-admin-guide-5-1/configure_vpn.html). Публичный сертификат на IP не требует ручной установки доверия или закрепления сертификата, необходимых при использовании самоподписанного сертификата.

## OpenVPN
### Создание клиентских сертификатов:
https://github.com/d3vilh/openvpn-ui?tab=readme-ov-file#generating-ovpn-client-profiles
1) перейдите на `http://%your_ip%:8080/certificates`
2) нажмите "create certificate"
3) введите уникальное имя. Оставьте остальные поля пустыми
4) нажмите create
5) нажмите на имя сертификата в списке, чтобы скачать файл ovpn.

### Включение OpenVPN Data Channel Offload (DCO)
[OpenVPN Data Channel Offload (DCO)](https://openvpn.net/as-docs/openvpn-dco/) обеспечивает повышение производительности за счет перемещения обработки канала данных в пространство ядра, где она может обрабатываться более эффективно и с многопоточностью.
**tl;dr** увеличивает скорость и снижает нагрузку на процессор сервера.

Расширения ядра можно установить только на <u>хостовую машину</u>, а не в контейнер.

#### Ubuntu 26.04/24.04/22.04/20.04
Ubuntu 26.04 уже имеет модуль OpenVPN DCO в штатном ядре. Установка `ovpn-dkms` из репозитория OpenVPN для 26.04 опциональна и нужна только для получения более новой версии модуля.

```bash
sudo rm -f /etc/apt/sources.list.d/openvpn.list
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://swupdate.openvpn.net/repos/repo-public.gpg | sudo tee /etc/apt/keyrings/openvpn-repo-public.asc > /dev/null
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/openvpn-repo-public.asc] https://build.openvpn.net/debian/openvpn/release/2.7 $(lsb_release -sc) main" | sudo tee /etc/apt/sources.list.d/openvpn-aptrepo.list > /dev/null
sudo apt update
sudo apt install -y ovpn-dkms
```

### Поддержка устаревших клиентов
Если ваши клиенты не поддерживают шифры GCM, вы можете использовать устаревшие шифры CBC.
DCO несовместим с устаревшими шифрами и будет отключен. Это также увеличит нагрузку на процессор.

## Amnezia Wireguard

### Включение расширения ядра Amnezia Wireguard

https://github.com/amnezia-vpn/amneziawg-linux-kernel-module?tab=readme-ov-file#ubuntu

Образ WireGuard основан на стабильном `wg-easy` 15.5.0 с инструментами AmneziaWG 3.1. На хост установите только соответствующий DKMS-модуль ядра; `awg` и `awg-quick` уже включены в образ контейнера.

#### Ubuntu 26.04/24.04

```bash
sudo add-apt-repository ppa:amnezia/ppa
sudo apt update
sudo apt install -y linux-headers-$(uname -r) amneziawg-dkms
```

#### Ubuntu 22.04/20.04

1. Отредактируйте `/etc/apt/sources.list` и раскомментируйте `deb-src http://archive.ubuntu.com/ubuntu ... main restricted`.
2. Выполните:

```bash
sudo apt update
sudo apt install -y software-properties-common python3-launchpadlib gnupg2 linux-headers-$(uname -r)
sudo apt-get source linux-image-$(uname -r)
sudo add-apt-repository ppa:amnezia/ppa
sudo apt update
sudo apt install -y amneziawg-dkms
```

После установки или обновления модуля перезагрузите хост: перезапуска одного контейнера недостаточно для замены загруженного модуля. Затем убедитесь, что `dkms status` показывает AmneziaWG со статусом `installed` для запущенного ядра, а команда `lsmod | grep amneziawg` находит загруженный модуль.

### Параметры AmneziaWG

Описание параметров можно найти в [документации AmneziaWG](https://docs.amnezia.org/documentation/amnezia-wg) и на странице модуля ядра.

Для генерации уникальных параметров AmneziaWG используйте [генератор конфигурации AmneziaWG](https://architect.vai-rice.space/).

Параметры `Jc`, `Jmin`, `Jmax` и `I1`-`I5` можно настроить через переменные окружения. Для `JC`, `JMIN` и `JMAX` есть значения по умолчанию; допустимые значения `I1`-`I5` смотрите в документации AmneziaWG.

- Если параметр `I1`-`I5` **не задан**, он не будет включен в конфигурацию.
- Если **все специфичные для AmneziaWG параметры отсутствуют**, AmneziaWG полностью совместим со стандартным WireGuard.

Поддерживаемые переменные окружения:

- `JC=3`
- `JMIN=20`
- `JMAX=100`
- `I1=...`
- `I2=...`
- `I3=...`
- `I4=...`
- `I5=...`

#### Таблица совместимости параметров

| Параметр | Может отличаться на сервере и клиенте | Настраивается на сервере | Настраивается на клиенте |
|-----------|-------------------------------------|----------------------|----------------------|
| Jc        | ✅ Да                               | ✅ Да                | ✅ Да                |
| Jmin      | ✅ Да                               | ✅ Да                | ✅ Да                |
| Jmax      | ✅ Да                               | ✅ Да                | ✅ Да                |
| S1–S4     | ❌ Нет, должны совпадать            | ✅ Да                | ❌ Нет (копируется с сервера) |
| H1–H4     | ❌ Нет, должны совпадать            | ✅ Да                | ❌ Нет (копируется с сервера) |
| I1–I5     | ✅ Да                               | ✅ Да                | ✅ Да                |

#### Примечания

- Параметры Jc, Jmin, Jmax, I1–I5 могут быть настроены независимо на сервере и клиенте, если это необходимо.
- Параметры S1–S4 и H1–H4 **должны совпадать** между сервером и клиентом; клиент копирует их автоматически с сервера.
- Используйте I1–I5 только если вам нужна расширенная настройка. В остальных случаях достаточно стандартных автоматических значений.

### Размер блока Amnezia Wireguard
Amnezia добавляет случайные пакеты для изменения сигнатуры протокола wireguard и обхода DPI.
По умолчанию мы используем `JMIN=20; JMAX=100` для размера "мусорного" пакета в байтах.

Большие "мусорные" пакеты могут помочь обойти DPI, но некоторые файрволы могут блокировать их как DDOS-атаку.
Используйте переменные окружения, чтобы изменить их размер, если у вас проблемы с подключением amnezia:

```
JC=3
JMIN=20
JMAX=100
```
или
```
JC=2
JMIN=10
JMAX=20
```
Пример части docker-compose.override.yml с JC, JMIN и JMAX:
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
Настройки/переменные окружения сохраняются в папке ./config/wireguard_amnezia/. Чтобы обновить их, удалите папку и запустите контейнер снова.
Это также удалит всех существующих клиентов/сертификаты.
```shell
docker compose down && rm -rf ./config/wireguard_amnezia/ && docker compose up -d
```


## Дополнительная информация
- [Руководство по настройке OpenWrt](./docs/guide_OpenWrt.md) - как настроить роутер OpenWrt с этим решением, чтобы локальные клиенты работали нормально.
- [Руководство по настройке Keenetic](./docs/guide_Keenetic_RU.md) - инструкции по настройке сервера и подключению к нему роутеров Keenetic

## Тест скорости с iperf3
iperf3 сервер включен в контейнер antizapret-vpn.
1. Подключитесь к VPN
2. Используйте iperf3 клиент на вашем телефоне или компьютере, чтобы проверить скорость загрузки/отгрузки.
    Пример с 10 потоками на 10 секунд и отчетом результата каждую секунду:
    ```shell
    # локальный узел
    iperf3 -c az-local.antizapret -i1 -t10 -P10
    iperf3 -c az-local.antizapret -i1 -t10 -P10 -R

   # мировой узел
    iperf3 -c az-world.antizapret -i1 -t10 -P10
    iperf3 -c az-world.antizapret -i1 -t10 -P10 -R
    ```

## Селективный IPv6 Egress / Tundra-NAT64

IPv6-выход через Tundra-NAT64 заменяет устаревший TCP/UDP-ретранслятор (`ipv6_translator.py`) на пакетный SIIT-транслятор. dnsmap теперь выступает в роли сервера внешнего адресного перевода; Tundra подключается к Unix-сокету dnsmap для разрешения пар SIIT на каждый переданный пакет.

**По умолчанию выключено (opt-in)**: IPv6-выход через Tundra-NAT64 отключен, если `TUNDRA_SOCKET` не задан или пуст. Чтобы включить, установите `TUNDRA_SOCKET=/run/tundra/tundra.sock`. Когда `TUNDRA_SOCKET` пуст, dnsmap работает только с IPv4.

Ключевые возможности:

- **Селективный IPv6 Egress**: настройка на каждый узел выхода. `az-local` использует `14.16.0.0/15`, `az-world` — `14.18.0.0/15`. Виртуальные адреса отображаются через Tundra на реальные IPv6-адреса.
- **Строгая матрица выбора IPv4/IPv6**:
  - Только `AAAA` → IPv6 через Tundra (без проверки AdGuard)
  - `A` и `AAAA` + проверка `az-ipv6-*` разрешена → IPv6 через Tundra
  - `A` и `AAAA` + проверка возвращает `REFUSED` → существующая схема IPv4
  - Только `A` → существующая схема IPv4 (без проверки)
- **Общий пул IPv4 с привязками SIIT**: виртуальные адреса IPv4 (`14.16.x.x` / `14.18.x.x`) выделяются из общего пула с привязками SIIT, хранящимися как комментарии `iptables` (`dnsmap:siit:v1:<ipv6>`). Маршруты `/32` устанавливаются на TUN-интерфейс Tundra.
- **Корректный перевод 4TO6/6TO4 MAIN и ICMP_ERROR**: направление внутреннего пакета инвертировано для сообщений ICMP-ошибок. Fallback на `14.16.0.254` (TUNDRA_ROUTER_IPV4) с `cache_lifetime = 0` для неизвестных IPv6-источников (поддержка PMTUD).
- **Фильтрация HTTPS/SVCB (QTYPE 64)**: удаление `ipv4hint` (ключ 4) и `ipv6hint` (ключ 6) SvcParamKey, чтобы клиенты никогда не получали реальные IPv4/IPv6-адреса. Записи с обязательным (ключ 0), требующим адресных подсказок, или с некорректной длиной обязательного, отбрасываются полностью.
- **Обработка AAAA-only доменов**: если AdGuard возвращает `REFUSED`, а `az-resolver` возвращает `NOERROR` без записей `A`, но с записями `AAAA`, домен направляется через Tundra, если домен авторизован через `az-ipv6-*`. Если Tundra недоступна или домен не авторизован, возвращается `REFUSED`, чтобы CoreDNS мог попробовать следующий upstream.
- **Интеграция с Docktinel**: Tundra-NAT64 запускается после того, как init.sh создаёт конфиг, TUN-интерфейс, маршруты и маркер `/run/tundra/ready`. Tundra-NAT64 регистрируется только при непустом `TUNDRA_SOCKET` и паркуется при появлении `/run/tundra/disabled`.
- **Docker Compose / Swarm**: `docker-compose.yml` / `compose.swarm.yml` с настройкой IPv6-сети, NAT66 MASQUERADE и тегами `!reset` / `!override` (требуется Compose v2.24.4+).
  - **Ограничения Swarm**: Compose-режим работает из коробки (сеть `ipv6-egress` создается автоматически). В Swarm `docker stack deploy` не может автоматически создать dual-stack `docker_gwbridge` — администратор должен заранее вручную пересоздать `docker_gwbridge` с включённым IPv6 и обеспечить доступ к `/dev/net/tun` на хосте; без этого `init.sh` не найдёт IPv6 default route и безопасно отключит Tundra (fallback на IPv4-only). `docker stack deploy` также не поддерживает `devices:` для `/dev/net/tun` **и не поддерживает `extends:`** — используйте `compose2swarm` для конвертации `compose.swarm.yml` перед развёртыванием:
  ```bash
  docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:7 compose2swarm | docker stack deploy --prune -c - antizapret
  ```
  Обеспечьте доступ к `/dev/net/tun` для задач Swarm через bind-mount хоста или правило device cgroup, так как `compose2swarm` удаляет `devices:`.
  - **Подготовка узла Swarm**: На каждом узле Swarm с `az-local`/`az-world` выполните:
    1. `./scripts/setup-swarm-ipv6-egress.sh [--stack <имя>] --check` — проверка готовности узла (IPv6 forwarding, `/dev/net/tun`, dual-stack `docker_gwbridge`).
    2. `./scripts/setup-swarm-ipv6-egress.sh [--stack <имя>] --apply` — включение IPv6 forwarding, обеспечение `/dev/net/tun`, создание/согласование dual-stack `docker_gwbridge`.
    3. `./scripts/diagnose-ipv6-egress.sh --swarm [--stack <имя>] --check-external` — диагностика работоспособности Tundra-NAT64 внутри задач Swarm.
    Установите переменную окружения `SWARM_STACK_NAME` (или передайте `--stack <имя>`), чтобы сопоставлять сервисы в именованном стеке (например, `antizapret_az-local`).
- **Диагностика**: `scripts/diagnose-ipv6-egress.sh` проверяет работоспособность Tundra-NAT64 (переменные окружения, процесс, сокет, TUN, привязки SIIT, маршруты, MASQUERADE, TCPMSS). Используйте `--swarm` для развёртываний в Swarm.
- **Конфигурация**: `tundra-nat64.conf.template` с 22 обязательными ключами; фиксированный коммит `ARG TUNDRA_COMMIT` для воспроизводимых сборок.

### Примечание про aaaa_disabled

В `AdGuardHome.yaml` `aaaa_disabled: false` применяется глобально для внутренних AAAA-запросов `az-resolver`. Однако `dnsmap` по-прежнему возвращает пустой `NOERROR` клиентам на запросы `AAAA` — реальные IPv6-адреса клиентам не раскрываются.

# Версия v7 / Миграция с v6

## Что нового в v7

- **Tundra-NAT64 заменяет `ipv6_translator.py`**: устаревший TCP/UDP-ретранслятор удалён. IPv6-выход теперь использует пакетный SIIT-транслятор через Tundra-NAT64, сохраняя TCP-опции, корректно работая с UDP, фрагментацией и PMTU.
- **IPv6-выход по умолчанию выключен (opt-in)**: IPv6-выход через Tundra-NAT64 отключён по умолчанию (`TUNDRA_SOCKET` пуст). Установите `TUNDRA_SOCKET=/run/tundra/tundra.sock`, чтобы включить.
- **Общий пул IPv4**: IPv4 и привязки SIIT используют общую цепочку `dnsmap` iptables. Привязки SIIT хранятся как комментарии (`dnsmap:siit:v1:<ipv6>`), маршруты `/32` устанавливаются на TUN-интерфейс Tundra.
- **Строгая матрица выбора IPv4/IPv6**: только `AAAA` → IPv6 через Tundra без проверки AdGuard; `A` и `AAAA` с авторизацией → IPv6 через Tundra; `A` и `AAAA` с `REFUSED`/ошибкой → схема IPv4; только `A` → схема IPv4.
- **Защита вытеснения VIP на основе conntrack**: VIP с активными записями conntrack не вытесняются. При недоступности conntrack — fail-closed.
- **Карантин/период охлаждения**: вытеснённые VIP удерживаются в карантине в течение `vip_cooldown_ttl` секунд перед повторным использованием.
- **Карта IPv6-выхода по доменам**: `IPV6_EGRESS_MAP` выбирает клиент AdGuard (`az-ipv6-local`, `az-ipv6-world`) или `direct` (только IPv4) для каждого домена.
- **Приоритет AAAA**: `AAAA_PRIORITY=1` маршрутизирует домены с A+AAAA через Tundra, используя адрес AAAA без авторизации AdGuard.
- **Новые скрипты**: `scripts/setup-swarm-ipv6-egress.sh` и `scripts/diagnose-ipv6-egress.sh` для подготовки узлов Swarm и диагностики.
- **Новый overlay Compose**: `services/antizapret/docker-compose.tundra.yml` добавляет устройство `/dev/net/tun` и sysctl IPv6 только при включённом Tundra.

## Критические изменения от v6

| Область | v6 | v7 |
|---------|----|----|
| IPv6-транслятор | `ipv6_translator.py` TCP/UDP-ретранслятор | Удалён; заменён на SIIT Tundra-NAT64 |
| IPv6-выход | Включён через сеть `ipv6-egress` в базовом compose | Opt-in через `TUNDRA_SOCKET` + overlay `docker-compose.tundra.yml` |
| `compose.swarm.yml` | `devices: /dev/net/tun` + `cap_add: NET_ADMIN` | `devices:` удалён (удаляется compose2swarm); `cap_add: [NET_ADMIN, MKNOD]` |
| `docker-compose.yml` | Сеть `ipv6-egress` подключена к `az-local` | Удалена из базового; используйте overlay `docker-compose.tundra.yml` |
| Окружение | Нет `AAAA_PRIORITY` / `IPV6_EGRESS_MAP` | Новые переменные `AAAA_PRIORITY` и `IPV6_EGRESS_MAP` |

## Миграция с v6 на v7

### 1. Переключение на v7

```bash
git fetch
git checkout v7
git pull --rebase
```

### 2. Обновление `docker-compose.override.yml`

Если вы ранее включали IPv6-выход через базовый `docker-compose.yml` (сеть `ipv6-egress` подключалась автоматически), теперь нужно явно подключить overlay Tundra:

```yaml
# docker-compose.override.yml (добавьте или обновите)
services:
  az-local:
    environment:
      - TUNDRA_SOCKET=/run/tundra/tundra.sock
      - TUNDRA_INTERFACE=tundra
```

И разверните с overlay Tundra:

```bash
docker compose -f docker-compose.yml -f services/antizapret/docker-compose.tundra.yml up -d
```

Или установите `COMPOSE_FILES=docker-compose.yml:services/antizapret/docker-compose.tundra.yml`.

### 3. Узлы Swarm

На каждом узле Swarm с `az-local`/`az-world` выполните:

```bash
./scripts/setup-swarm-ipv6-egress.sh --check
./scripts/setup-swarm-ipv6-egress.sh --apply
```

Это включает IPv6 forwarding, обеспечивает `/dev/net/tun` и создаёт/согласовывает dual-stack `docker_gwbridge`.

### 4. Проверка

```bash
./scripts/diagnose-ipv6-egress.sh --swarm --check-external
```

Все проверки должны пройти. Если появляется `/run/tundra/disabled`, IPv6-выход отключён и контейнер переходит на IPv4-only режим.

## Развёртывание IPv6-выхода с нуля

### Docker Compose (один сервер)

1. Клонируйте и переключитесь на v7:
   ```bash
   git clone https://github.com/xtrime-ru/antizapret-vpn-docker.git antizapret
   cd antizapret
   git checkout v7
   ```

2. Создайте `docker-compose.override.yml` с вашими сервисами и настройками Tundra:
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

3. Разверните с overlay Tundra:
   ```bash
   docker compose -f docker-compose.yml -f services/antizapret/docker-compose.tundra.yml up -d
   ```

4. Проверьте:
   ```bash
   ./scripts/diagnose-ipv6-egress.sh --check-external
   ```

### Docker Swarm (несколько узлов выхода)

1. Клонируйте и переключитесь на v7 на **обоих серверах**:
   ```bash
   git clone https://github.com/xtrime-ru/antizapret-vpn-docker.git antizapret
   cd antizapret
   git checkout v7
   ```

2. Подготовьте каждый узел Swarm (выполните на каждом узле, где будут работать `az-local`/`az-world`):
   ```bash
   ./scripts/setup-swarm-ipv6-egress.sh --apply
   ```

3. Инициализируйте Swarm на первичном узле:
   ```bash
   docker swarm init --advertise-addr <PRIMARY_IP>
   ```

4. Присоедините вторичный узел:
   ```bash
   docker swarm join --token <TOKEN> <MANAGER_IP>:<PORT>
   ```

5. Добавьте метки узлов:
   ```bash
   docker node update --label-add location=local az-local
   docker node update --label-add location=world az-world
   ```

6. Разверните стек:
   ```bash
   docker compose --env-file compose.swarm.env config | docker run --pull always --rm -i xtrime/antizapret-vpn:7 compose2swarm | docker stack deploy --prune -c - antizapret
   ```
   ```

7. Проверьте на каждом узле:
   ```bash
   ./scripts/setup-swarm-ipv6-egress.sh --check
   ./scripts/diagnose-ipv6-egress.sh --swarm --check-external
   ```

# Благодарности

- [ProstoVPN](https://antizapret.prostovpn.org) — оригинальный проект
- [AntiZapret VPN Container](https://bitbucket.org/anticensority/antizapret-vpn-container/src/master/) — исходный код LXD-контейнера
- [AntiZapret PAC Generator](https://bitbucket.org/anticensority/antizapret-pac-generator-light/src/master/) — генератор автоконфигурации прокси для обхода цензуры в Российской Федерации
- [WireGuard](https://www.wireguard.com/) — протокол VPN и инструменты
- [wg-easy](https://github.com/wg-easy/wg-easy) — контейнер и веб-интерфейс WireGuard
- [AmneziaWG](https://github.com/amnezia-vpn/amneziawg-linux-kernel-module) — модуль ядра
- [AmneziaWG tools](https://github.com/amnezia-vpn/amneziawg-tools) — инструменты командной строки
- [OpenVPN](https://github.com/OpenVPN/openvpn) — сервер VPN
- [d3vilh/openvpn-server](https://github.com/d3vilh/openvpn-server) — базовый образ OpenVPN
- [d3vilh/openvpn-ui](https://github.com/d3vilh/openvpn-ui) — интерфейс управления OpenVPN
- [ocserv](https://gitlab.com/openconnect/ocserv) — сервер OpenConnect
- [AdGuard Home](https://github.com/AdguardTeam/AdGuardHome) — DNS-резолвер и фильтрация
- [CoreDNS](https://github.com/coredns/coredns) — перенаправление DNS-запросов и переключение при сбоях
- [Cloudflare WARP](https://developers.cloudflare.com/cloudflare-one/team-and-resources/devices/cloudflare-one-client/download/#linux) — опциональный туннель для исходящего трафика
- [zapret2](https://github.com/bol-van/zapret2) — средства обхода DPI
- [ss-zapret2](https://github.com/vernette/ss-zapret2) — источник встроенных файлов zapret2
- [Cloak](https://github.com/cbeuw/Cloak) — опциональный транспорт прокси
- [Docktinel](https://github.com/xtrime-ru/docktinel) — проверки состояния контейнеров и управление процессами
- [File Browser](https://github.com/filebrowser/filebrowser) — веб-интерфейс для работы с файлами и их редактирования
- [lighttpd](https://github.com/lighttpd/lighttpd1.4) — веб-сервер панели управления
- [jitesoft/lighttpd](https://hub.docker.com/r/jitesoft/lighttpd) — базовый образ панели управления
- [Caddy](https://github.com/caddyserver/caddy) — обратный прокси HTTPS
- [caddy-l4](https://github.com/mholt/caddy-l4) — перенаправление TCP-трафика в ocserv
- [3proxy](https://github.com/3proxy/3proxy) — прокси HTTP и SOCKS5
- [3proxy-docker](https://github.com/tarampampam/3proxy-docker) — исходный образ 3proxy
- [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) — списки доменов для правил маршрутизации
- [MaxMind GeoLite2 ASN](https://dev.maxmind.com/geoip/geolite2-free-geolocation-data/) — база ASN, которая загружается в образ из P3TERX/GeoLite.mmdb
- [P3TERX/GeoLite.mmdb](https://github.com/P3TERX/GeoLite.mmdb) — источник файла базы GeoLite2 ASN
- [iperf3](https://github.com/esnet/iperf) — измерение пропускной способности сети
- [No Thought Is a Crime](https://github.com/net4people/bbs/issues/11) — анонс форума исследователей интернет-цензуры от его основателя
