"use strict";
(()=>{
 const data=window.PPT_ORIGINAL_UI_ASSETS;
 const decoder=window.PPTSpriteV2;
 if(!data?.assets||!decoder){document.documentElement.dataset.originalUi="missing";return;}
 const cache=new Map();
 function frame(candidates){
  for(const key of candidates){
   const entry=data.assets[key];if(!entry)continue;
   if(!cache.has(key)){
    try{const sprite=decoder.buildAnimations({sprites:{asset:{static:entry.static,adjust:entry.adjust||null}}},"original",1).asset;cache.set(key,sprite.canvases[0]);}
    catch(error){console.warn("Original UI sprite decode failed",key,error);}
   }
   if(cache.has(key))return {key,canvas:cache.get(key)};
  }
  return null;
 }
 function paint(element,candidates,mode="contain"){
  if(!element)return false;const item=frame(candidates);if(!item)return false;
  element.style.backgroundImage="url("+item.canvas.toDataURL("image/png")+")";
  element.style.backgroundRepeat="no-repeat";element.style.backgroundPosition="center";
  element.style.backgroundSize=mode==="stretch"?"100% 100%":"contain";
  element.dataset.originalSprite=item.key;return true;
 }
 const characterCache=new Map();
 function setSeatAvatar(element,index){
  const id=index===0?"C00":"C0"+Math.min(3,index);
  if(!characterCache.has(id)){
   const bundle=id==="C00"?window.PPT_ORIGINAL_SPRITES:window.PPT_ORIGINAL_CHARACTERS?.[id];
   if(bundle){try{const animations=decoder.buildAnimations(bundle,"original",1);characterCache.set(id,animations.walkDown?.canvases?.[0]||null);}catch(error){console.warn("Original seat character decode failed",id,error);}}
  }
  const image=characterCache.get(id);
  if(image){element.style.backgroundImage="url("+image.toDataURL("image/png")+")";element.dataset.originalCharacter=id;return true;}
  return false;
 }
 const groups={
  login:{background:["LoginStage__CAStage"],panel:["LoginStage__LO_LogTable00","LoginStage__LO_LogTable01"],buttons:["LoginStage__LO_BtLogOk","LoginStage__LO_Bt1P","LoginStage__LO_BtLogExit"]},
  lobby:{background:["Lobby__CAStageRenew","Lobby__CAStage","SelectServerStage__CAStage"],panel:["Lobby__LB_Img","Lobby__Dlg_Creat"],buttons:["Lobby__LB_Bt_T_CreateRenew","Lobby__LB_Bt_T_WaitRoomRenew","Lobby__LB_Bt_T_QuickJoinRenew"]},
  create:{background:["Lobby__CAStageRenew","Lobby__CAStage"],panel:["Lobby__Dlg_Creat","Lobby__Dlg_LB-NMCreate"],buttons:["Lobby__LB_Bt_T_CreateRenew"]},
  room:{background:["Lobby__CAStageRenew","Lobby__CAStage","SelectServerStage__CAStage"],panel:["Prepare__Dlg_PRE-RoominfoRenew","Prepare__Dlg_PRE-NMRoominfo"],buttons:["Prepare__PRE_Bt_Roominfo","Prepare__PRE_Bt_Selectmap"]}
 };
 const screenIds={login:"loginScreen",lobby:"lobbyScreen",create:"createScreen",room:"roomScreen"};
 function apply(screen){
  const group=groups[screen]||groups.login,section=document.getElementById(screenIds[screen]||screenIds.login);
  if(!section)return;
  const card=section.querySelector(".portal-card"),bg=frame(group.background),portal=document.getElementById("portal");
  if(bg){
   section.style.backgroundImage="url("+bg.canvas.toDataURL("image/png")+")";
   section.style.backgroundRepeat="no-repeat";section.style.backgroundPosition="center";
   section.style.backgroundSize="cover";section.dataset.originalBackground=bg.key;
  }
  if(card){paint(card,group.panel,"stretch");card.dataset.originalPanel=card.dataset.originalSprite||"";}
  section.querySelectorAll(".portal-btn").forEach(button=>{
   const specific=button.id==="createRoomBtn"?["Lobby__LB_Bt_T_CreateRenew"]:
    button.id==="launchBtn"?["Prepare__PRE_Bt_Roominfo"]:
    button.id==="cancelCreateBtn"||button.id==="leaveRoomBtn"?["GlobalUI__BtBack"]:
    button.id==="changeNameBtn"?["GlobalUI__BtMenu"]:group.buttons;
   if(paint(button,specific.concat(group.buttons,["GlobalUI__BtLobby","GlobalUI__BtMenu"]),"stretch")){
    button.style.backgroundColor="transparent";button.style.borderColor="transparent";
    button.style.boxShadow="none";button.style.borderRadius="0";button.style.color="#fff";
    button.style.textShadow="0 1px 3px #000";
   }
  });
  section.querySelectorAll("input,select").forEach(control=>{
   if(paint(control,["Etc__TextBox","Lobby__TextBox","GlobalUI__Dlg_Back"],"stretch")){
    control.style.backgroundColor="transparent";control.style.border="0";
    control.style.borderRadius="0";control.style.color="#fff";
   }
  });
  const table=section.querySelector(".portal-room-table");
  if(table)paint(table,["Lobby__LB_Img","Lobby__Dlg_LB-RoomInfoImg"],"stretch");
  section.querySelectorAll(".portal-room-table th").forEach(cell=>paint(cell,["Lobby__LB_Bt_All","Lobby__LB_Img"],"stretch"));
  section.querySelectorAll(".portal-seat").forEach((seat,index)=>{if(index>0)paint(seat,["Prepare__Dlg_PRE-RoominfoRenew","Lobby__ReadyBox"],"stretch");});
  section.querySelectorAll(".portal-note").forEach(note=>{
   if(paint(note,["GlobalUI__MenuDlg_Back","Lobby__TextBox","Prepare__Dlg_PRE-RoominfoRenew"],"stretch")){
    note.style.border="0";note.style.borderRadius="0";note.style.backgroundColor="transparent";
   }
  });
  portal.dataset.originalUiScreen=screen;
 }
 function show(name){apply(({loginScreen:"login",lobbyScreen:"lobby",createScreen:"create",roomScreen:"room"})[name]||"login");}
 window.PPTOriginalPortalUI={show,setSeatAvatar,assetCount:Object.keys(data.assets).length,source:data.source};
 document.documentElement.dataset.originalUi="loaded";
 window.addEventListener("DOMContentLoaded",()=>show("loginScreen"),{once:true});
})();
