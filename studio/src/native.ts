type NativeBridge={core?:{invoke?:(command:string,args:Record<string,unknown>)=>Promise<unknown>}}
export function nativeBridge(){
  const url=window.location
  if(!((url.protocol==='tauri:'&&url.hostname==='localhost')||(['http:','https:'].includes(url.protocol)&&url.hostname==='tauri.localhost'))||url.port)return null
  const bridge=(window as Window & {__TAURI__?:NativeBridge}).__TAURI__
  return typeof bridge?.core?.invoke==='function'?bridge.core.invoke:null
}
