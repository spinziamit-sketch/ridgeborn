FROM node:22-alpine
WORKDIR /app
COPY package.json ./
COPY server ./server
COPY web ./web
USER node
CMD ["node", "server/relay.mjs"]
