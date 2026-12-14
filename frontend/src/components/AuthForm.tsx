import { useState, type FormEvent } from "react";
import { api, ApiError } from "../api";

interface Props { onAuthenticated: (token: string) => void; }

export function AuthForm({ onAuthenticated }: Props) {
 const [mode,setMode]=useState<"login"|"register">("login");
 const [email,setEmail]=useState("");
 const [password,setPassword]=useState("");
 const [error,setError]=useState("");
 const [busy,setBusy]=useState(false);
 async function submit(event:FormEvent) {
  event.preventDefault();setBusy(true);setError("");
  try {
   const result=mode==="login"?await api.login(email,password):await api.register(email,password);
   onAuthenticated(result.accessToken);
  } catch(err) { setError(err instanceof ApiError?err.message:"Authentication failed."); }
  finally { setBusy(false); }
 }
 return <main className="app auth"><form className="form auth-form" onSubmit={submit}>
  <h1>Task Tracker</h1><h2>{mode==="login"?"Sign in":"Create your account"}</h2>
  <label>Email<input type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)}/></label>
  <label>Password<input type="password" autoComplete={mode==="login"?"current-password":"new-password"} minLength={8} maxLength={128} required value={password} onChange={e=>setPassword(e.target.value)}/></label>
  {error&&<p className="banner" role="alert">{error}</p>}
  <button className="btn" disabled={busy}>{busy?"Please wait…":mode==="login"?"Sign in":"Create account"}</button>
  <button type="button" className="link" onClick={()=>{setMode(mode==="login"?"register":"login");setError("");}}>{mode==="login"?"Need an account? Register":"Already registered? Sign in"}</button>
 </form></main>;
}
