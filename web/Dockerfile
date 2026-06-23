# Lab 10 — frontend Dockerfile. Author this file.
#
# TODO: use a multi-stage build to keep the final image small.
# TODO: stage 1 (named `builder`) installs dependencies and builds the
#       Next.js app.
# TODO: stage 2 (named `runner`) copies only the built artifacts and
#       the files needed at runtime from the builder stage.
# TODO: expose the Next.js port and start the production server.
#
# See lab-guide.md "Containerization" section for the constraints the
# autograder will check.
FROM node:20-alpine AS builder

WORKDIR /app

RUN apk add --no-cache libc6-compat

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL

RUN npm run build

FROM node:20-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production

COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
RUN mkdir -p ./public

EXPOSE 3000

CMD ["node", "server.js"]