const API=(import.meta.env.VITE_API_URL as string|undefined) || '/api'
let accessToken=localStorage.getItem('access_token')||''
let refreshToken=localStorage.getItem('refresh_token')||''

export function setTokens(access:string,refresh:string){accessToken=access;refreshToken=refresh;localStorage.setItem('access_token',access);localStorage.setItem('refresh_token',refresh)}
export function clearTokens(){accessToken='';refreshToken='';localStorage.removeItem('access_token');localStorage.removeItem('refresh_token')}
export function hasToken(){return Boolean(accessToken)}

async function refreshAccess(){
  if(!refreshToken) return false
  const r=await fetch(`${API}/auth/refresh`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({refresh_token:refreshToken})})
  if(!r.ok){clearTokens();return false}
  const d=await r.json(); setTokens(d.access_token,d.refresh_token); return true
}

export async function request<T>(path:string,options:RequestInit={}):Promise<T>{
  const headers=new Headers(options.headers||{})
  if(accessToken) headers.set('Authorization',`Bearer ${accessToken}`)
  if(!(options.body instanceof FormData) && options.body!==undefined) headers.set('Content-Type','application/json')
  let r=await fetch(`${API}${path}`,{...options,headers})
  if(r.status===401 && path!='/auth/login' && path!='/auth/refresh' && await refreshAccess()){
    headers.set('Authorization',`Bearer ${accessToken}`); r=await fetch(`${API}${path}`,{...options,headers})
  }
  if(!r.ok){let message=`HTTP ${r.status}`;try{const d=await r.json();message=d.detail||message}catch{};throw new Error(message)}
  if(r.status===204) return undefined as T
  return r.json()
}

export async function download(path:string,filename:string){
  const headers=new Headers(); if(accessToken) headers.set('Authorization',`Bearer ${accessToken}`)
  let r=await fetch(`${API}${path}`,{headers})
  if(r.status===401 && await refreshAccess()){headers.set('Authorization',`Bearer ${accessToken}`);r=await fetch(`${API}${path}`,{headers})}
  if(!r.ok) throw new Error(`Download failed: ${r.status}`)
  const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=filename;a.click();URL.revokeObjectURL(url)
}
