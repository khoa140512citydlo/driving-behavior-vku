import {useCallback,useSyncExternalStore,type SetStateAction} from 'react'

// Per-tab state. Compact primitives only, no recorded signals in browser storage.
const prefix='db22.qmv1.'
const cache=new Map<string,string>()
const listeners=new Set<()=>void>()
function subscribe(fn:()=>void){listeners.add(fn);return ()=>{listeners.delete(fn)}}
function raw(key:string){
  if(!cache.has(key)){
    try{cache.set(key,sessionStorage.getItem(prefix+key)??'')}catch{cache.set(key,'')}
  }
  return cache.get(key)!
}
function parse<T>(source:string,fallback:T):T {
  if(source)try{
    const value=JSON.parse(source)
    if(typeof value===typeof fallback&&value!==null)return value
  }catch{/* Corrupt preferences cannot block opening an offline bundle. */}
  return fallback
}
export function preference<T>(key:string,fallback:T){return parse(raw(key),fallback)}
export function persist<T>(key:string,value:T){
  const v=JSON.stringify(value)
  if(v===raw(key))return
  cache.set(key,v)
  try{sessionStorage.setItem(prefix+key,v)}catch{/* Keep memory fallback. */}
  listeners.forEach(f=>f())
}
export function usePreference<T>(key:string,initial:T){
  const v=useSyncExternalStore(subscribe,()=>raw(key))
  const set=useCallback((action:SetStateAction<T>)=>{
    persist(key,typeof action==='function'?(action as (old:T)=>T)(preference(key,initial)):action)
  },[key,initial])
  return [parse(v,initial),set] as const
}
