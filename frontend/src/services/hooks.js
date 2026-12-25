import {useState,useEffect,useCallback} from 'react'
import {api,API_BASE,terminal} from './api'
export function useData(path){
  const [data,setData]=useState(null),[error,setError]=useState(''),[loading,setLoading]=useState(true)
  const reload=useCallback(async()=>{setError('');setLoading(true);try{setData(await api(path))}catch(e){setError(e.message)}finally{setLoading(false)}},[path])
  useEffect(()=>{let active=true;setData(null);setLoading(true);setError('');api(path).then(d=>active&&setData(d)).catch(e=>active&&setError(e.message)).finally(()=>active&&setLoading(false));return()=>{active=false}},[path])
  return {data,error,loading,reload,setData}
}
export function useWorkflow(id){
  const [data,setData]=useState(null),[error,setError]=useState(''),[loading,setLoading]=useState(true),[version,setVersion]=useState(0),[connection,setConnection]=useState('connecting')
  useEffect(()=>{
    let active=true, source, timer, polling=false
    setData(null);setError('');setLoading(true);setConnection('connecting')
    const update=d=>{if(active){setData(d);setError('');setLoading(false)}}
    const poll=async()=>{try{const d=await api('/workflows/'+id);if(!active)return;update(d);if(terminal.has(d.status)){clearInterval(timer);setConnection('complete')}}catch(e){if(active){setError(e.message);setLoading(false)}}}
    const fallback=()=>{if(!active||polling)return;polling=true;source?.close();setConnection('polling');poll();timer=setInterval(poll,1500)}
    api('/workflows/'+id).then(d=>{
      if(!active)return;update(d)
      if(terminal.has(d.status)){setConnection('complete');return}
      source=new EventSource(API_BASE+'/workflows/'+id+'/events',{withCredentials:true})
      source.onopen=()=>active&&setConnection('live')
      source.onmessage=e=>{if(!active)return;try{const d=JSON.parse(e.data);update(d);if(terminal.has(d.status)){source.close();setConnection('complete')}}catch{fallback()}}
      source.onerror=fallback
    }).catch(e=>{if(active){setLoading(false);setError(e.message)}})
    return()=>{active=false;source?.close();clearInterval(timer)}
  },[id,version])
  return {data,error,loading,connection,reload:()=>setVersion(v=>v+1)}
}
