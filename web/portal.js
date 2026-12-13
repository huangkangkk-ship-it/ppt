"use strict";
(()=>{
 const $=id=>document.getElementById(id);
 const portal=$("portal"),gameClient=$("gameClient");
 if(!portal||!gameClient)return;
 const screens=["loginScreen","lobbyScreen","createScreen","roomScreen"];
 let nickname="玩家",currentRoom=null,nextRoomId=1,ready=true;
 const localRooms=[];
 const mapSelect=$("mapSelect"),roomMap=$("roomMap");
 if(mapSelect&&roomMap){
  roomMap.replaceChildren(...Array.from(mapSelect.options).map(option=>{
   const copy=document.createElement("option");copy.value=option.value;copy.textContent=option.textContent;return copy;
  }));
 }
 function show(name){screens.forEach(id=>$(id).hidden=id!==name);window.PPTOriginalPortalUI?.show(name);}
 function note(message){$("portalNotice").textContent=message;}
 function renderRooms(){
  const body=$("roomRows");body.replaceChildren();
  if(!localRooms.length){
   const row=document.createElement("tr"),cell=document.createElement("td");
   cell.colSpan=5;cell.className="portal-empty";cell.textContent="还没有创建房间，点击“创建房间”开始单机游戏。";
   row.append(cell);body.append(row);return;
  }
  localRooms.forEach(room=>{
   const row=document.createElement("tr");
   [room.name,room.map+" · 蓝红队伍",room.capacity+" 人", "单机等待中"].forEach((value,index)=>{
    const cell=document.createElement("td");cell.textContent=value;if(index===0)cell.className="room-name";row.append(cell);
   });
   const action=document.createElement("td"),button=document.createElement("button");
   button.className="portal-btn ghost";button.id="enterRoomBtn";button.style.padding="7px 10px";button.textContent="进入";
   button.addEventListener("click",()=>{currentRoom=room;ready=true;renderRoom();show("roomScreen");});
   action.append(button);row.append(action);body.append(row);
  });
  window.PPTOriginalPortalUI?.show("lobbyScreen");
 }
 function enterLobby(){
  $("welcomeName").textContent=nickname+"，欢迎回来";
  $("lobbyNotice").textContent="纯单机模式：房间、电脑玩家和对局均在本机运行，不需要联网。";
  show("lobbyScreen");renderRooms();
 }
 function renderRoom(){
  if(!currentRoom)return;
  const members=[{nickname,ready:true,host:true}];
  for(let i=0;i<currentRoom.botCount;i++)members.push({nickname:["电脑玩家 A","电脑玩家 B","电脑玩家 C"][i],ready:true,host:false});
  $("roomTitle").textContent=currentRoom.name;
  $("roomSubtitle").textContent="单机房间 · 你是房主";
  $("roomMapLabel").textContent="地图："+currentRoom.map;
  $("roomModeLabel").textContent="蓝红队伍";
  $("roomCapacityLabel").textContent="人数："+members.length+"/"+currentRoom.capacity;
  $("readyStatus").textContent="电脑玩家已自动加入，准备完毕。";
  $("readyBtn").hidden=true;
  $("launchBtn").disabled=false;
  $("launchBtn").textContent="开始游戏";
  const seats=$("roomSeats");seats.replaceChildren();
  for(let i=0;i<currentRoom.capacity;i++){
   const member=members[i],seat=document.createElement("div");seat.className="portal-seat"+(i===0?" self":"");
   const avatar=document.createElement("div");avatar.className="avatar";if(member){window.PPTOriginalPortalUI?.setSeatAvatar(avatar,i);}
   const title=document.createElement("strong");title.textContent=member?member.nickname:"空位";
   const noteEl=document.createElement("small");noteEl.textContent=member?(member.host?"玩家 · 房主":"电脑控制 · AI"):"空位";
   seat.append(avatar,title,noteEl);seats.append(seat);
  }
 }
 function createRoom(event){
  event.preventDefault();
  const name=$("roomName").value.trim();if(!name){$("roomName").focus();return;}
  const capacity=Number($("roomCapacity").value);
  const botCount=Math.min(capacity-1,Math.max(1,Number($("roomBots").value)||1));
  currentRoom={id:nextRoomId++,name,map:roomMap.value||"Village00",capacity,botCount,mode:"team"};
  localRooms.unshift(currentRoom);ready=true;renderRoom();show("roomScreen");
 }
 function startBattle(mapName){
  if(mapSelect&&mapName){mapSelect.value=mapName;mapSelect.dispatchEvent(new Event("change"));}
  window.PPT_GAME_CONFIG={botCount:currentRoom?.botCount||3,mode:"team"};
  portal.hidden=true;gameClient.hidden=false;$("startBtn").click();
 }
 $("loginForm").addEventListener("submit",event=>{
  event.preventDefault();nickname=$("nickname").value.trim().slice(0,12)||"玩家";enterLobby();
 });
 $("changeNameBtn").addEventListener("click",()=>{show("loginScreen");$("nickname").value=nickname;});
 $("createRoomBtn").addEventListener("click",()=>show("createScreen"));
 $("quickJoinBtn").addEventListener("click",()=>{if(!localRooms.length){$("lobbyNotice").textContent="当前没有可加入的本地房间，请先创建房间。";return;}currentRoom=localRooms[0];ready=true;renderRoom();show("roomScreen");});
 $("cancelCreateBtn").addEventListener("click",()=>show("lobbyScreen"));
 $("createForm").addEventListener("submit",createRoom);
 $("leaveRoomBtn").addEventListener("click",()=>{currentRoom=null;ready=true;enterLobby();});
 $("launchBtn").addEventListener("click",()=>{if(currentRoom)startBattle(currentRoom.map);});
 const back=$("backToRoom");
 if(back)back.addEventListener("click",()=>{
  const pause=$("pauseBtn");if(pause&&pause.textContent==="暂停")pause.click();
  gameClient.hidden=true;portal.hidden=false;
  if(currentRoom){ready=true;renderRoom();show("roomScreen");}else enterLobby();
 });
 note("纯单机版：不需要联网或注册账号。输入昵称即可进入大厅。");
 show("loginScreen");
})();
