# PPT Lobby WebSocket Gateway

This service provides a real-time, multi-browser lobby transport for the web client.

## Features

- WebSocket endpoint: `/ws`
- Health endpoint: `/health`
- Guest nickname login
- Live room list updates
- Create/join/leave rooms and optional room passwords
- Per-player ready state and host-authorized start broadcasts
- Room cleanup and host transfer when a player disconnects

## Run locally

```sh
cd gateway
npm install
npm test
npm start
```

The service listens on `0.0.0.0:8080` by default. Set `PPT_ALLOWED_ORIGIN` to the exact HTTPS origin of the deployed web client to restrict browser origins.

## Deploy

The included Dockerfile and Render blueprint can deploy the gateway as a separate long-running web service. The GitHub Pages website remains static and connects to this service over secure WebSockets (`wss://...`).

## Important scope

The gateway implements online login-by-nickname and synchronized lobby/room state only. It does not yet authenticate original PopTag accounts, speak the original encrypted TCP/UDP game protocol, or synchronize live gameplay movement. The current browser battle remains a local AI practice match. The in-memory room list resets when the gateway restarts.
