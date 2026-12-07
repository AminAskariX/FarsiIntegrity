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
