(function(){
  function initProjectTaskDates(){
    const form=document.getElementById("project-editor"),body=document.getElementById("task-table-body");
    if(!form||!body)return;
    const rows=()=>[...body.querySelectorAll(".task-form-row:not(.task-deleted)")];
    const field=(row,suffix)=>row.querySelector(`[name$="-${suffix}"]`);
    const projectStart=()=>document.getElementById("id_start_date")?.value||"";
    const projectEnd=()=>document.getElementById("id_end_date")?.value||"";
    const parentLabel=form.dataset.dateParentLabel||"项目";
    const today=()=>{const now=new Date(),offset=now.getTimezoneOffset()*60000;return new Date(now-offset).toISOString().slice(0,10)};
    const prepare=input=>{
      if(!input||input.dataset.quietDateReady)return;
      input.dataset.quietDateReady="1";
      input.title="双击选择日期";
      const conceal=()=>{if(document.activeElement!==input){input.type="text";input.placeholder="";input.classList.toggle("quiet-date-empty",!input.value)}};
      const openPicker=()=>{input.type="date";input.classList.remove("quiet-date-empty");try{input.showPicker?.()}catch(error){}};
      input.addEventListener("dblclick",openPicker);
      input.addEventListener("keydown",event=>{if(event.key==="Enter"||event.key===" "){event.preventDefault();openPicker()}});
      input.addEventListener("blur",conceal);
      input.addEventListener("change",()=>{if(input.value)input.classList.remove("quiet-date-empty")});
      conceal();
    };
    const validate=row=>{
      const start=field(row,"start_date"),end=field(row,"end_date");
      if(!start||!end)return;
      prepare(start);prepare(end);
      start.min=projectStart();end.max=projectEnd();
      start.setCustomValidity(projectStart()&&start.value&&start.value<projectStart()?`任务开始日期不能早于${parentLabel}开始日期。`:"");
      end.setCustomValidity(projectEnd()&&end.value&&end.value>projectEnd()?`任务结束日期不能晚于${parentLabel}结束日期。`:start.value&&end.value&&end.value<start.value?"任务结束日期不能早于任务开始日期。":"");
    };
    const validateAll=()=>rows().forEach(validate);
    [document.getElementById("id_start_date"),document.getElementById("id_end_date")].forEach(prepare);
    form.addEventListener("input",event=>{if(event.target.matches('#id_start_date,#id_end_date,[name$="-start_date"],[name$="-end_date"]'))validateAll()});
    form.addEventListener("change",event=>{if(event.target.matches('#id_start_date,#id_end_date,[name$="-start_date"],[name$="-end_date"]'))validateAll()});
    form.addEventListener("submit",()=>{rows().forEach(row=>{validate(row);const end=field(row,"end_date"),status=field(row,"status");if(end?.value&&end.value<today()&&status?.value!=="completed")status.value="blocked"})},true);
    new MutationObserver(validateAll).observe(body,{childList:true});
    validateAll();
  }
  document.addEventListener("DOMContentLoaded",initProjectTaskDates);
})();
