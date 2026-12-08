use std::io::Write;
use std::process::{Command, Stdio};
fn run(input: &str) -> std::process::Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .arg("discover-csv").stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
    child.stdin.take().unwrap().write_all(input.as_bytes()).unwrap();
    child.wait_with_output().unwrap()
}
#[test]
fn profiles_without_values() {
    let o = run("۰۰۱,secret\n۱۲,\n");
    assert!(o.status.success());
    let s = String::from_utf8(o.stdout).unwrap();
    assert_eq!(s.lines().count(), 2);
    assert!(s.contains("\"column\":1,\"records\":2,\"empty\":0,\"digit_only\":2,\"leading_zero\":1"));
    assert!(s.contains("\"column\":2,\"records\":2,\"empty\":1,\"digit_only\":0,\"leading_zero\":0"));
    assert!(!s.contains("secret"));
}
#[test]
fn rejects_ragged_input_without_partial_profile() {
    let o = run("a,b\nprivate\n");
    assert_eq!(o.status.code(), Some(2));
    assert!(o.stdout.is_empty());
    assert!(!String::from_utf8_lossy(&o.stderr).contains("private"));
}
#[test]
fn empty_input() {
    let o = run("");
    assert!(o.status.success());
    assert!(o.stdout.is_empty());
}
