#!/bin/bash

set -e

DIR="$(cd "$(dirname "$0")" && pwd)"

# start docker
docker stop openerz-pg-test || true
# Docker Hub refuses pulls at times (e.g. "authentication required" on CI runners), use its mirror then
IMAGE=postgres:alpine
if ! docker image inspect $IMAGE > /dev/null 2>&1 && ! docker pull $IMAGE; then
    IMAGE=mirror.gcr.io/library/postgres:alpine
    docker pull $IMAGE
fi
docker run -d --rm --name openerz-pg-test -e POSTGRES_PASSWORD="test-pw" -e POSTGRES_DB="postgres-test" -p 5433:5432 $IMAGE

sleep 5

source $DIR/.env.test
psql $DATABASE_URL < $DIR/dump.sql
