export const API_BASE = import.meta.env.VITE_API_BASE || '/api'
export async function api(path, options = {}) {
  const headers = new Headers(options.headers || {})
  let body = options.body
  if (body && !(body instanceof FormData)) {
    headers.set('Content-Type','application/json')
    body = JSON.stringify(body)
  }
  const response = await fetch(API_BASE+path, {...options,headers,body,credentials:'include'})
  const raw = await response.text()
  let data
  try { data = JSON.parse(raw) } catch { data = raw }
  if (!response.ok) {
    const detail = data?.detail
    const msg = Array.isArray(detail) ? detail.map(x=>x.msg).join('; ') : typeof detail==='string' ? detail : response.status===502 ? 'Backend unavailable. Start FastAPI.' : 'Request failed ('+response.status+')'
    const error = new Error(msg); error.status=response.status; throw error
  }
  return data
}
export const post=(path,body)=>api(path,{method:'POST',body})
export const upload=(file)=>{const form=new FormData();form.append('file',file);return api('/documents',{method:'POST',body:form})}
export const terminal = new Set(['completed','partial','failed','cancelled','interrupted'])
