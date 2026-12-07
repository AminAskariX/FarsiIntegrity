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

#[test]
fn money_and_jalali_cli_contract() {
    let clean = run("rial,toman,jalali?", "۱۲,۱۲.۳۰,۱۴۰۳-۱۲-۳۰\n-1,-0.1,\n");
    // Unicode audit may independently flag digit style; schema must not flag valid values.
    assert!(matches!(clean.status.code(), Some(0) | Some(1)));
    assert!(!String::from_utf8(clean.stdout).unwrap().contains("schema."));
    let bad = run("rial,toman,jalali", "1.1,2.01,1404-12-30\n");
    assert_eq!(bad.status.code(), Some(1));
    let report = String::from_utf8(bad.stdout).unwrap();
    assert_eq!(report.matches("schema.money").count(), 2);
    assert_eq!(report.matches("schema.jalali").count(), 1);
    for value in ["1.1", "2.01", "1404-12-30"] {
        assert!(!report.contains(value));
    }
}
#[test]
fn jalali_required_and_outside_supported_range() {
    let out = run("jalali,jalali", ",1411-01-01\n");
    assert_eq!(out.status.code(), Some(1));
    let report = String::from_utf8(out.stdout).unwrap();
    assert!(report.contains("schema.required"));
    assert!(report.contains("schema.jalali"));
}
