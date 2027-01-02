"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useState, type FormEvent } from "react";
import { coursework as api, facultyCourses, facultyPdf, putBrief } from "../../lib/api/client";
import { CourseTable, FacultyData } from "./shared";
import type { components } from "../../lib/api/schema";
import { useWarnOnLeave } from "./use-warn";

type Courses = Awaited<ReturnType<typeof facultyCourses>>;
type Schema=components["schemas"];
type Work=Schema["WorkDetail"] & {read_only?: boolean};
type Row=Omit<Schema["AssessmentEntry"],"absent"|"can_mark_absent"> & Partial<Schema["WorkEntry"] & Schema["AssessmentEntry"]>;
type Grid={items: Row[]; read_only:boolean; assignment?:Work; assessment?:Schema["ExamDetail"]; assignment_id?:string|null; review_open?:boolean; preview?:Schema["PreviewRow"][]};

function useAction(){
  const [message,say]=useState("");
  const [busy,setBusy]=useState(false);
  async function run(action:()=>Promise<void>){
    setBusy(true);say("");
    try{await action()}catch(error){say(error instanceof Error?error.message:"Please retry.")}
    finally{setBusy(false)}
  }
  return {run,busy,notice:<div role="status">{busy?<progress aria-label="Working"/>:message}</div>};
}

function Selector({courses,value,choose,all=false}:{courses:Courses;value:string;choose:(id:string)=>void;all?:boolean}){
  return <label>Course<select value={value} onChange={e=>choose(e.target.value)}>
    {all&&<option value="">All courses</option>}
    {courses.map(c=><option value={c.offering_id} key={c.offering_id}>{c.code} · {c.title} / {c.section}</option>)}
  </select></label>
}

export function Assignments(){
  const [course,choose]=useState("");
  const [search,find]=useState("");
  const [status,filter]=useState("");
  const [page,go]=useState(1);
  const query=new URLSearchParams({page:String(page),search});
  if(course)query.set("offering_id",course);
  if(status)query.set("status",status);
  const path="assignments?"+query;
  const load=useCallback(()=>api<Schema["WorkPage"]>(path),[path]);
  return <section className="coursework"><h1>Assignments</h1>
    <FacultyData load={facultyCourses}>{courses=><div className="faculty-actions">
      <Selector courses={courses} value={course} all choose={id=>{choose(id);go(1)}}/>
      <label>Status<select value={status} onChange={e=>{filter(e.target.value);go(1)}}>
        <option value="">All statuses</option>{["draft","published","closed"].map(s=><option key={s}>{s}</option>)}
      </select></label>
      <label>Search titles<input type="search" value={search} onChange={e=>{find(e.target.value);go(1)}}/></label>
    </div>}</FacultyData>
    <FacultyData load={load}>{data=><>
      {!data.read_only&&<Link href="/faculty/assignments/new">New assignment</Link>}
      {!data.items.length?<p>No matching assignments.</p>:<CourseTable title="Course assignments"
        columns={["Title","Course","Due","Status","Submitted","Graded","Review"]}
        rows={data.items.map(a=>({id:a.id,cells:[
          <Link key="title" href={"/faculty/assignments/"+a.id}>{a.title}</Link>,a.course,
          new Date(a.deadline_at).toLocaleString(),a.status,a.submitted+" / "+a.total_enrolled,a.graded+" / "+a.submitted,
          <Link key="review" href={"/faculty/assignments/"+a.id+"/submissions"}>Submissions</Link>]}))}/>}
      <div className="faculty-actions"><button disabled={page===1} onClick={()=>go(page-1)}>Previous</button>
        Page {page}<button disabled={page*20>=data.total} onClick={()=>go(page+1)}>Next</button></div>
    </>}</FacultyData></section>
}

function localDate(value?:string){
  if(!value)return "";
  const d=new Date(value);
  return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16)
}

export function Editor(){
  const {id}=useParams<{id?:string}>();
  const load=useCallback(async()=>Promise.all([facultyCourses(),id?api<Work>("assignments/"+id):undefined]),[id]);
  return <FacultyData load={load}>{([courses,a])=>courses.length?<AssignmentForm courses={courses} work={a}/>:<p>No courses assigned.</p>}</FacultyData>
}

