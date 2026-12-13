import http from "node:http";
import { randomUUID } from "node:crypto";
import { WebSocketServer, WebSocket } from "ws";

const PORT = Number(process.env.PORT || 8080);
const HOST = process.env.HOST || "0.0.0.0";
const ALLOWED_ORIGIN = process.env.PPT_ALLOWED_ORIGIN || "";
const MAX_ROOMS = 300;
const MAX_USERS = 2000;
const rooms = new Map();
const clients = new Set();

function cleanText(value, max) {
  return String(value ?? "").replace(/[\u0000-\u001f\u007f]/g, "").trim().slice(0, max);
}
function send(ws, type, data = {}) {
  if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type, ...data }));
}
function publicRoom(room) {
  return {
    id: room.id, name: room.name, map: room.map, mode: room.mode,
    capacity: room.capacity, players: room.members.length,
    status: room.status, host: room.hostName,
    locked: Boolean(room.password)
  };
}
function roomState(room, ws) {
  return {
    ...publicRoom(room),
    hostId: room.hostId,
    selfId: ws.user?.id || "",
    members: room.members.map(member => ({
      id: member.id, nickname: member.nickname, ready: member.ready,
      host: member.id === room.hostId
    }))
  };
}
function broadcastRoom(room) {
  for (const member of room.members) send(member.ws, "room:state", { room: roomState(room, member.ws) });
}
function broadcastRooms() {
  const list = [...rooms.values()].map(publicRoom).sort((a, b) => a.id.localeCompare(b.id));
  for (const client of clients) if (client.user) send(client, "rooms:update", { rooms: list });
}
function removeFromRoom(ws) {
  const user = ws.user;
  if (!user?.roomId) return;
  const room = rooms.get(user.roomId);
  user.roomId = null;
  if (!room) return;
  room.members = room.members.filter(member => member.id !== user.id);
  if (!room.members.length) rooms.delete(room.id);
  else {
    if (room.hostId === user.id) {
      room.hostId = room.members[0].id;
      room.hostName = room.members[0].nickname;
    }
    room.status = "waiting";
    broadcastRoom(room);
  }
  broadcastRooms();
}
function fail(ws, code, message) {
  send(ws, "error", { code, message });
}
function handle(ws, message) {
  const type = cleanText(message?.type, 32);
  if (type === "login") {
    if (ws.user) return fail(ws, "ALREADY_LOGGED_IN", "当前连接已经登录");
    if (clients.size >= MAX_USERS) return fail(ws, "SERVER_FULL", "大厅人数已满");
    const nickname = cleanText(message.nickname, 12);
    if (!nickname) return fail(ws, "BAD_NICKNAME", "昵称不能为空");
    ws.user = { id: randomUUID(), nickname, roomId: null };
    send(ws, "login:ok", { userId: ws.user.id, nickname });
    broadcastRooms();
    return;
  }
  if (!ws.user) return fail(ws, "LOGIN_REQUIRED", "请先登录");
  if (type === "rooms:list") return broadcastRooms();
  if (type === "room:create") {
    if (rooms.size >= MAX_ROOMS) return fail(ws, "ROOM_LIMIT", "房间数量已满");
    const name = cleanText(message.name, 20);
    const map = cleanText(message.map, 48);
    const capacity = Number(message.capacity);
    const mode = message.mode === "solo" ? "solo" : "team";
    const password = cleanText(message.password, 12);
    if (!name || !map || !Number.isInteger(capacity) || capacity < 2 || capacity > 4) {
      return fail(ws, "BAD_ROOM", "房间设置不正确");
    }
    removeFromRoom(ws);
    const room = {
      id: randomUUID().slice(0, 8), name, map, capacity, mode, password,
      status: "waiting", hostId: ws.user.id, hostName: ws.user.nickname,
      members: [{ id: ws.user.id, nickname: ws.user.nickname, ready: true, ws }]
    };
    ws.user.roomId = room.id;
    rooms.set(room.id, room);
    broadcastRoom(room);
    broadcastRooms();
    return;
  }
  if (type === "room:join") {
    const room = rooms.get(cleanText(message.roomId, 16));
    if (!room) return fail(ws, "ROOM_NOT_FOUND", "房间不存在或已关闭");
    if (ws.user.roomId === room.id) return broadcastRoom(room);
    if (room.status !== "waiting") return fail(ws, "ROOM_IN_GAME", "房间正在游戏中");
    if (room.members.length >= room.capacity) return fail(ws, "ROOM_FULL", "房间人数已满");
    if (room.password && cleanText(message.password, 12) !== room.password) return fail(ws, "BAD_PASSWORD", "房间密码错误");
    removeFromRoom(ws);
    room.members.push({ id: ws.user.id, nickname: ws.user.nickname, ready: false, ws });
    ws.user.roomId = room.id;
    broadcastRoom(room);
    broadcastRooms();
    return;
  }
  if (type === "room:leave") {
    removeFromRoom(ws);
    send(ws, "room:left");
    return;
  }
  if (type === "room:ready") {
    const room = rooms.get(ws.user.roomId);
    if (!room || room.status !== "waiting") return fail(ws, "NOT_IN_ROOM", "你不在等待中的房间");
    const member = room.members.find(item => item.id === ws.user.id);
    if (!member) return fail(ws, "NOT_IN_ROOM", "房间成员状态异常");
    member.ready = Boolean(message.ready);
    broadcastRoom(room);
    return;
  }
  if (type === "room:start") {
    const room = rooms.get(ws.user.roomId);
    if (!room || room.hostId !== ws.user.id) return fail(ws, "HOST_ONLY", "只有房主可以开始游戏");
    if (room.status !== "waiting") return fail(ws, "ROOM_IN_GAME", "房间已经开始");
    if (room.members.some(member => member.id !== room.hostId && !member.ready)) {
      return fail(ws, "PLAYERS_NOT_READY", "还有玩家没有准备");
    }
    room.status = "playing";
    const match = {
      roomId: room.id, map: room.map, mode: room.mode,
      players: room.members.map(member => ({ id: member.id, nickname: member.nickname }))
    };
    for (const member of room.members) send(member.ws, "room:started", { match });
    broadcastRooms();
    return;
  }
  return fail(ws, "UNKNOWN_MESSAGE", "不支持的大厅指令");
}

