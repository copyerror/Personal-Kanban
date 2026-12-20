(function(){
  const EMPTY_NOTE="__empty__";
  const clean=value=>(value||"").trim();
  function initTaskFilters(){
    const body=document.getElementById("task-table-body"),noteSelect=document.getElementById("filter-task-note"),typeSelect=document.getElementById("filter-task-type");
    if(!body||!noteSelect)return;
    const rows=()=>[...body.querySelectorAll(".task-form-row")].filter(row=>!row.classList.contains("task-deleted"));
    const field=(row,suffix)=>row.querySelector(`[name$="-${suffix}"]`);
    const rowValue=(row,suffix)=>clean(field(row,suffix)?.value);
    const bindRows=()=>rows().forEach(row=>{
      if(row.dataset.taskFilterReady)return;
      row.dataset.taskFilterReady="1";
      field(row,"note")?.addEventListener("blur",refresh);
      field(row,"task_type")?.addEventListener("blur",apply);
      field(row,"priority")?.addEventListener("change",apply);
      field(row,"status")?.addEventListener("change",apply);
    });
    const syncNotes=()=>{
      if(typeSelect?.options[0])typeSelect.options[0].textContent=typeSelect.dataset.allLabel||"全部类型";
      const current=noteSelect.value,seen=new Set(),notes=[];let hasEmpty=false;
      rows().forEach(row=>{const note=rowValue(row,"note");if(!note){hasEmpty=true;return}const key=note.toLocaleLowerCase();if(!seen.has(key)){seen.add(key);notes.push(note)}});
      const options=[new Option("全部备注","")];
      if(hasEmpty)options.push(new Option("无备注",EMPTY_NOTE));
      options.push(...notes.map(note=>new Option(note,note)));
      noteSelect.replaceChildren(...options);
      noteSelect.value=current===EMPTY_NOTE&&hasEmpty?current:notes.includes(current)?current:"";
    };
    function apply(){
      const type=document.getElementById("filter-task-type")?.value||"",priority=document.getElementById("filter-task-priority")?.value||"",status=document.getElementById("filter-task-status")?.value||"",note=noteSelect.value;
      rows().forEach(row=>{const rowNote=rowValue(row,"note");row.hidden=Boolean((type&&rowValue(row,"task_type")!==type)||(priority&&rowValue(row,"priority")!==priority)||(status&&rowValue(row,"status")!==status)||(note&&(note===EMPTY_NOTE?rowNote:rowNote!==note)))});
    }
    function refresh(){bindRows();syncNotes();apply()}
    noteSelect.addEventListener("input",event=>event.stopPropagation());
    noteSelect.addEventListener("change",event=>{event.stopPropagation();apply()});
    ["filter-task-type","filter-task-priority","filter-task-status"].forEach(id=>document.getElementById(id)?.addEventListener("change",apply));
    new MutationObserver(refresh).observe(body,{childList:true,subtree:true,attributes:true,attributeFilter:["class"]});
    refresh();
  }
  document.addEventListener("DOMContentLoaded",initTaskFilters);
})();