export function AssignmentForm({courses,work}:{courses:Courses;work?:Work}){
  const router=useRouter();
  const [a,setWork]=useState(work);
  const [course,choose]=useState(a?.offering_id??courses[0].offering_id);
  const [dirty,change]=useState(false);
  const [upload,setUpload]=useState(false);
  const {run,busy,notice}=useAction();
  useWarnOnLeave(dirty);
  const exams=useCallback(()=>api<Schema["FacultyAssessments"]>("courses/"+course+"/assessments"),[course]);
  const draft=!a||a.status==="draft";
  const path="assignments/"+a?.id;
  function submit(event:FormEvent<HTMLFormElement>){
    event.preventDefault();
    const form=new FormData(event.currentTarget);
    const publish=(event.nativeEvent as SubmitEvent).submitter?.getAttribute("value")==="publish";
    void run(async()=>{
      const deadline=String(form.get("deadline"));
      const data={description:form.get("description"),version:a?.version,
        ...(deadline!==localDate(a?.deadline_at)?{deadline_at:new Date(deadline).toISOString()}:{}),
        ...(draft?{title:form.get("title"),assignment_type:form.get("kind"),total_marks:form.get("total"),
        starts_at:new Date(String(form.get("start"))).toISOString(),assessment_id:form.get("exam")||null,
        deadline_at:new Date(deadline).toISOString()}: {})};
      const saved=await api<Work>(a?path:"courses/"+course+"/assignments",a?"PATCH":"POST",data);
      setWork(saved);
      const dest="assignments/"+saved.id;
      const file=form.get("brief");
      if(file instanceof File&&file.size){
        setUpload(true);
        try{await putBrief(saved.id,file)}finally{setUpload(false)}
      }
      if(publish)await api(dest+"/publish","POST");
      change(false);router.push("/faculty/assignments");
    })
  }
  return <form className="coursework panel" onSubmit={submit} onChange={()=>change(true)}>
    <h1>{a?.title??"New assignment"}</h1>
    {a&&<Link href={"/faculty/"+path+"/submissions"}>Review submissions</Link>}
    {notice}{upload&&<p role="status">Uploading PDF…</p>}
    <fieldset disabled={busy||a?.read_only||a?.status==="closed"}>
      {!a&&<Selector courses={courses} value={course} choose={choose}/>}
      <div className="faculty-grid">
        <label>Title<input required name="title" disabled={!draft} maxLength={200} defaultValue={a?.title}/></label>
        <label>Type<select name="kind" disabled={!draft} defaultValue={a?.assignment_type}>
          {["assignment","project","quiz"].map(k=><option key={k}>{k}</option>)}</select></label>
        <label>Total marks<input required type="number" name="total" min=".01" step=".01" disabled={!draft} defaultValue={a?.total_marks}/></label>
        <label>Start<input required type="datetime-local" name="start" disabled={!draft} defaultValue={localDate(a?.starts_at)}/></label>
        <label>Deadline<input required type="datetime-local" name="deadline" min={draft?undefined:localDate(a?.deadline_at)} defaultValue={localDate(a?.deadline_at)}/></label>
      </div>
      <label>Instructions<textarea name="description" defaultValue={a?.description??""}/></label>
      {draft&&<><FacultyData key={course} load={exams}>{list=><label>Linked assessment<select name="exam" defaultValue={a?.assessment_id??""}>
        <option value="">None</option>{list.items.map(e=><option value={e.id} key={e.id}>{e.name} · {e.total_marks} marks</option>)}
      </select></label>}</FacultyData>
      <label>PDF brief (optional)<input type="file" name="brief" accept="application/pdf"/></label></>}
      <p>Enrolled students see published work at its start time. Marks and feedback stay private until released.</p>
      <div className="faculty-actions"><button type="submit">{draft?"Save draft":"Save changes"}</button>
        {draft&&<button type="submit" value="publish">Publish</button>}
        {a&&<button type="button" onClick={()=>{if(confirm(draft?"Delete this draft?":"Close this assignment?"))void run(async()=>{
          await api(path+(draft?"":"/close"),draft?"DELETE":"POST");change(false);router.push("/faculty/assignments")
        })}}>{draft?"Delete draft":"Close assignment"}</button>}
        {draft&&a?.brief_available&&<button type="button" onClick={()=>void run(async()=>setWork(await api<Work>(path+"/brief","DELETE")))}>Remove brief</button>}
      </div>
    </fieldset>
    {a?.brief_available&&<button type="button" onClick={()=>void run(()=>facultyPdf(path+"/brief"))}>Download brief</button>}
  </form>
}

