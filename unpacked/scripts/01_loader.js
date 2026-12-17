(()=>{const l=document.getElementById('title-loader'),bar=l.querySelector('.tl-bar i'),txt=l.querySelector('.tl-bar b'),t0=performance.now();let p=0,done=false;
 const set=v=>{p=Math.max(p,Math.min(100,Math.round(v)));bar.style.width=p+'%';txt.textContent=p+'%';l.setAttribute('aria-valuenow',p);};
 // while the file downloads and parses: ease toward 90 %, never past it
 // 砲火（Codex AW fx-fire-sheet：8 格、每秒一輪，各砲口錯開相位）疊在靜態封面上（使用者 2026-11-29 12:43）
 const fx=[...l.querySelectorAll('.tl-fx')];const fire=()=>{if(!l.isConnected)return;const s=(performance.now()-t0)/1000;for(const e of fx){const f=Math.floor((s+Number(e.style.getPropertyValue('--ph')))*8)%8;e.style.backgroundPosition=(f%4)*100/3+'% '+(f<4?0:100)+'%';}setTimeout(fire,60);};fire();
 // A slow download looks like a stuck bar (report TOYFIGHTS-LOAD-2026-12: 「卡在 90%」 on Wi-Fi, fine on mobile data or a VPN):
 // after 12 s say it is the big file still loading, with the seconds waited (user 2026-12-05 06:36). Text only.
 const tip=l.querySelector('.tl-tip'),hint=s=>s<12?'':'遊戲檔案較大（約 20 MB），網路較慢時需要較久，請稍候⋯ 已等待 '+s+' 秒'+(s>=90?'。若超過 3 分鐘仍未進入，請檢查網路後重新整理。':'');
 const tick=()=>{if(done)return;set(90*(1-Math.exp(-(performance.now()-t0)/2500)));const h=hint(Math.floor((performance.now()-t0)/1000));if(tip&&tip.textContent!==h)tip.textContent=h;setTimeout(tick,120);};tick();
 window.finishTitleLoader=()=>{if(done)return;done=true;set(100);setTimeout(()=>{l.classList.add('done');setTimeout(()=>l.remove(),450);},250);};
 // never leave the screen up if start-up throws or stalls
 window.addEventListener('error',()=>setTimeout(window.finishTitleLoader,400));
 window.addEventListener('load',()=>setTimeout(window.finishTitleLoader,1500));
})();
