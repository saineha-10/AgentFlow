import React,{useEffect,useState} from 'react'
import {api,post} from './services/api'
import {Icon} from './components/icons'
import {go,Loading,ErrorBox} from './components/ui'
import AuthPage from './pages/auth'
import Dashboard from './pages/dashboard'
import NewWorkflow from './pages/new'
import Workflow from './pages/workflow'
import KnowledgeBase from './pages/library'
import {Agents,History,Conversations,Analytics,Settings} from './pages/other'
const menu=[['/','Dashboard','dashboard'],['/new','New workflow','plus'],['/agents','AI Agents','bot'],['/knowledge','Knowledge base','file'],['/conversations','Conversations','chat'],['/history','History','history'],['/analytics','Analytics','chart'],['/settings','Settings','settings']]
export default function App(){
 const [user,setUser]=useState(null),[boot,setBoot]=useState(true),[error,setError]=useState(''),[config,setConfig]=useState(null),[mode,setMode]=useState(null),[sidebar,setSidebar]=useState(false),[route,setRoute]=useState(location.hash.slice(1)||'/')
 useEffect(()=>{const handler=()=>{setRoute(location.hash.slice(1)||'/');setSidebar(false)};window.addEventListener('hashchange',handler);return()=>window.removeEventListener('hashchange',handler)},[])
 async function bootstrap(){setBoot(true);setError('');try{const h=await api('/health');setMode(h.mode);try{setUser(await api('/auth/me'))}catch(e){if(e.status!==401)throw e;setUser(null)}}catch(e){setError('Unable to connect to AgentFlow backend. Start FastAPI and retry.')}finally{setBoot(false)}}
 useEffect(()=>{bootstrap()},[])
 async function refreshConfig(){try{setConfig(await api('/config'))}catch(e){if(e.status===401)setUser(null);else setConfig(null)}}
 useEffect(()=>{if(user)refreshConfig()},[user])
 async function logout(){try{await post('/auth/logout');setUser(null);setConfig(null);go('/')}catch(e){setError(e.message)}}
 function onAuth(u){setUser(u);go('/')}
 const [path,search]=route.split('?'),parts=path.split('/').filter(Boolean),section=parts[0]||'',params=new URLSearchParams(search||'')
 if(boot)return <div className="boot"><img src="/favicon.svg"/><Loading/></div>
 if(!user&&error)return <div className="boot"><img src="/favicon.svg"/><ErrorBox message={error} onRetry={bootstrap}/></div>
 if(!user)return <AuthPage onAuth={onAuth} mode={mode}/>
 const active=section==='workflow'?'/new':section?'/'+section:'/'
 const crumb=section==='workflow'?'Workflow details':menu.find(m=>m[0]===active)?.[1]||'Workspace'
 let page
 switch(section){
 case '':page=<Dashboard config={config}/>;break
 case 'new':page=<NewWorkflow key={route} config={config} conversationId={params.get('conversation')}/>;break
 case 'workflow':page=<Workflow key={parts[1]} id={parts[1]}/>;break
 case 'agents':page=<Agents config={config}/>;break
 case 'knowledge':page=<KnowledgeBase/>;break
 case 'conversations':page=<Conversations id={parts[1]}/>;break
 case 'history':page=<History/>;break
 case 'analytics':page=<Analytics/>;break
 case 'settings':page=<Settings config={config} user={user} onRefresh={refreshConfig}/>;break
 default:page=<div className="empty">Page not found. <a href="#/">Go to dashboard</a></div>
 }
 return <div className="app-shell"><aside className={'sidebar '+(sidebar?'open':'')}><a className="brand" href="#/"><img src="/favicon.svg"/><div><strong>AgentFlow</strong><small>AI workspace</small></div></a><nav aria-label="Workspace"><div className="nav-label">WORKSPACE</div>{menu.map(([link,label,icon])=><a key={link} href={'#'+link} className={active===link?'active':''} aria-current={active===link?'page':undefined}><Icon name={icon}/>{label}</a>)}</nav><div className="sidebar-bottom"><div className="model-state"><span><i className={'dot '+(config?.model_ready?'green':'amber')}/>{config?.mode==='demo'?'Demo fixture':config?.model_ready?'Ollama connected':'Model not ready'}</span><small>{config?.mode==='demo'?'Ephemeral storage':'Local LLM runtime'}</small></div><div className="account"><span className="avatar">{user.name[0].toUpperCase()}</span><div><strong>{user.name}</strong><small>Local workspace</small></div><button aria-label="Sign out" title="Sign out" onClick={logout}><Icon name="logout"/></button></div></div></aside>{sidebar&&<button aria-label="Close menu" className="mobile-backdrop" onClick={()=>setSidebar(false)}/>}<div className="main-shell"><header className="topbar"><button className="mobile-menu" aria-label="Open menu" onClick={()=>setSidebar(true)}><Icon name="menu"/></button><div className="breadcrumbs"><span>Workspace</span><Icon name="chevron" size={14}/><strong>{crumb}</strong></div><div className="top-status">{(config?.mode||mode)==='demo'&&<span className="demo-label">DEMO MODE</span>}<i className={'dot '+(config?.model_ready?'green':'amber')}/><span>{config?.mode==='demo'?'Fixture engine':config?.model_ready?'Local model ready':'Check model'}</span></div></header><main className="content"><ErrorBox message={error}/>{page}</main></div></div>
}
