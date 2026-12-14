import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, setAccessToken, type ListParams } from "./api";
import { AuthForm } from "./components/AuthForm";
import { TaskCard } from "./components/TaskCard";
import { TaskForm } from "./components/TaskForm";
import { STATUS_LABEL, type Status, type Task, type TaskInput } from "./types";
const PAGE_SIZE=25;
const SORTS:Record<string,{label:string;params:Pick<ListParams,"sortBy"|"order">}>={newest:{label:"Newest first",params:{}},dueAsc:{label:"Due soonest",params:{sortBy:"dueDate",order:"asc"}},dueDesc:{label:"Due latest",params:{sortBy:"dueDate",order:"desc"}},prioHigh:{label:"Highest priority",params:{sortBy:"priority",order:"desc"}},prioLow:{label:"Lowest priority",params:{sortBy:"priority",order:"asc"}}};
type Editing={task:Task|null}|null;
type TaskStats={total:number;todo:number;inProgress:number;done:number};
const EMPTY_STATS:TaskStats={total:0,todo:0,inProgress:0,done:0};
export default function App(){
 const [token,setToken]=useState<string|null>(()=>sessionStorage.getItem("task_token"));
 const [user,setUser]=useState<{id:number;email:string}|null>(null);
 const [tasks,setTasks]=useState<Task[]>([]);
 const [filteredTotal,setFilteredTotal]=useState(0);
 const [stats,setStats]=useState<TaskStats>(EMPTY_STATS);
 const [offset,setOffset]=useState(0);
 const [filter,setFilter]=useState<Status|"all">("all");
 const [sort,setSort]=useState("newest");
 const [search,setSearch]=useState("");
 const [query,setQuery]=useState("");
 const [loading,setLoading]=useState(true);
 const [statsLoading,setStatsLoading]=useState(false);
 const [error,setError]=useState<string|null>(null);
 const [editing,setEditing]=useState<Editing>(null);
 const latest=useRef(0);
 const searchPending=search.trim()!==query;
 useEffect(()=>{const timer=window.setTimeout(()=>setQuery(search.trim()),250);return()=>window.clearTimeout(timer);},[search]);
 useEffect(()=>{
  if(!token){setUser(null);setLoading(false);setStats(EMPTY_STATS);return;}
  setAccessToken(token);sessionStorage.setItem("task_token",token);
  api.me().then(setUser).catch(()=>{sessionStorage.removeItem("task_token");setAccessToken(null);setToken(null);});
 },[token]);
 const load=useCallback(async()=>{
  if(!token||searchPending){setLoading(true);latest.current+=1;return;}
  const requestId=++latest.current;setLoading(true);
  try{
   const data=await api.list({status:filter==="all"?undefined:filter,q:query||undefined,...SORTS[sort].params,limit:PAGE_SIZE,offset});
   if(requestId!==latest.current)return;
   setTasks(data.items);setFilteredTotal(data.total);setError(null);
   if(data.items.length===0&&data.total>0&&offset>=data.total)setOffset(Math.max(0,Math.floor((data.total-1)/PAGE_SIZE)*PAGE_SIZE));
  }catch(err){if(requestId!==latest.current)return;setError(err instanceof ApiError?err.message:"Couldn't load tasks.");}
  finally{if(requestId===latest.current)setLoading(false);}
 },[token,filter,sort,query,offset,searchPending]);
 const loadStats=useCallback(async()=>{
  if(!token)return;setStatsLoading(true);
  try{
   const [all,todo,inProgress,done]=await Promise.all([
    api.list({limit:1,offset:0}),api.list({status:"todo",limit:1,offset:0}),
    api.list({status:"in_progress",limit:1,offset:0}),api.list({status:"done",limit:1,offset:0})
   ]);
   setStats({total:all.total,todo:todo.total,inProgress:inProgress.total,done:done.total});
  }catch{/* Keep the last known counts visible if a refresh fails. */}
  finally{setStatsLoading(false);}
 },[token]);
 useEffect(()=>{if(user){void load();void loadStats();}},[user,load,loadStats]);
 async function refresh(){await Promise.all([load(),loadStats()]);}
 async function run(action:()=>Promise<unknown>){try{await action();await refresh();}catch(err){setError(err instanceof ApiError?err.message:"That didn't work. Try again.");}}
 const save=async(input:TaskInput)=>{if(editing?.task)await api.update(editing.task.id,input);else await api.create(input);setEditing(null);await refresh();};
 function signOut(){sessionStorage.removeItem("task_token");setAccessToken(null);setToken(null);setUser(null);setTasks([]);setStats(EMPTY_STATS);}
 if(!token||!user)return <AuthForm onAuthenticated={t=>{setAccessToken(t);setToken(t);}}/>;
 const pending=stats.todo+stats.inProgress;
 const completion=stats.total===0?0:Math.round(stats.done/stats.total*100);
 const pageStart=tasks.length===0?0:offset+1;
 const pageEnd=offset+tasks.length;
 return <main className="app dashboard">
  <header className="top app-header"><div><p className="eyebrow">YOUR WORKSPACE</p><h1>Task overview</h1><p className="welcome">Welcome back, <strong>{user.email}</strong></p></div><div className="header-actions"><button className="btn" type="button" onClick={()=>setEditing({task:null})}>＋ New task</button><button className="link signout" type="button" onClick={signOut}>Sign out</button></div></header>
  <section className="stats-section" aria-label="Task summary">
   <div className="stats-heading"><div><h2>At a glance</h2><p>All your tasks, in one place</p></div><span className="completion-label">{statsLoading?"Updating…":completion+"% completed"}</span></div>
   <div className="stats-grid">
    <article className="stat-card stat-total"><span className="stat-icon">▦</span><span className="stat-label">Total tasks</span><strong>{stats.total}</strong><small>Across your workspace</small></article>
    <article className="stat-card stat-done"><span className="stat-icon">✓</span><span className="stat-label">Done</span><strong>{stats.done}</strong><small>Successfully completed</small></article>
    <article className="stat-card stat-pending"><span className="stat-icon">◷</span><span className="stat-label">Pending</span><strong>{pending}</strong><small>Still need attention</small></article>
    <article className="stat-card stat-progress"><span className="stat-icon">↗</span><span className="stat-label">In progress</span><strong>{stats.inProgress}</strong><small>Currently underway</small></article>
    <article className="stat-card stat-todo"><span className="stat-icon">○</span><span className="stat-label">To do</span><strong>{stats.todo}</strong><small>Not started yet</small></article>
   </div>
   <div className="progress-panel"><div className="progress-copy"><span>Overall completion</span><strong>{completion}%</strong></div><div className="progress-track" role="progressbar" aria-label="Task completion" aria-valuemin={0} aria-valuemax={100} aria-valuenow={completion}><span style={{width:completion+"%"}}/></div><p>{stats.done} of {stats.total} tasks completed</p></div>
  </section>
  <section className="task-section" aria-label="Your tasks">
   <div className="section-heading"><div><h2>Your tasks</h2><p>Search, filter and keep things moving.</p></div></div>
   <input type="search" className="search" placeholder="Search by title or description…" aria-label="Search tasks" maxLength={100} value={search} onChange={e=>{setSearch(e.target.value);setOffset(0);}}/>
   <div className="toolbar"><div className="filters" role="group" aria-label="Filter by status">{(["all","todo","in_progress","done"] as const).map(status=><button key={status} type="button" className="chip" aria-pressed={filter===status} onClick={()=>{setOffset(0);setFilter(status);}}>{status==="all"?"All tasks":STATUS_LABEL[status]}</button>)}</div><label className="sort">Sort by<select value={sort} onChange={e=>{setOffset(0);setSort(e.target.value);}}>{Object.entries(SORTS).map(([key,value])=><option key={key} value={key}>{value.label}</option>)}</select></label></div>
   {error&&<p className="banner" role="alert">{error}</p>}
   {loading||searchPending?<p className="empty">Loading tasks…</p>:tasks.length===0?<p className="empty">{query?'No tasks match "'+query+'".':filter==="all"?"No tasks yet. Add your first one.":'Nothing marked "'+STATUS_LABEL[filter]+'".'}</p>:<ul className="list">{tasks.map(task=><TaskCard key={task.id} task={task} onStatus={(item,status)=>run(()=>api.update(item.id,{status}))} onEdit={item=>setEditing({task:item})} onDelete={item=>window.confirm('Delete "'+item.title+'"?')&&run(()=>api.remove(item.id))}/>)}</ul>}
   <nav className="pagination" aria-label="Task pages"><span className="page-summary">{pageStart}–{pageEnd} of {filteredTotal}</span><div className="page-actions"><button type="button" className="btn btn-quiet" disabled={offset===0||loading||searchPending} onClick={()=>setOffset(current=>Math.max(0,current-PAGE_SIZE))}>← Previous</button><span className="page-number">Page {Math.floor(offset/PAGE_SIZE)+1}</span><button type="button" className="btn btn-quiet" disabled={loading||searchPending||offset+tasks.length>=filteredTotal} onClick={()=>setOffset(current=>current+PAGE_SIZE)}>Next →</button></div></nav>
  </section>
  {editing&&<TaskForm task={editing.task} onSave={save} onClose={()=>setEditing(null)}/>}
 </main>;
}
