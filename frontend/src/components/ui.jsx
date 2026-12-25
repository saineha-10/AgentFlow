import React from 'react'
import {Icon} from './icons'
export const AGENTS=[
  {key:'supervisor',name:'Supervisor',icon:'branch',role:'Workflow coordination',description:'Routes each completed stage to the next dependency-safe node. Applies revision and termination limits.'},
  {key:'planner',name:'Planner',icon:'file',role:'Task planning',description:'Transforms complex goals into a validated, ordered plan.'},
  {key:'researcher',name:'Researcher',icon:'search',role:'Knowledge retrieval',description:'Retrieves relevant document excerpts with embeddings and summarizes grounded evidence.'},
  {key:'executor',name:'Executor',icon:'bolt',role:'Task execution',description:'Produces answers or artifacts as text and requests permitted, validated Python tools.'},
  {key:'evaluator',name:'Evaluator',icon:'shield',role:'Quality review',description:'Checks the output against the goal, returns feedback, and can trigger a bounded revision.'},
]
export const go=(path)=>{window.location.hash='#'+path}
export const pretty=(key)=>String(key||'unknown').replaceAll('_',' ').replace(/^./,x=>x.toUpperCase())
export const date=(str)=>str?new Date(str).toLocaleString([], {dateStyle:'medium',timeStyle:'short'}):'—'
export const duration=(s)=>s==null?'—':s>60?Math.floor(s/60)+'m '+Math.round(s%60)+'s':s+'s'
export function Badge({status,children}){return <span className={'badge '+(status||'neutral')}><span className="badge-dot"/>{children||pretty(status)}</span>}
export function Button({icon,children,variant='',...props}){return <button className={'button '+variant} {...props}>{icon&&<Icon name={icon} size={17}/>}<span>{children}</span></button>}
export function Header({title,subtitle,actions}){return <div className="page-header"><div><h1>{title}</h1>{subtitle&&<p>{subtitle}</p>}</div>{actions&&<div className="header-actions">{actions}</div>}</div>}
export function Panel({title,subtitle,actions,children,className=''}){return <section className={'panel '+className}>{title&&<div className="panel-header"><div><h2>{title}</h2>{subtitle&&<p>{subtitle}</p>}</div>{actions}</div>}{children}</section>}
export function Empty({icon='branch',title,description,action}){return <div className="empty"><div className="empty-icon"><Icon name={icon} size={29}/></div><h3>{title}</h3><p>{description}</p>{action}</div>}
export function ErrorBox({message,onRetry}){return message?<div className="error" role="alert"><span>{message}</span>{onRetry&&<Button variant="secondary" onClick={onRetry}>Retry</Button>}</div>:null}
export function Loading(){return <div className="loading"><span className="spinner"/> Loading…</div>}
export function WorkflowTable({items=[]}){return items.length?<div className="table-wrap"><table><thead><tr><th>Workflow</th><th>Status</th><th>Duration</th><th>Updated</th><th></th></tr></thead><tbody>{items.map(w=><tr key={w._id}><td><a className="table-title" href={'#/workflow/'+w._id}>{w.goal}</a><small>WF-{w._id.slice(0,7).toUpperCase()}</small></td><td><Badge status={w.status}/></td><td>{duration(w.duration)}</td><td>{date(w.updated_at)}</td><td><a href={'#/workflow/'+w._id} aria-label="Open workflow"><Icon name="chevron"/></a></td></tr>)}</tbody></table></div>:<Empty title="No workflows yet" description="Start a workflow to see activity and results here." action={<Button icon="plus" onClick={()=>go('/new')}>Create workflow</Button>}/>}
export function TextBlock({text}){return <div className="text-block">{(text||'').split('\n').map((line,i)=>line.startsWith('#')?<h3 key={i}>{line.replace(/^#+\s*/,'')}</h3>:<p key={i}>{line||'\u00a0'}</p>)}</div>}
