#!/usr/bin/env bash
watch_routes --vpn --default-route az-world
wait_initialized /dev/shm/.ocserv_started 8m
docktinel add check configuration --interval 10s --failures 3 -- /healthcheck.sh
