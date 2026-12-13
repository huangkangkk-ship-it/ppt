import test from "node:test";
import assert from "node:assert/strict";
import WebSocket from "ws";
import { createLobbyServer } from "./server.mjs";

function nextMessage(ws, predicate = () => true, timeout = 2500) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { ws.off("message", onMessage); reject(new Error("message timeout")); }, timeout);
    function onMessage(raw) {
      const message = JSON.parse(raw.toString());
      if (!predicate(message)) return;
      clearTimeout(timer); ws.off("message", onMessage); resolve(message);
    }
    ws.on("message", onMessage);
  });
}
async function connect(url, nickname) {
  const ws = new WebSocket(url);
  const hello = nextMessage(ws, m => m.type === "hello");
  await new Promise((resolve, reject) => { ws.once("open", resolve); ws.once("error", reject); });
  await hello;
  ws.send(JSON.stringify({ type: "login", nickname }));
  const login = await nextMessage(ws, m => m.type === "login:ok");
  return { ws, userId: login.userId };
}
test("web lobby supports login, room creation, joining, readiness and host start", async t => {
  const app = createLobbyServer();
  await new Promise(resolve => app.server.listen(0, "127.0.0.1", resolve));
  const address = app.server.address();
  const url = `ws://127.0.0.1:${address.port}/ws`;
  const host = await connect(url, "房主");
  const guest = await connect(url, "玩家乙");
  t.after(async () => {
    for (const client of app.wss.clients) client.terminate();
    await new Promise(resolve => app.server.close(resolve));
  });

  const hostRooms = nextMessage(host.ws, m => m.type === "rooms:update");
  host.ws.send(JSON.stringify({ type: "room:create", name: "测试房间", map: "Village00", capacity: 4, mode: "team", password: "" }));
  const created = await nextMessage(host.ws, m => m.type === "room:state");
  const roomId = created.room.id;
  await hostRooms;

  const guestRoom = nextMessage(guest.ws, m => m.type === "room:state");
  guest.ws.send(JSON.stringify({ type: "room:join", roomId }));
  const joined = await guestRoom;
  assert.equal(joined.room.members.length, 2);
  assert.equal(joined.room.members[1].nickname, "玩家乙");

  const hostReady = nextMessage(host.ws, m => m.type === "room:state" && m.room.members.length === 2 && m.room.members[1].ready);
  guest.ws.send(JSON.stringify({ type: "room:ready", ready: true }));
  await hostReady;

  const hostStarted = nextMessage(host.ws, m => m.type === "room:started");
  const guestStarted = nextMessage(guest.ws, m => m.type === "room:started");
  host.ws.send(JSON.stringify({ type: "room:start" }));
  assert.equal((await hostStarted).match.map, "Village00");
  assert.equal((await guestStarted).match.players.length, 2);
});
