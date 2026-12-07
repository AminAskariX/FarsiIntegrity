use std::io::Write;
use std::process::{Command, Stdio};
fn run(schema: &str, data: &str) -> std::process::Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .args(["audit-csv", "--schema", schema])
        .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
    child.stdin.take().unwrap().write_all(data.as_bytes()).unwrap();
    child.wait_with_output().unwrap()
}
#[test] fn typed_private_report() {
    let out = run("id,decimal?,mobile", "۰۰۱,,۰۹۱۲۱۲۳۴۵۶۷\n002,secret,123\n");
    assert_eq!(out.status.code(), Some(1));
    let s = String::from_utf8(out.stdout).unwrap();
    assert!(s.contains("schema.decimal") && s.contains("schema.mobile"));
    assert!(!s.contains("secret") && !s.contains("123"));
}
#[test] fn schema_width_and_invalid_policy() {
    assert_eq!(run("id,text", "001\n").status.code(), Some(2));
    assert_eq!(run("unknown", "").status.code(), Some(2));
    assert_eq!(run("id,decimal?", "001,\n").status.code(), Some(0));
}
