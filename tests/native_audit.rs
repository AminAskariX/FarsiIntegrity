use std::{io::Write,process::{Command,Stdio}};
use serde_json::Value;

#[test]
fn bounded_native_reports_match_cli() {
    for (mode,source,schema,args) in [
        ("text","safe\r\nعلي ١‌\nك",None,vec!["audit","--jsonl"]),
        ("csv","\"علي,\nك\",001\r\nsafe,002",None,vec!["audit-csv"]),
        ("typed-csv","علي,1.25\nsafe,10",Some("text,toman"),vec!["audit-csv","--schema","text,toman"]),
        ("jsonl","{\"ك\":\"علي\"}\n{\"safe\":true}",None,vec!["audit-jsonl"])
    ] {
        let native=farsiintegrity::native_audit::report(mode,source,schema).unwrap();
        let mut child=Command::new(env!("CARGO_BIN_EXE_farsiintegrity")).args(args)
            .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().unwrap();
        child.stdin.take().unwrap().write_all(source.as_bytes()).unwrap();
        let out=child.wait_with_output().unwrap();
        assert_eq!(native["exit"].as_i64().unwrap(),i64::from(out.status.code().unwrap()));
        let cli:Vec<Value>=String::from_utf8(out.stdout).unwrap().lines().map(|l|serde_json::from_str(l).unwrap()).collect();
        let local:Vec<Value>=native["report"].as_str().unwrap().lines().map(|l|serde_json::from_str(l).unwrap()).collect();
        assert_eq!(cli,local);
    }
}
