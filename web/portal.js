"use strict";
(()=>{
 const $=id=>document.getElementById(id);
 const portal=$("portal"),gameClient=$("gameClient");
 if(!portal||!gameClient)return;
 const screens=["loginScreen","lobbyScreen","createScreen","roomScreen"];
 let nickname="玩家",currentRoom=null,nextRoomId=1,ready=false;
 const rooms=[];
 const mapSelect=$("mapSelect"),roomMap=$("roomMap");
 if(mapSelect&&roomMap){
  roomMap.replaceChildren(...Array.from(mapSelect.options).map(option=>{
   const copy=document.createElement("option");copy.value=option.value;copy.textContent=option.textContent;return copy;
  }));
 }
 function show(name){
  screens.forEach(id=>$(id).hidden=id!==name);
 }
 function renderRooms(){
  const body=$("roomRows");body.replaceChildren();
  if(!rooms.length){
   const row=document.createElement("tr"),cell=document.createElement("td");
   cell.colSpan=5;cell.className="portal-empty";cell.textContent="暂时没有本地演示房间。点击“创建房间”开设一个房间。";
   row.append(cell);body.append(row);return;
  }
  rooms.forEach(room=>{
   const row=document.createElement("tr");
   const values=[room.name,room.map+" · "+(room.mode==="team"?"蓝红队伍":"个人混战"),room.players+"/"+room.capacity,room.status];
   values.forEach((value,index)=>{const cell=document.createElement("td");cell.textContent=value;if(index===0)cell.className="room-name";row.append(cell);});
   const action=document.createElement("td"),button=document.createElement("button");
   button.className="portal-btn ghost";button.style.padding="7px 10px";button.textContent="加入";
   button.addEventListener("click",()=>joinRoom(room.id));action.append(button);row.append(action);body.append(row);
  });
 }
 function enterLobby(){
  $("welcomeName").textContent=nickname+"，欢迎回来";
  show("lobbyScreen");renderRooms();
 }
 function renderRoom(){
  if(!currentRoom)return;
  $("roomTitle").textContent=currentRoom.name;
  $("roomSubtitle").textContent=(currentRoom.host===nickname?"你是房主":"你已加入房间")+" · "+(currentRoom.password?"密码房间":"公开房间");
  $("roomMapLabel").textContent="地图："+currentRoom.map;
  $("roomModeLabel").textContent=currentRoom.mode==="team"?"蓝红队伍":"个人混战";
  $("roomCapacityLabel").textContent="人数："+currentRoom.players+"/"+currentRoom.capacity;
  $("readyStatus").textContent=ready?"你已准备，等待房主开始。":"请点击准备，等待房主开始。";
  $("readyBtn").textContent=ready?"取消准备":"准备";
  $("launchBtn").disabled=currentRoom.host!==nickname;
  $("launchBtn").textContent=currentRoom.host===nickname?"开始练习局（AI）":"等待房主开始";
  const seats=$("roomSeats");seats.replaceChildren();
  for(let i=0;i<currentRoom.capacity;i++){
   const seat=document.createElement("div");seat.className="portal-seat"+(i===0?" self":"");
   const avatar=document.createElement("div");avatar.className="avatar";avatar.textContent=i===0?"🧑‍🚀":"＋";
   const title=document.createElement("strong");title.textContent=i===0?nickname:"空位";
   const note=document.createElement("small");note.textContent=i===0?(ready?"已准备":"未准备"):"等待玩家加入";
   seat.append(avatar,title,note);seats.append(seat);
  }
 }
 function createRoom(event){
  event.preventDefault();
  const name=$("roomName").value.trim();
  if(!name){$("roomName").focus();return;}
  currentRoom={id:nextRoomId++,name,map:roomMap.value||"Village00",capacity:Number($("roomCapacity").value),mode:$("roomMode").value,password:$("roomPassword").value,host:nickname,players:1,status:"等待中"};
  rooms.unshift(currentRoom);ready=false;renderRoom();show("roomScreen");
 }
 function joinRoom(id){
  const room=rooms.find(item=>item.id===id);if(!room)return;
  if(room.players>=room.capacity){alert("房间人数已满");return;}
  if(room.password&&prompt("请输入房间密码")!==room.password)return;
  currentRoom=room;room.players=Math.min(room.capacity,room.players+1);ready=false;renderRoom();show("roomScreen");
 }
 $("loginForm").addEventListener("submit",event=>{
  event.preventDefault();nickname=$("nickname").value.trim().slice(0,12)||"玩家";
  enterLobby();
 });
 $("changeNameBtn").addEventListener("click",()=>{show("loginScreen");$("nickname").value=nickname;});
 $("createRoomBtn").addEventListener("click",()=>show("createScreen"));
 $("cancelCreateBtn").addEventListener("click",()=>show("lobbyScreen"));
 $("createForm").addEventListener("submit",createRoom);
 $("leaveRoomBtn").addEventListener("click",()=>{
  if(currentRoom&&currentRoom.host!==nickname)currentRoom.players=Math.max(1,currentRoom.players-1);
  currentRoom=null;ready=false;enterLobby();
 });
 $("readyBtn").addEventListener("click",()=>{ready=!ready;renderRoom();});
 $("launchBtn").addEventListener("click",()=>{
  if(!currentRoom||currentRoom.host!==nickname)return;
  if(mapSelect){mapSelect.value=currentRoom.map;mapSelect.dispatchEvent(new Event("change"));}
  portal.hidden=true;gameClient.hidden=false;
  $("startBtn").click();
 });
 const back=$("backToRoom");
 if(back)back.addEventListener("click",()=>{
  const pause=$("pauseBtn");
  if(pause&&pause.textContent==="暂停")pause.click();
  gameClient.hidden=true;portal.hidden=false;
  if(currentRoom){ready=false;renderRoom();show("roomScreen");}
  else enterLobby();
 });
 show("loginScreen");
})();
