const get=document.getElementById("get"), copy=document.getElementById("copy"), url=document.getElementById("url"), result=document.getElementById("result");
get.addEventListener("click",async()=>{
  get.disabled=true;copy.hidden=true;url.hidden=true;result.className="";result.textContent="Получаю метаданные…";
  try{
    const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
    const u=new URL(tab.url);
    if(!["www.reddit.com","reddit.com"].includes(u.hostname)||u.protocol!=="https:")throw new Error("Открой пост Reddit.");
    const [entry]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:resolveRedditManifest});
    if(!entry.result?.url)throw new Error(entry.result?.error||"Не удалось найти видео.");
    url.value=entry.result.url;url.hidden=false;copy.hidden=false;
    result.className="success";result.textContent="Готово! Скопируй ссылку и вставь в RDM в режиме «Без входа».";
  }catch(e){result.className="error";result.textContent=e.message||"Ошибка Edge.";}
  finally{get.disabled=false;}
});
copy.addEventListener("click",async()=>{
  try{await navigator.clipboard.writeText(url.value);result.textContent="Скопировано. В RDM вставь ссылку (Ctrl+V).";}
  catch{url.focus();url.select();result.textContent="Нажми Ctrl+C, затем вставь ссылку в RDM.";}
});
