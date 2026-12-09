# The web app. It reads the API only. The API's address is read when the app is built (next.config.ts), so it is a build argument.
FROM node:22-bookworm-slim AS build
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
ARG SPECWRIGHT_API_URL=http://api:8000
ENV SPECWRIGHT_API_URL=$SPECWRIGHT_API_URL
RUN npm run build

FROM node:22-bookworm-slim
WORKDIR /web
ENV NODE_ENV=production
COPY --from=build /web ./
USER node
EXPOSE 3000
CMD ["npm", "run", "start", "--", "-H", "0.0.0.0", "-p", "3000"]