export function Assessments(){
  return <FacultyData load={facultyCourses}>{courses=>courses.length?<ExamList courses={courses}/>:<p>No assigned courses.</p>}</FacultyData>
}

function ExamList({courses}:{courses:Courses}){
  const [course,choose]=useState(courses[0].offering_id);
  const [dirty,change]=useState(false);
  useWarnOnLeave(dirty);
  const [revision,reload]=useState(0);
  const {run,busy,notice}=useAction();
  const path="courses/"+course+"/assessments";
  const load=useCallback(()=>api<Schema["FacultyAssessments"]>(path),[path]);
  return <section className="coursework"><h1>Grading</h1>
    <Selector courses={courses} value={course} choose={id=>{if(!dirty||confirm("Discard the assessment draft?")){change(false);choose(id)}}}/>{notice}
    <FacultyData key={course+revision} load={load}>{data=><>
      {!data.items.length?<p>No assessments yet.</p>:<CourseTable title="Assessments"
        columns={["Assessment","Category","Total","Weight","Marks entered","Results","Actions"]}
        rows={data.items.map(e=>({id:e.id,cells:[
          <Link key="exam" href={"/faculty/grading/"+e.id}>{e.name}</Link>,e.category,e.total_marks,e.weight+"%",e.entered,
          e.published?"Published":"Private",!data.read_only&&!e.entered?<button disabled={busy} key="delete" onClick={()=>{
            if(confirm("Delete this assessment?"))void run(async()=>{await api("assessments/"+e.id,"DELETE");reload(revision+1)})
          }}>Delete</button>:"—"]}))}/>}
      {!data.read_only&&<form className="panel" onChange={()=>change(true)} onSubmit={event=>{
        event.preventDefault();
        const fields=Object.fromEntries(new FormData(event.currentTarget));
        void run(async()=>{await api(path,"POST",fields);change(false);reload(revision+1)})
      }}><h2>New assessment</h2>
        <div className="faculty-grid">
          <label>Name<input required name="name" maxLength={160}/></label>
          <label>Category<input required name="category" maxLength={80}/></label>
          <label>Total marks<input required name="total_marks" type="number" min=".01" step=".01"/></label>
          <label>Weight (%)<input required name="weight" type="number" min="0" max="100" step=".01"/></label>
        </div><button disabled={busy}>Create assessment</button>
      </form>}
    </>}</FacultyData></section>
}

export function Submissions(){
  const {id}=useParams<{id:string}>();
  return <GridPage path={"assignments/"+id} work/>
}

export function Marks(){
  const {assessment_id}=useParams<{assessment_id:string}>();
  return <GridPage path={"assessments/"+assessment_id} work={false}/>
}

function GridPage({path,work}:{path:string;work:boolean}){
  const [revision,reload]=useState(0);
  const load=useCallback(async()=>{
    const data=await api<Grid>(path+(work?"/submissions":"/marks"));
    if(!work)data.preview=(await api<Schema["CoursePreview"]>(path+"/preview")).items;
    return data
  },[path,work]);
  return <FacultyData key={path+revision} load={load}>{data=>
    <MarksGrid data={data} path={path} reload={()=>reload(revision+1)}/>}</FacultyData>
}

