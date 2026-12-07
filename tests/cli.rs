use std::io::Write;
use std::process::{Command, Stdio};
#[test]
fn audit_stdin_without_echoing_data() {
    let mut child = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .arg("audit").stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();
    child.stdin.take().unwrap().write_all("علي\n".as_bytes()).unwrap();
    let out = child.wait_with_output().unwrap();
    assert_eq!(out.status.code(), Some(1));
    assert_eq!(String::from_utf8(out.stdout).unwrap(), "1:4:unicode.arabic-letter\n");
}

fn invoke(args: &[&str], data: &[u8]) -> std::process::Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .args(args).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
    let _ = child.stdin.take().unwrap().write_all(data);
    child.wait_with_output().unwrap()
}
#[test]
fn jsonl_schema_and_privacy() {
    let out = invoke(&["audit", "--jsonl"], "secret\nآك\n".as_bytes());
    assert_eq!(out.status.code(), Some(1));
    assert_eq!(String::from_utf8(out.stdout).unwrap(), "{\"schema_version\":1,\"line\":2,\"byte_offset\":2,\"code\":\"unicode.arabic-letter\"}\n");
}
#[test]
fn invalid_utf8_is_execution_error() {
    let out = invoke(&["audit"], &[0xff]);
    assert_eq!(out.status.code(), Some(2));
    assert!(out.stdout.is_empty());
}
#[test]
fn large_clean_stream() {
    let data = "clean line\n".repeat(200_000);
    let out = invoke(&["audit"], data.as_bytes());
    assert_eq!(out.status.code(), Some(0));
    assert!(out.stdout.is_empty());
}
