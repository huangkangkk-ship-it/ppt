"use strict";
(()=> {
 const data=window.PPT_ORIGINAL_UI_ASSETS;
 const decoder=window.PPTSpriteV2;
 if(!data?.assets||!decoder){document.documentElement.dataset.originalUi="missing";return;}
 const cache=new Map();
 function frame(candidates){
  for(const key of candidates){
   const entry=data.assets[key];
   if(!entry)continue;
   if(!cache.has(key)){
    try{
     const sprite=decoder.buildAnimations({sprites:{asset:{static:entry.static,adjust:entry.adjust||null}}},"original",1).asset;
     cache.set(key,sprite.canvases[0]);
    }catch(error){console.warn("Original UI sprite decode failed",key,error);}
   }
   if(cache.has(key))return {key,canvas:cache.get(key)};
  }
  return null;
 }
 function paint(element,candidates,mode="contain"){
  if(!element)return false;
  const item=frame(candidates);if(!item)return false;
  element.style.backgroundImage="url("+item.canvas.toDataURL("image/png")+")";
  element.style.backgroundRepeat="no-repeat";
  element.style.backgroundPosition="center";
  element.style.backgroundSize=mode==="stretch"?"100% 100%":"contain";
  element.dataset.originalSprite=item.key;
  return true;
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
  room:{background:["Prepare__Dlg_PRE-RoominfoRenew","Prepare__Dlg_PRE-NMRoominfo","Lobby__CAStageRenew"],panel:["Prepare__Dlg_PRE-RoominfoRenew","Prepare__Dlg_PRE-NMRoominfo"],buttons:["Prepare__PRE_Bt_Roominfo","Prepare__PRE_Bt_Selectmap"]}
 };
 function apply(screen){
  const group=groups[screen]||groups.login;
  const portal=document.getElementById("portal");
  const card=document.querySelector("#"+({login:"loginScreen",lobby:"lobbyScreen",create:"createScreen",room:"roomScreen"}[screen])+" .portal-card");
  const section=document.getElementById(({login:"loginScreen",lobby:"lobbyScreen",create:"createScreen",room:"roomScreen"}[screen]));
  const bg=frame(group.background);
  if(bg){portal.style.backgroundImage="url("+bg.canvas.toDataURL("image/png")+")";portal.style.backgroundSize="cover";portal.style.backgroundPosition="center";portal.dataset.originalBackground=bg.key;}
  if(card){paint(card,group.panel,"stretch");card.dataset.originalPanel=card.dataset.originalSprite||"";}
  const buttons=[...section.querySelectorAll(".portal-btn")];
  buttons.forEach((button,index)=>{
   const candidates=group.buttons.concat(["GlobalUI__BtLobby","GlobalUI__BtMenu"]);
   paint(button,candidates,"stretch");
   button.style.backgroundColor="transparent";
   button.style.borderColor="transparent";
   button.style.boxShadow="none";
   button.style.borderRadius="0";
   button.style.color="#fff";
   button.style.textShadow="0 1px 3px #000";
  });
  section.querySelectorAll("input,select").forEach(control=>{
   control.style.backgroundImage="none";
   control.style.backgroundColor="rgba(7,18,31,.72)";
   control.style.border="1px solid rgba(255,255,255,.55)";
   control.style.borderRadius="0";
   control.style.color="#fff";
  });
 }
 function show(name){
  apply(({loginScreen:"login",lobbyScreen:"lobby",createScreen:"create",roomScreen:"room"})[name]||"login");
 }
 window.PPTOriginalPortalUI={show,setSeatAvatar,assetCount:Object.keys(data.assets).length,source:data.source};
 document.documentElement.dataset.originalUi="loaded";
 window.addEventListener("DOMContentLoaded",()=>show("loginScreen"),{once:true});
})();
