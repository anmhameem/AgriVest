import React, { useEffect, useState } from 'react'
import { Sprout, ArrowRight, Tractor, TrendingUp, ShoppingBasket, LogOut, Leaf, CircleAlert, LoaderCircle } from 'lucide-react'
import { api } from './api.js'
import Dashboard from './Dashboard.jsx'

const roles = [
  { key: 'farmer', name: 'Farmer', icon: Tractor, description: 'Manage your farming projects' },
  { key: 'investor', name: 'Investor', icon: TrendingUp, description: 'Discover and support agriculture' },
  { key: 'buyer', name: 'Buyer', icon: ShoppingBasket, description: 'Source fresh crops' },
]

function Brand() { return <div className="brand"><span className="brand-icon"><Sprout size={25} strokeWidth={1.8}/></span><span>agri<span className="brand-accent">vest.</span></span></div> }
function Field({ label, name, type='text', value, onChange, required=true, placeholder, error }) {
  return <label className="field"><span>{label}</span><input name={name} type={type} value={value ?? ''} onChange={onChange} required={required} placeholder={placeholder} className={error ? 'invalid' : ''}/>{error && <small>{Array.isArray(error) ? error.join(' ') : error}</small>}</label>
}

function AuthPage({ onLogin }) {
  const [mode,setMode]=useState('login'), [role,setRole]=useState('farmer'), [form,setForm]=useState({}), [busy,setBusy]=useState(false),[error,setError]=useState(''),[fields,setFields]=useState({}),[notice,setNotice]=useState('')
  const change=e=>setForm(old=>({...old,[e.target.name]:e.target.value}))
  const switchMode=next=>{setMode(next);setError('');setFields({});setNotice('')}
  async function submit(e){
    e.preventDefault();setBusy(true);setError('');setFields({});setNotice('')
    try {
      if(mode==='login') {const result=await api('auth/login/',{method:'POST',body:{email:form.email,password:form.password}});onLogin(result.user)}
      else {
        const payload={name:form.name,email:form.email,phone:form.phone,password:form.password,address:form.address||null,role}
        if(role==='farmer') payload.farming_experience=Number(form.farming_experience||0)
        if(role==='investor') {payload.occupation=form.occupation||null;payload.investment_preference=form.investment_preference||null}
        if(role==='buyer') payload.buyer_type=form.buyer_type
        await api('auth/register/',{method:'POST',body:payload});setMode('login');setNotice('Account created. Sign in with your new credentials.');setForm({email:form.email,password:''})
      }
    }catch(e){setError(e.message);setFields(e.fields||{})}finally{setBusy(false)}
  }
  return <main className="auth-layout">
    <aside className="auth-story"><Brand/><div className="story-content"><div className="story-mark"><Leaf size={30} strokeWidth={1.4}/></div><h1>Good things<br/>grow together.</h1><p>Connect farmers, investors and buyers in one place. Grow with a more connected agricultural economy.</p><div className="story-roles">{roles.map(r=><div key={r.key}><r.icon size={19}/><span>{r.name}s</span></div>)}</div></div><div className="field-lines" aria-hidden="true"/><span className="story-footer">AgriVest · Agricultural investment & marketplace</span></aside>
    <section className="auth-form-area"><div className="auth-form"><div className="mobile-brand"><Brand/></div><h2>{mode==='login'?'Welcome back':'Create your account'}</h2><p className="muted">{mode==='login'?'Sign in to your AgriVest account.':'Choose the role that fits your journey.'}</p>
      {mode==='register'&&<div className="role-select">{roles.map(r=><button type="button" key={r.key} onClick={()=>setRole(r.key)} className={role===r.key?'role active':'role'}><r.icon size={20}/><strong>{r.name}</strong></button>)}</div>}
      {error&&<div className="alert error"><CircleAlert size={18}/>{error}</div>}{notice&&<div className="alert success">{notice}</div>}
      <form onSubmit={submit} className="form-stack">
        {mode==='register'&&<Field label="Full name" name="name" onChange={change} value={form.name} error={fields.name} placeholder="Your full name"/>}
        <Field label="Email address" type="email" name="email" onChange={change} value={form.email} error={fields.email} placeholder="you@example.com"/>
        {mode==='register'&&<><Field label="Phone number" name="phone" onChange={change} value={form.phone} error={fields.phone} placeholder="+880…"/><Field label="Address (optional)" name="address" onChange={change} value={form.address} required={false} error={fields.address}/>{role==='farmer'&&<Field label="Farming experience (years)" type="number" name="farming_experience" onChange={change} value={form.farming_experience} required={false} error={fields.farming_experience}/>}{role==='investor'&&<><Field label="Occupation (optional)" name="occupation" required={false} onChange={change} value={form.occupation}/><Field label="Investment preference (optional)" name="investment_preference" required={false} onChange={change} value={form.investment_preference}/></>}{role==='buyer'&&<Field label="Buyer type" name="buyer_type" onChange={change} value={form.buyer_type} error={fields.buyer_type} placeholder="e.g. Retailer"/>}</>}
        <Field label="Password" type="password" name="password" onChange={change} value={form.password} error={fields.password} placeholder="Enter password"/>
        <button className="primary" disabled={busy}>{busy?<LoaderCircle className="animate-spin" size={19}/>:<>{mode==='login'?'Sign in':'Create account'}<ArrowRight size={18}/></>}</button>
      </form>
      <p className="switch-mode">{mode==='login'?"Don't have an account?":"Already registered?"} <button onClick={()=>switchMode(mode==='login'?'register':'login')}>{mode==='login'?'Create one':'Sign in'}</button></p>
      {mode==='login'&&<div className="demo-section"><span>Try a demo account</span><div className="demo-buttons">{roles.map(r=><button type="button" key={r.key} onClick={()=>{setForm({email:`${r.key}1@agrivest.test`,password:'AgriVestDemo!2026'});setError('')}}><r.icon size={16}/>{r.name}</button>)}</div></div>}
    </div></section>
  </main>
}

export default function App(){
  const [user,setUser]=useState(null),[loading,setLoading]=useState(true),[message,setMessage]=useState('')
  useEffect(()=>{api('auth/me/').then(r=>setUser(r.user)).catch(e=>{if(e.status!==401)setMessage(e.message)}).finally(()=>setLoading(false))},[])
  async function logout(){try{await api('auth/logout/',{method:'POST',body:{}});setUser(null)}catch(e){setMessage(e.message)}}
  if(loading)return <div className="loading-page"><Sprout size={32}/><LoaderCircle className="animate-spin" size={20}/></div>
  return <>{message&&<button className="global-message" onClick={()=>setMessage('')}>{message} ×</button>}{user?<Dashboard user={user} onLogout={logout}/>:<AuthPage onLogin={setUser}/>}</>
}
