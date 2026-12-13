"use strict";
(()=>{
 const $=id=>document.getElementById(id);
 const portal=$("portal"),gameClient=$("gameClient");
 if(!portal||!gameClient)return;
 const screens=["loginScreen","lobbyScreen","createScreen","roomScreen"];
 const gatewayUrl=window.PPT_LOBBY_WS_URL||new URLSearchParams(location.search).get("ws")||"";
 let nickname="玩家",currentRoom=null,nextRoomId=1,ready=false,online=false,userId="",socket=null,onlineRooms=[];
 const localRooms=[];
 const mapSelect=$("mapSelect"),roomMap=$("roomMap");
 if(mapSelect&&roomMap){
  roomMap.replaceChildren(...Array.from(mapSelect.options).map(option=>{
   const copy=document.createElement("option");copy.value=option.value;copy.textContent=option.textContent;return copy;
  }));
 }
 function show(name){screens.forEach(id=>$(id).hidden=id!==name);}
 function note(message){$("portalNotice").textContent=message;}
 function send(type,data={}) {
  if(!socket||socket.readyState!==WebSocket.OPEN){note("大厅连接已断开，请重新登录。");return false;}
  socket.send(JSON.stringify({type,...data}));return true;
 }
 function connectOnline(){
  note("正在连接在线大厅……");
  const ws=new WebSocket(gatewayUrl);socket=ws;
  ws.addEventListener("open",()=>send("login",{nickname}));
  ws.addEventListener("message",event=>{
   let message;try{message=JSON.parse(event.data);}catch{return;}
   if(message.type==="hello")return;
   if(message.type==="login:ok"){
    online=true;userId=message.userId;nickname=message.nickname;
    $("lobbyNotice").textContent="已连接在线大厅。房间状态由服务器实时同步。";
    enterLobby();send("rooms:list");return;
   }
   if(message.type==="rooms:update"){onlineRooms=message.rooms||[];if(!$("lobbyScreen").hidden)renderRooms();return;}
   if(message.type==="room:state"){
    currentRoom=message.room;ready=Boolean(currentRoom.members?.find(member=>member.id===currentRoom.selfId)?.ready);
    if(!$("roomScreen").hidden||!$("createScreen").hidden||!$("lobbyScreen").hidden){renderRoom();show("roomScreen");}return;
   }
   if(message.type==="room:left"){currentRoom=null;ready=false;enterLobby();return;}
   if(message.type==="room:started"){if(currentRoom)currentRoom.status="playing";startBattle(message.match?.map||currentRoom?.map);return;}
   if(message.type==="error"){note(message.message||"大厅请求失败");alert(message.message||"大厅请求失败");}
  });
  ws.addEventListener("error",()=>note("在线大厅连接失败。请检查网关地址和服务器状态。"));
  ws.addEventListener("close",()=>{
   if(socket!==ws)return;
   const wasOnline=online;online=false;socket=null;currentRoom=null;ready=false;
   if(wasOnline){note("与在线大厅的连接已断开。重新登录后才能继续联网。");show("loginScreen");}
  });
 }
 function renderRooms(){
  const body=$("roomRows");body.replaceChildren();
  const list=online?onlineRooms:localRooms;
  if(!list.length){
   const row=document.createElement("tr"),cell=document.createElement("td");
   cell.colSpan=5;cell.className="portal-empty";cell.textContent=online?"当前没有可加入的房间。点击“创建房间”开设一个房间。":"暂时没有本地演示房间。点击“创建房间”开设一个房间。";
   row.append(cell);body.append(row);return;
  }
  list.forEach(room=>{
   const row=document.createElement("tr");
   const values=[room.name,room.map+" · "+(room.mode==="team"?"蓝红队伍":"个人混战"),room.players+"/"+room.capacity,room.status==="playing"?"游戏中":"等待中"];
   values.forEach((value,index)=>{const cell=document.createElement("td");cell.textContent=value;if(index===0)cell.className="room-name";row.append(cell);});
   const action=document.createElement("td"),button=document.createElement("button");
   button.className="portal-btn ghost";button.style.padding="7px 10px";button.textContent=room.locked?"加入 🔒":"加入";
   button.disabled=room.status!=="waiting"||room.players>=room.capacity;
   button.addEventListener("click",()=>joinRoom(room.id));action.append(button);row.append(action);body.append(row);
  });
 }
 function enterLobby(){
  $("welcomeName").textContent=nickname+"，欢迎回来";
  $("lobbyNotice").textContent=online?"已连接在线大厅。房间状态由服务器实时同步。":"本地演示模式：房间仅在当前浏览器会话内有效。";
  show("lobbyScreen");renderRooms();
 }
 function renderRoom(){
  if(!currentRoom)return;
  const isHost=online?currentRoom.hostId===currentRoom.selfId:currentRoom.host===nickname;
  const members=online?(currentRoom.members||[]):[{nickname,ready,host:true}];
  $("roomTitle").textContent=currentRoom.name;
  $("roomSubtitle").textContent=(isHost?"你是房主":"你已加入房间")+" · "+(currentRoom.locked||currentRoom.password?"密码房间":"公开房间");
  $("roomMapLabel").textContent="地图："+currentRoom.map;
  $("roomModeLabel").textContent=currentRoom.mode==="team"?"蓝红队伍":"个人混战";
  $("roomCapacityLabel").textContent="人数："+currentRoom.players+"/"+currentRoom.capacity;
  $("readyStatus").textContent=ready?"你已准备，等待房主开始。":"请点击准备，等待房主开始。";
  $("readyBtn").textContent=ready?"取消准备":"准备";
  $("readyBtn").disabled=online&&isHost;
  $("launchBtn").disabled=!isHost||currentRoom.status==="playing";
  $("launchBtn").textContent=currentRoom.status==="playing"?"对局已开始":isHost?(online?"开始游戏":"开始练习局（AI）"):"等待房主开始";
  const seats=$("roomSeats");seats.replaceChildren();
  for(let i=0;i<currentRoom.capacity;i++){
   const member=members[i],seat=document.createElement("div");seat.className="portal-seat"+(member?.id===currentRoom.selfId||(!online&&i===0)?" self":"");
   const avatar=document.createElement("div");avatar.className="avatar";avatar.textContent=member?"🧑‍🚀":"＋";
   const title=document.createElement("strong");title.textContent=member?member.nickname:"空位";
   const noteEl=document.createElement("small");noteEl.textContent=member?(member.host?"房主 · ":"")+(member.ready?"已准备":"未准备"):"等待玩家加入";
   seat.append(avatar,title,noteEl);seats.append(seat);
  }
 }
 function createRoom(event){
  event.preventDefault();
  const name=$("roomName").value.trim();if(!name){$("roomName").focus();return;}
  const data={name,map:roomMap.value||"Village00",capacity:Number($("roomCapacity").value),mode:$("roomMode").value,password:$("roomPassword").value};
  if(online){send("room:create",data);return;}
  currentRoom={id:nextRoomId++,...data,host:nickname,players:1,status:"waiting"};localRooms.unshift(currentRoom);ready=true;renderRoom();show("roomScreen");
 }
 function joinRoom(id){
  const room=(online?onlineRooms:localRooms).find(item=>item.id===id);if(!room)return;
  if(room.locked||room.password){const password=prompt("请输入房间密码");if(password===null)return;if(online){send("room:join",{roomId:id,password});return;}if(password!==room.password){alert("房间密码错误");return;}}
  if(online){send("room:join",{roomId:id});return;}
  if(room.players>=room.capacity){alert("房间人数已满");return;}
  currentRoom=room;room.players=Math.min(room.capacity,room.players+1);ready=false;renderRoom();show("roomScreen");
 }
 function startBattle(mapName){
  if(mapSelect&&mapName){mapSelect.value=mapName;mapSelect.dispatchEvent(new Event("change"));}
  portal.hidden=true;gameClient.hidden=false;$("startBtn").click();
 }
 $("loginForm").addEventListener("submit",event=>{
  event.preventDefault();nickname=$("nickname").value.trim().slice(0,12)||"玩家";
  if(gatewayUrl){connectOnline();return;}
  online=false;enterLobby();
 });
 $("changeNameBtn").addEventListener("click",()=>{if(socket){socket.close();socket=null;}online=false;show("loginScreen");$("nickname").value=nickname;});
 $("createRoomBtn").addEventListener("click",()=>show("createScreen"));
 $("cancelCreateBtn").addEventListener("click",()=>show("lobbyScreen"));
 $("createForm").addEventListener("submit",createRoom);
 $("leaveRoomBtn").addEventListener("click",()=>{
  if(online){send("room:leave");return;}
  if(currentRoom){if(currentRoom.host!==nickname)currentRoom.players=Math.max(1,currentRoom.players-1);else{const i=localRooms.indexOf(currentRoom);if(i>=0)localRooms.splice(i,1);}}
  currentRoom=null;ready=false;enterLobby();
 });
 $("readyBtn").addEventListener("click",()=>{
  ready=!ready;if(online)send("room:ready",{ready});else renderRoom();
 });
 $("launchBtn").addEventListener("click",()=>{
  if(!currentRoom)return;
  if(online){send("room:start");return;}
  if(currentRoom.host!==nickname)return;
  startBattle(currentRoom.map);
 });
 const back=$("backToRoom");
 if(back)back.addEventListener("click",()=>{
  const pause=$("pauseBtn");if(pause&&pause.textContent==="暂停")pause.click();
  gameClient.hidden=true;portal.hidden=false;
  if(currentRoom){ready=false;renderRoom();show("roomScreen");}else enterLobby();
 });
 if(!gatewayUrl)note("当前是本地演示模式。部署在线网关后，在 lobby-config.js 中填写 wss://服务器地址/ws 即可启用跨设备大厅。");
 show("loginScreen");
})();
