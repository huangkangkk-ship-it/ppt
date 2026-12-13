"use strict";
(()=>{
 const data=window.PPT_ORIGINAL_UI_ASSETS;
 const decoder=window.PPTSpriteV2;
 if(!data?.assets||!decoder){document.documentElement.dataset.originalUi="missing";return;}
 const cache=new Map(),missing=new Set();
 function frame(candidates){
  for(const key of candidates){
   const entry=data.assets[key];if(!entry){missing.add(key);continue;}
   if(entry.imageData)return {key,url:entry.imageData};
   if(!cache.has(key)){
    try{const sprite=decoder.buildAnimations({sprites:{asset:{static:entry.static,adjust:entry.adjust||null}}},"original",1).asset;cache.set(key,sprite.canvases[0]);}
    catch(error){console.warn("Original UI sprite decode failed",key,error);missing.add(key);}
   }
   if(cache.has(key))return {key,canvas:cache.get(key),url:cache.get(key).toDataURL("image/png")};
  }
  return null;
 }
 function paint(element,candidates,mode="contain"){
  if(!element)return false;const item=frame(candidates);if(!item)return false;
  element.style.backgroundImage="url("+item.url+")";
  element.style.backgroundRepeat="no-repeat";element.style.backgroundPosition="center";
  element.style.backgroundSize=mode==="stretch"?"100% 100%":"contain";
  element.dataset.originalSprite=item.key;return true;
 }
 const characterCache=new Map();
 function setSeatAvatar(element,index){
  const id="C0"+Math.min(3,Math.max(0,index));
  if(!characterCache.has(id)){
   const bundle=id==="C00"?window.PPT_ORIGINAL_SPRITES:window.PPT_ORIGINAL_CHARACTERS?.[id];
   if(bundle){try{const animations=decoder.buildAnimations(bundle,"original",1);characterCache.set(id,animations.walkDown?.canvases?.[0]||null);}catch(error){console.warn("Original seat character decode failed",id,error);}}
  }
  const image=characterCache.get(id);
  if(image){element.style.backgroundImage="url("+image.toDataURL("image/png")+")";element.dataset.originalCharacter=id;return true;}
  element.dataset.originalCharacterMissing=id;return false;
 }
 const groups={
  login:{background:["LoginStage__CAStage"],panel:["LoginStage__LO_LogTable00","LoginStage__LO_LogTable01"]},
  lobby:{background:["Lobby__CAStageRenew","Lobby__CAStage"],panel:["Lobby__LB_Img"]},
  create:{background:["Lobby__CAStageRenew","Lobby__CAStage"],panel:["Lobby__Dlg_Creat","Lobby__Dlg_LB-NMCreate"]},
  room:{background:["Prepare__CAStage"],panel:["Prepare__Dlg_PRE-RoominfoRenew","Prepare__Dlg_PRE-NMRoominfo"]}
 };
 const screenIds={login:"loginScreen",lobby:"lobbyScreen",create:"createScreen",room:"roomScreen"};
 const buttonAssets={
  login:{"loginForm":["LoginStage__LO_BtLogOk"]},
  lobby:{createRoomBtn:["Lobby__LB_Bt_T_CreateRenew"],quickJoinBtn:["Lobby__LB_Bt_T_QuickJoinRenew"],enterRoomBtn:["Lobby__LB_Bt_T_WaitRoomRenew"],changeNameBtn:["GlobalUI__BtMenu"]},
  create:{"createForm":["Lobby__LB_Bt_T_CreateRenew"],cancelCreateBtn:["GlobalUI__BtBack"]},
  room:{readyBtn:["Prepare__PRE_Bt_Ready"],launchBtn:["Prepare__PRE_Bt_Start"],leaveRoomBtn:["GlobalUI__BtBack"]}
 };
 function apply(screen){
  const group=groups[screen]||groups.login,section=document.getElementById(screenIds[screen]||screenIds.login);
  if(!section)return;
  const card=section.querySelector(".portal-card"),bg=frame(group.background),portal=document.getElementById("portal");
  if(bg){
   section.style.backgroundImage="url("+bg.url+")";
   section.style.backgroundRepeat="no-repeat";section.style.backgroundPosition="center";
   section.style.backgroundSize="contain";section.style.backgroundColor="#101827";section.dataset.originalBackground=bg.key;
  }else section.dataset.originalBackgroundMissing=group.background.join(",");
  if(card){
   if(paint(card,group.panel,"contain"))card.dataset.originalPanel=card.dataset.originalSprite;
   else card.dataset.originalPanelMissing=group.panel.join(",");
  }
  const buttons=buttonAssets[screen]||{};
  section.querySelectorAll(".portal-btn").forEach(button=>{
   let candidates=buttons[button.id]||[];
   if(button.form?.id)candidates=buttons[button.form.id]||candidates;
   if(candidates.length&&paint(button,candidates,"contain")){
    button.style.backgroundColor="transparent";button.style.borderColor="transparent";
    button.style.boxShadow="none";button.style.borderRadius="0";button.style.color="#fff";
    button.style.textShadow="0 1px 3px #000";
   }else if(candidates.length)button.dataset.originalSpriteMissing=candidates.join(",");
  });
  section.querySelectorAll("input,select").forEach(control=>{
   const candidates=["Lobby__TextBox"];
   if(paint(control,candidates,"contain")){
    control.style.backgroundColor="transparent";control.style.border="0";
    control.style.borderRadius="0";control.style.color="#fff";
   }else control.dataset.originalSpriteMissing=candidates.join(",");
  });
  const table=section.querySelector(".portal-room-table");
  if(table)paint(table,["Lobby__LB_Img"],"contain");
  section.querySelectorAll(".portal-room-table th").forEach(cell=>paint(cell,["Lobby__LB_Bt_All"],"contain"));
  section.querySelectorAll(".portal-seat").forEach(seat=>paint(seat,["Prepare__PRE_Img"],"contain"));
  section.querySelectorAll(".portal-note").forEach(note=>{
   if(paint(note,["GlobalUI__MenuDlg_Back","Lobby__TextBox","Prepare__Dlg_PRE-RoominfoRenew"],"contain")){
    note.style.border="0";note.style.borderRadius="0";note.style.backgroundColor="transparent";
   }
  });
  portal.dataset.originalUiScreen=screen;
  document.documentElement.dataset.originalUiMissing=[...missing].join(",");
 }
 function show(name){apply(({loginScreen:"login",lobbyScreen:"lobby",createScreen:"create",roomScreen:"room"})[name]||"login");}
 window.PPTOriginalPortalUI={show,setSeatAvatar,assetCount:Object.keys(data.assets).length,source:data.source,getMissingAssets:()=>[...missing]};
 document.documentElement.dataset.originalUi="loaded";
 window.addEventListener("DOMContentLoaded",()=>show("loginScreen"),{once:true});
})();