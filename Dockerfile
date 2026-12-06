# Image for fly.io (DuckDB backend, see README "DuckDB backend / fly.io")
# The data is part of the image: run `node export_parquet.js --out data` before building,
# the build fails if data/calendar.parquet or data/station.parquet is missing.
# not alpine: the prebuilt DuckDB binaries need glibc
FROM node:22-slim

ENV NODE_ENV=production \
    DB_BACKEND=duckdb \
    DATA_DIR=/app/data \
    PORT=8080

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force

COPY index.js ./
COPY lib ./lib
COPY config ./config
COPY public ./public
COPY data/calendar.parquet data/station.parquet ./data/

EXPOSE 8080
USER node
CMD ["node", "index.js"]
