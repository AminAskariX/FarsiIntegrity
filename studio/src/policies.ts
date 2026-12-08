// The exact positional policy vocabulary supported by the Rust CSV CLI.
export const KINDS=['text','id','integer','decimal','mobile','rial','toman','jalali'] as const
export type Kind=typeof KINDS[number]
export type Policy={kind:Kind;required:boolean}
export function serializePolicies(policies:readonly Policy[]):string {
  if(!Array.isArray(policies)||policies.length<1||policies.length>1024)throw new Error('invalid policy count')
  return policies.map(p=>{
    if(!p||!(KINDS as readonly string[]).includes(p.kind)||typeof p.required!=='boolean')throw new Error('invalid policy')
    return p.kind+(p.required?'':'?')
  }).join(',')
}
export function csvArguments(policies:readonly Policy[]):string[]{
  return ['audit-csv','--schema',serializePolicies(policies)]
}
