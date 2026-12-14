import { useState, type FormEvent } from "react";
import { api, ApiError } from "../api";
import { validateEmail, validatePassword } from "../authValidation";
interface Props { onAuthenticated:(token:string)=>void; }
export function AuthForm({onAuthenticated}:Props){
 const [mode,setMode]=useState<"login"|"register">("login");
 const [email,setEmail]=useState("");const [password,setPassword]=useState("");
 const [showPassword,setShowPassword]=useState(false);const [error,setError]=useState("");
 const [fieldErrors,setFieldErrors]=useState<{email?:string;password?:string}>({});const [busy,setBusy]=useState(false);
 function switchMode(next:"login"|"register"){setMode(next);setError("");setFieldErrors({});setPassword("");}
 async function submit(event:FormEvent){
  event.preventDefault();const normalizedEmail=email.trim().toLowerCase();const nextErrors:{email?:string;password?:string}={};
  const emailError=validateEmail(normalizedEmail);if(emailError)nextErrors.email=emailError;
  if(!password)nextErrors.password="Enter your password.";
  else if(mode==="register"){const passwordError=validatePassword(password);if(passwordError)nextErrors.password=passwordError;}
  else if(password.length>128)nextErrors.password="Password must be 128 characters or fewer.";
  setFieldErrors(nextErrors);setError("");if(Object.keys(nextErrors).length)return;
  setBusy(true);
  try{const result=mode==="login"?await api.login(normalizedEmail,password):await api.register(normalizedEmail,password);onAuthenticated(result.accessToken);}
  catch(err){setError(err instanceof ApiError?err.message:"Authentication failed. Please try again.");}
  finally{setBusy(false);}
 }
 const passwordError=mode==="register"?validatePassword(password):null;
 return <main className="auth-shell">
  <section className="auth-story"><div className="brand-mark">✓</div><p className="eyebrow auth-eyebrow">A CLEARER WAY TO WORK</p><h1>Make space for<br/><span>what matters.</span></h1><p className="auth-intro">Plan your day, track your progress, and turn the things you need to do into things you've done.</p><div className="auth-points"><p><span>✓</span> Keep every task in one place</p><p><span>✓</span> See your progress at a glance</p><p><span>✓</span> Focus on your next best step</p></div><span className="auth-decoration auth-decoration-one"/><span className="auth-decoration auth-decoration-two"/></section>
  <section className="auth-side"><form className="auth-card" onSubmit={submit} noValidate>
   <div className="auth-card-heading"><p className="eyebrow">{mode==="login"?"WELCOME BACK":"GET STARTED"}</p><h2>{mode==="login"?"Sign in to your account":"Create your account"}</h2><p>{mode==="login"?"Pick up right where you left off.":"A few details and you're ready to go."}</p></div>
   <label className="auth-field"><span>Email address</span><input type="email" autoComplete="email" autoFocus placeholder="you@example.com" value={email} maxLength={254} aria-invalid={Boolean(fieldErrors.email)} aria-describedby={fieldErrors.email?"email-error":"email-hint"} onChange={e=>{setEmail(e.target.value);setFieldErrors(current=>({...current,email:undefined}));}}/>{fieldErrors.email?<small className="field-error" id="email-error">{fieldErrors.email}</small>:<small className="field-hint" id="email-hint">Use a valid email address.</small>}</label>
   <label className="auth-field"><span>Password</span><div className="password-wrap"><input type={showPassword?"text":"password"} autoComplete={mode==="login"?"current-password":"new-password"} placeholder={mode==="login"?"Enter your password":"Create a strong password"} value={password} maxLength={128} aria-invalid={Boolean(fieldErrors.password)} aria-describedby={fieldErrors.password?"password-error":"password-hint"} onChange={e=>{setPassword(e.target.value);setFieldErrors(current=>({...current,password:undefined}));}}/><button className="password-toggle" type="button" onClick={()=>setShowPassword(value=>!value)} aria-label={showPassword?"Hide password":"Show password"}>{showPassword?"Hide":"Show"}</button></div>{fieldErrors.password?<small className="field-error" id="password-error">{fieldErrors.password}</small>:<small className="field-hint" id="password-hint">{mode==="register"?"At least 8 characters, including a letter and a number.":"Enter the password for your account."}</small>}{mode==="register"&&password.length>0&&<div className={passwordError?"password-meter weak":"password-meter strong"}><span/>{passwordError?"Password needs a little more strength":"Password meets the requirements"}</div>}</label>
   {error&&<p className="auth-error" role="alert">{error}</p>}<button className="btn auth-submit" type="submit" disabled={busy}>{busy?"Please wait…":mode==="login"?"Sign in":"Create account"}<span>→</span></button>
   <p className="auth-switch">{mode==="login"?"Don't have an account?":"Already have an account?"}<button type="button" onClick={()=>switchMode(mode==="login"?"register":"login")}>{mode==="login"?"Create one":"Sign in"}</button></p><p className="auth-footnote">Your tasks stay private to your account.</p>
  </form></section>
 </main>;
}
