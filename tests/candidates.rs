use std::io::Write;
use std::process::{Command, Stdio};
fn run(input: &str, column: &str) -> std::process::Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .args(["candidates-csv", "--column", column])
        .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
    let _ = child.stdin.take().unwrap().write_all(input.as_bytes());
    child.wait_with_output().unwrap()
}
#[test]
fn report_contains_only_deterministic_candidate_coordinates() {
    let out = run("secret,۰۰۱\nother,002\nprivate,001\nsecret,۰۰۲\n", "2");
    assert_eq!(out.status.code(), Some(1));
    let report = String::from_utf8(out.stdout).unwrap();
    let groups: Vec<serde_json::Value> = report.lines().map(|line| serde_json::from_str(line).unwrap()).collect();
    assert_eq!(groups[0]["records"], serde_json::json!([1,3]));
    assert_eq!(groups[1]["records"], serde_json::json!([2,4]));
    assert!(!report.contains("secret"));
    assert!(!report.contains("۰۰۱"));
}
#[test]
fn malformed_input_never_outputs_partial_group() {
    let out = run("private,001\nprivate,001\nprivate\n", "2");
    assert_eq!(out.status.code(), Some(2));
    assert!(out.stdout.is_empty());
    assert!(!String::from_utf8_lossy(&out.stderr).contains("private"));
    assert_eq!(run("a\nb\n", "0").status.code(), Some(2));
    assert!(run("a\nb\n", "1").status.success());
}
