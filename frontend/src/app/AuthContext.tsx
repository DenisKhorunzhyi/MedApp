import {createContext,useContext,useEffect,useState,ReactNode} from 'react'
import {request,setTokens,clearTokens,hasToken} from '../shared/api'
import type {User} from '../shared/types'

type AuthCtx={user:User|null;loading:boolean;login:(email:string,password:string)=>Promise<void>;register:(x:{email:string,password:string;first_name:string;last_name:string})=>Promise<void>;logout:()=>void}
const Ctx=createContext<AuthCtx|null>(null)
export function AuthProvider({children}:{children:ReactNode}){
  const [user,setUser]=useState<User|null>(null);const [loading,setLoading]=useState(true)
  async function load(){try{if(hasToken())setUser(await request<User>('/auth/me'))}catch{clearTokens()}finally{setLoading(false)}}
  useEffect(()=>{void load()},[])
  async function login(email:string,password:string){const t=await request<{access_token:string;refresh_token:string}>('/auth/login',{method:'POST',body:JSON.stringify({email,password})});setTokens(t.access_token,t.refresh_token);setUser(await request<User>('/auth/me'))}
  async function register(data:{email:string,password:string;first_name:string;last_name:string}){await request('/auth/register',{method:'POST',body:JSON.stringify(data)});await login(data.email,data.password)}
  function logout(){clearTokens();setUser(null)}
  return <Ctx.Provider value={{user,loading,login,register,logout}}>{children}</Ctx.Provider>
}
export function useAuth(){const c=useContext(Ctx);if(!c)throw new Error('AuthProvider missing');return c}
