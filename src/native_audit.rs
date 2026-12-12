//! Bounded report generation for native desktop integration. No I/O.
use crate::{audit,csv,jsonl,rules::Policy};
use serde_json::{json,Value};

const MAX_INPUT:usize=64*1024;
const MAX_FINDINGS:usize=50_000;
const MAX_REPORT:usize=8*1024*1024;
const REJECTED:&str="native audit rejected";

pub fn report(mode:&str,source:&str,schema:Option<&str>)->Result<Value,&'static str>{
    if source.len()>MAX_INPUT || schema.is_some_and(|s|s.len()>8192){return Err(REJECTED);}
    let mut output=String::new();
    let mut count=0usize;
    let mut emit=|value:Value|->Result<(),&'static str>{
        let line=serde_json::to_string(&value).map_err(|_|REJECTED)?;
        if count==MAX_FINDINGS || line.len()+1>MAX_REPORT-output.len(){return Err(REJECTED);}
        count+=1;
        output.push_str(&line);
        output.push('\n');
        Ok(())
    };
    match mode {
        "text" if schema.is_none()=>{
            for (i,line) in source.split_inclusive('\n').enumerate(){
                for f in audit(line){
                    emit(json!({"schema_version":1,"line":i+1,"byte_offset":f.byte_offset,"code":f.code}))?;
                }
            }
        }
        "jsonl" if schema.is_none()=>{
            for (i,line) in source.split_inclusive('\n').enumerate(){
                for f in jsonl::audit_json_record(line).map_err(|_|REJECTED)?{
                    emit(json!({"schema_version":1,"record":i+1,"string_index":f.string_index,"kind":f.kind,"byte_offset":f.byte_offset,"code":f.code}))?;
                }
            }
        }
        "csv"|"typed-csv"=>{
            let policies=match(mode,schema){
                ("csv",None)=>None,
                ("typed-csv",Some(spec))=>{
                    Some(spec.split(',').map(Policy::parse).collect::<Option<Vec<_>>>()
                        .filter(|p|!p.is_empty()&&p.len()<=csv::MAX_COLUMNS).ok_or(REJECTED)?)
                }
                _=>return Err(REJECTED),
            };
            let mut reader=source.as_bytes();
            let mut width=policies.as_ref().map(Vec::len);
            let mut record=0usize;
            while let Some(fields)=csv::read_record(&mut reader).map_err(|_|REJECTED)?{
                record+=1;
                if fields.len()!=*width.get_or_insert(fields.len()){return Err(REJECTED);}
                for (i,field) in fields.iter().enumerate(){
                    if let Some(code)=policies.as_ref().and_then(|p|p[i].check(field)){
                        emit(json!({"schema_version":1,"record":record,"column":i+1,"byte_offset":0,"code":code}))?;
                    }
                    for f in audit(field){
                        emit(json!({"schema_version":1,"record":record,"column":i+1,"byte_offset":f.byte_offset,"code":f.code}))?;
                    }
                }
            }
        }
        _=>return Err(REJECTED),
    }
    Ok(json!({"exit":if count==0{0}else{1},"report":output}))
}

#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn exact_text_coordinates(){
        let r=report("text","safe\nعلي-private\n",None).unwrap();
        assert_eq!(r["exit"],1);
        let s=r["report"].as_str().unwrap();
        assert!(!s.contains("private"));
        assert_eq!(serde_json::from_str::<Value>(s).unwrap(),json!({"schema_version":1,"line":2,"byte_offset":4,"code":"unicode.arabic-letter"}));
        assert_eq!(report("text","علی",None).unwrap()["exit"],0);
    }
    #[test]
    fn exact_csv_and_jsonl_coordinates(){
        let r=report("typed-csv","علي,1.25\n",Some("text,toman")).unwrap();
        let rows:Vec<Value>=r["report"].as_str().unwrap().lines().map(|l|serde_json::from_str(l).unwrap()).collect();
        assert_eq!(rows.len(),2);
        assert_eq!(rows[1],json!({"schema_version":1,"record":1,"column":2,"byte_offset":0,"code":"schema.money"}));
        let j=report("jsonl","{\"ك\":\"علي\"}\n",None).unwrap();
        let rows:Vec<Value>=j["report"].as_str().unwrap().lines().map(|l|serde_json::from_str(l).unwrap()).collect();
        assert_eq!(rows[0]["kind"],"key");assert_eq!(rows[1]["string_index"],2);
        assert_eq!(report("csv","a,b\nc,d\n",None).unwrap()["exit"],0);
    }
    #[test]
    fn fails_closed_without_partial_report(){
        for (mode,source,schema) in [
            ("csv","علي,1\nbad\n",None),("jsonl","{\"ك\":\"safe\"}\n{\"x\":1,\"x\":2}",None),
            ("typed-csv","1",Some("unknown")),("text","abc",Some("text")),("shell","whoami",None)
        ]{assert_eq!(report(mode,source,schema),Err(REJECTED));}
        assert!(report("text",&"x".repeat(MAX_INPUT+1),None).is_err());
    }
}