export function createLobbyServer() {
  const server = http.createServer((req, res) => {
    if (req.url === "/health") {
      res.writeHead(200, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" });
      res.end(JSON.stringify({ status: "ok", service: "ppt-lobby-gateway", protocol: "ppt-lobby@1" }));
      return;
    }
    res.writeHead(404, { "content-type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ error: "not_found" }));
  });
  const wss = new WebSocketServer({ noServer: true, maxPayload: 16 * 1024 });
  server.on("upgrade", (req, socket, head) => {
    if (req.url !== "/ws" || (ALLOWED_ORIGIN && req.headers.origin !== ALLOWED_ORIGIN)) {
      socket.write("HTTP/1.1 403 Forbidden\r\n\r\n");
      socket.destroy();
      return;
    }
    wss.handleUpgrade(req, socket, head, ws => wss.emit("connection", ws, req));
  });
  wss.on("connection", ws => {
    clients.add(ws);
    ws.messageWindow = Date.now();
    ws.messageCount = 0;
    send(ws, "hello", { protocol: "ppt-lobby@1" });
    ws.on("message", raw => {
      const now = Date.now();
      if (now - ws.messageWindow > 10_000) { ws.messageWindow = now; ws.messageCount = 0; }
      if (++ws.messageCount > 80) { fail(ws, "RATE_LIMIT", "请求过于频繁"); return; }
      let message;
      try { message = JSON.parse(raw.toString()); }
      catch { fail(ws, "BAD_JSON", "消息格式错误"); return; }
      if (!message || typeof message !== "object" || Array.isArray(message)) return fail(ws, "BAD_MESSAGE", "消息必须是对象");
      handle(ws, message);
    });
    ws.on("close", () => { removeFromRoom(ws); clients.delete(ws); broadcastRooms(); });
    ws.on("error", () => {});
  });
  return { server, wss, rooms, clients };
}

if (process.argv[1] && new URL(import.meta.url).pathname === process.argv[1]) {
  const app = createLobbyServer();
  app.server.listen(PORT, HOST, () => console.log(`PPT lobby gateway listening on ${HOST}:${PORT}`));
  const stop = () => app.server.close(() => process.exit(0));
  process.on("SIGINT", stop);
  process.on("SIGTERM", stop);
}
