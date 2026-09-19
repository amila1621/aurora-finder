# Aurora Finder frontend — local dev image (CRA dev server, not a production build)
FROM node:20-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 3000

# CRA dev server needs this in some Docker/Alpine setups to pick up file
# changes from a bind-mounted volume (inotify doesn't cross the VM boundary).
ENV CHOKIDAR_USEPOLLING=true
ENV WATCHPACK_POLLING=true

CMD ["npm", "start"]
