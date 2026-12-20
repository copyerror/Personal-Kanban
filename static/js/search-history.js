(function(){
  const STORAGE_KEY="studio.interestSearchHistory",MAX_ITEMS=8;
  function initInterestSearchHistory(){
    const form=document.querySelector(".interest-filter-form"),box=document.getElementById("interest-search-box"),input=document.getElementById("interest-search-input"),panel=document.getElementById("interest-search-history"),list=panel?.querySelector(".search-history-list"),clearButton=document.getElementById("clear-interest-search-history");
    if(!form||!box||!input||!panel||!list)return;
    const read=()=>{try{const value=JSON.parse(localStorage.getItem(STORAGE_KEY)||"[]");return Array.isArray(value)?value.filter(item=>typeof item==="string"&&item.trim()).slice(0,MAX_ITEMS):[]}catch{return[]}};
    const write=items=>{try{localStorage.setItem(STORAGE_KEY,JSON.stringify(items.slice(0,MAX_ITEMS)))}catch{}}
    const close=()=>{panel.hidden=true;input.setAttribute("aria-expanded","false")};
    const render=()=>{
      const keyword=input.value.trim().toLocaleLowerCase(),items=read().filter(item=>!keyword||item.toLocaleLowerCase().includes(keyword));
      list.replaceChildren();
      if(!items.length){close();return}
      items.forEach(term=>{
        const row=document.createElement("div"),use=document.createElement("button"),remove=document.createElement("button");
        row.className="search-history-item";use.type="button";use.className="search-history-term";use.textContent=term;use.setAttribute("role","option");
        remove.type="button";remove.className="search-history-delete";remove.textContent="×";remove.setAttribute("aria-label",`删除搜索记录：${term}`);
        use.addEventListener("click",()=>{input.value=term;close();form.requestSubmit()});
        remove.addEventListener("click",event=>{event.stopPropagation();write(read().filter(item=>item!==term));render();input.focus()});
        row.append(use,remove);list.append(row);
      });
      panel.hidden=false;input.setAttribute("aria-expanded","true");
    };
    form.addEventListener("submit",()=>{const term=input.value.trim();if(!term)return;write([term,...read().filter(item=>item.toLocaleLowerCase()!==term.toLocaleLowerCase())])});
    input.addEventListener("focus",render);input.addEventListener("input",render);
    input.addEventListener("keydown",event=>{if(event.key==="Escape")close()});
    clearButton?.addEventListener("click",()=>{write([]);close();input.focus();window.showToast?.("搜索记录已清空","success")});
    document.addEventListener("pointerdown",event=>{if(!box.contains(event.target))close()});
  }
  document.addEventListener("DOMContentLoaded",initInterestSearchHistory);
})();