export function MarksGrid({data,path,reload}:{data:Grid;path:string;reload:()=>void}){
  const [edits,edit]=useState<Record<string,Row>>({});
  const [reason,explain]=useState("");
  const {busy,notice,run}=useAction();
  const dirty=Object.keys(edits).length>0;
  useWarnOnLeave(dirty);
  const a=data.assignment;
  const max=Number(a?.total_marks??data.assessment?.total_marks);
  const locked=busy||data.read_only||Boolean(a&&!data.review_open);
  const rows=data.items.map(row=>edits[row.enrollment_id]??row);
  const missing=rows.filter(r=>(!a||r.submission_id)&&!r.absent&&!r.marks).length;
  const ungraded=data.items.filter(r=>r.status==="submitted").length;
  const published=data.assessment?.published||data.items.some(r=>r.published);
  const invalid=(r:Row)=>!r.absent&&(!r.marks||!/^\d+(\.\d{1,2})?$/.test(r.marks)||Number(r.marks)>max);
  function save(selected:Row[]){
    void run(async()=>{
      const payload=selected.map(r=>a?{submission_id:r.submission_id,marks:r.marks,feedback:r.feedback,reason:reason||undefined,version:r.version}:
        {enrollment_id:r.enrollment_id,marks:r.absent?null:r.marks,absent:r.absent,version:r.version});
      await api(path+(a?"/grades":"/marks"),"PUT",{rows:payload,...(!a&&reason?{reason}:{})});
      reload()
    })
  }
  function release(show:boolean){
    const partial=Boolean(a&&show&&ungraded);
    if(!confirm(!show?"Hide marks and feedback from students?":partial?
      "Publish graded work while "+ungraded+" submissions remain ungraded?":"Make saved marks and feedback visible to students?"))return;
    void run(async()=>{await api(path+(a?"/grades":"")+(show?"/publish":"/unpublish"),"POST",partial?{allow_partial:true}:undefined);reload()})
  }
  return <section className="coursework"><p className="eyebrow">{a?"Submissions":"Assessment marks"}</p>
    <h1>{a?.title??data.assessment?.name}</h1>
    <p>Out of {max} · {a?data.items.filter(r=>r.status==="graded").length+" graded · "+ungraded+" ungraded":missing+" missing marks"} · {published?"Published":"Private"}</p>
    {a&&!data.review_open&&<p>PDF review and grading open at the deadline.</p>}
    {data.assignment_id&&<Link href={"/faculty/assignments/"+data.assignment_id+"/submissions"}>Grade linked submissions</Link>}
    {!a&&<p>Preview uses saved marks. It requires all marks or absences and 100% total weight.</p>}
    {published&&<label>Reason for correcting published marks<input value={reason} onChange={e=>explain(e.target.value)} maxLength={500}/></label>}
    {notice}
    {!rows.length?<p>No enrolled students.</p>:<>
      <div className="faculty-actions">
        <button disabled={locked||!dirty||Object.values(edits).some(invalid)} onClick={()=>save(Object.values(edits))}>Save marks</button>
        <button disabled={locked||dirty||(!a&&missing>0)} onClick={()=>release(true)}>{a?"Publish grades":"Publish results"}</button>
        {published&&<button disabled={locked||dirty} onClick={()=>release(false)}>Unpublish</button>}
      </div>
      <div className="grade-grid" onKeyDown={event=>{
        if(event.key!=="Enter"||!(event.target instanceof HTMLInputElement))return;
        const inputs=Array.from(event.currentTarget.querySelectorAll<HTMLInputElement>("input[type=number]:enabled"));
        const index=inputs.indexOf(event.target);
        if(index>=0){event.preventDefault();inputs[index+(event.shiftKey?-1:1)]?.focus()}
      }}>
      {rows.map(r=>{
        const id=r.enrollment_id;
        const preview=data.preview?.find(p=>p.enrollment_id===id);
        const update=(change:Partial<Row>)=>edit({...edits,[id]:{...r,...change}});
        return <article className="panel grade-row" key={id}>
          <div><h2>{r.name}</h2><p>{r.registration_number}</p>
          {a&&<p>{r.status?.replace("_"," ")} {r.submitted_at&&new Date(r.submitted_at).toLocaleString()}</p>}
          {a&&r.submission_id&&<button disabled={!data.review_open} onClick={()=>void run(()=>facultyPdf(path+"/submissions/"+r.submission_id+"/file"))}>Download PDF</button>}</div>
          {(!a||r.submission_id)&&<><div>
            <label>Marks for {r.registration_number}<input type="number" step=".01" min="0" max={max}
              value={r.marks??""} disabled={locked||r.absent||!!data.assignment_id} onChange={e=>update({marks:e.target.value})}/></label>
            {edits[id]&&invalid(r)&&<small role="alert">Enter 0 to {max} with up to two decimal places.</small>}
            {!a&&<label><input type="checkbox" checked={!!r.absent} disabled={locked||Boolean(data.assignment_id&&!r.can_mark_absent)}
              onChange={e=>update({absent:e.target.checked,marks:null})}/> Absent</label>}</div>
            {a?<div><label>Feedback for {r.registration_number}<textarea disabled={locked} maxLength={2000} value={r.feedback??""}
              onChange={e=>update({feedback:e.target.value})}/></label>
              <button disabled={locked||!edits[id]||invalid(r)||Object.keys(edits).length>1} onClick={()=>save([r])}>Save grade</button></div>:
              <p>Preview · {preview?.total==null?"Incomplete":preview.total+"% · "+preview.letter_grade+" · "+preview.grade_points+" points"}</p>}</>}
        </article>
      })}</div>
    </>}
  </section>
}

