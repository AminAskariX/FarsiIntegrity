use std::io::Write;
use std::process::{Command, Stdio};
fn run(input: &[u8]) -> std::process::Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .arg("audit-csv").stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
    child.stdin.take().unwrap().write_all(input).unwrap();
    child.wait_with_output().unwrap()
}
#[test]
fn private_field_coordinates() {
    let result = run("name,id\nعلي,001\n".as_bytes());
    assert_eq!(result.status.code(), Some(1));
    let out = String::from_utf8(result.stdout).unwrap();
    assert!(out.contains("\"record\":2,\"column\":1,\"byte_offset\":4"));
    assert!(!out.contains("علي"));
    assert!(!out.contains("001"));
}
#[test]
fn malformed_width_is_input_error() {
    assert_eq!(run(b"a,b\nc\n").status.code(), Some(2));
}
#[test]
fn clean_stream() {
    assert_eq!(run(b"a,b\n1,2\n").status.code(), Some(0));
}
