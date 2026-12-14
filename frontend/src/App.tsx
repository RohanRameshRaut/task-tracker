import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, setAccessToken, type ListParams } from "./api";
import { AuthForm } from "./components/AuthForm";
import { TaskCard } from "./components/TaskCard";
import { TaskForm } from "./components/TaskForm";
import { STATUS_LABEL, type Status, type Task, type TaskInput } from "./types";

const PAGE_SIZE=25;
const SORTS: Record<string,{label:string;params:Pick<ListParams,"sortBy"|"order">}> = {
 newest:{label:"Newest first",params:{}},dueAsc:{label:"Due soonest",params:{sortBy:"dueDate",order:"asc"}},
 dueDesc:{label:"Due latest",params:{sortBy:"dueDate",order:"desc"}},prioHigh:{label:"Highest priority",params:{sortBy:"priority",order:"desc"}},
 prioLow:{label:"Lowest priority",params:{sortBy:"priority",order:"asc"}},
};
type Editing={task:Task|null}|null;

export default function App() {
 const [token,setToken]=useState<string|null>(()=>sessionStorage.getItem("task_token"));
 const [user,setUser]=useState<{id:number;email:string}|null>(null);
 const [tasks,setTasks]=useState<Task[]>([]);
 const [total,setTotal]=useState(0);
 const [offset,setOffset]=useState(0);
 const [filter,setFilter]=useState<Status|"all">("all");
 const [sort,setSort]=useState("newest");
 const [search,setSearch]=useState("");
 const [query,setQuery]=useState("");
 const [loading,setLoading]=useState(true);
 const [error,setError]=useState<string|null>(null);
 const [editing,setEditing]=useState<Editing>(null);
 const latest=useRef(0);

 useEffect(()=>{const timer=setTimeout(()=>{setOffset(0);setQuery(search.trim());},300);return()=>clearTimeout(timer);},[search]);
 useEffect(()=>{if(!token){setUser(null);setLoading(false);return;}setAccessToken(token);sessionStorage.setItem("task_token",token);api.me().then(setUser).catch(()=>{sessionStorage.removeItem("task_token");setAccessToken(null);setToken(null);});},[token]);

 const load=useCallback(async()=>{
  if(!token)return;
  const id=++latest.current;
  try{
   const data=await api.list({status:filter==="all"?undefined:filter,q:query||undefined,...SORTS[sort].params,limit:PAGE_SIZE,offset});
   if(id!==latest.current)return;
   setTasks(data.items);setTotal(data.total);setError(null);
  }catch(e){if(id!==latest.current)return;setError(e instanceof ApiError?e.message:"Couldn't load tasks.");}
  finally{if(id===latest.current)setLoading(false);}
 },[token,filter,sort,query,offset]);
 useEffect(()=>{if(user)load();},[user,load]);

 async function run(action:()=>Promise<unknown>){try{await action();await load();}catch(e){setError(e instanceof ApiError?e.message:"That didn't work. Try again.");}}
 const save=async(input:TaskInput)=>{if(editing?.task)await api.update(editing.task.id,input);else await api.create(input);setEditing(null);await load();};
 if(!token||!user)return <AuthForm onAuthenticated={t=>{setAccessToken(t);setToken(t);}}/>;

 return <div className="app">
  <header className="top"><div><h1>Tasks</h1><small>Signed in as {user.email}</small></div><div className="card-buttons"><button className="btn" onClick={()=>setEditing({task:null})}>New task</button><button className="link" onClick={()=>{sessionStorage.removeItem("task_token");setAccessToken(null);setToken(null);}}>Sign out</button></div></header>
  <input type="search" className="search" placeholder="Search title or description…" aria-label="Search tasks" maxLength={100} value={search} onChange={e=>setSearch(e.target.value)}/>
  <div className="toolbar"><div className="filters" role="group" aria-label="Filter by status">{(["all","todo","in_progress","done"] as const).map(f=><button key={f} className="chip" aria-pressed={filter===f} onClick={()=>{setOffset(0);setFilter(f);}}>{f==="all"?"All":STATUS_LABEL[f]}</button>)}</div><label className="sort">Sort<select value={sort} onChange={e=>{setOffset(0);setSort(e.target.value);}}>{Object.entries(SORTS).map(([key,s])=><option key={key} value={key}>{s.label}</option>)}</select></label></div>
  {error&&<p className="banner" role="alert">{error}</p>}
  {loading?<p className="empty">Loading tasks…</p>:tasks.length===0?<p className="empty">{query?`No tasks match "${query}".`:filter==="all"?"No tasks yet. Add your first one.":`Nothing marked "${STATUS_LABEL[filter]}".`}</p>:<ul className="list">{tasks.map(t=><TaskCard key={t.id} task={t} onStatus={(task,status)=>run(()=>api.update(task.id,{status}))} onEdit={task=>setEditing({task})} onDelete={task=>window.confirm(`Delete "${task.title}"?`)&&run(()=>api.remove(task.id))}/>)}</ul>}
  <nav className="toolbar" aria-label="Task pages"><span>{total===0?0:offset+1}–{Math.min(offset+tasks.length,total)} of {total}</span><div className="card-buttons"><button className="btn btn-quiet" disabled={offset===0||loading} onClick={()=>setOffset(Math.max(0,offset-PAGE_SIZE))}>Previous</button><button className="btn btn-quiet" disabled={offset+PAGE_SIZE>=total||loading} onClick={()=>setOffset(offset+PAGE_SIZE)}>Next</button></div></nav>
  {editing&&<TaskForm task={editing.task} onSave={save} onClose={()=>setEditing(null)}/>}
 </div>;
}
