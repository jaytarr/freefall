#![cfg(target_os = "linux")]

use std::fs;
use std::os::unix::fs::PermissionsExt;
use std::path::PathBuf;
use std::process::Command;

struct LauncherFixture(PathBuf);

impl LauncherFixture {
    fn new(name: &str) -> Self {
        let dir = std::env::temp_dir().join(format!("freefall-desktop-{}-{name}", std::process::id()));
        fs::create_dir(&dir).unwrap();
        let launcher = dir.join("gtk-launch");
        fs::write(
            &launcher,
            "#!/bin/sh\nprintf '%s\\n' \"$@\" > \"$LAUNCH_RECORD\"\nprintf '%s\\n' 'launcher output'\n",
        )
        .unwrap();
        fs::set_permissions(launcher, fs::Permissions::from_mode(0o700)).unwrap();
        Self(dir)
    }

    fn client(&self) -> Command {
        let mut client = Command::new(env!("CARGO_BIN_EXE_freefall-linux"));
        client
            .env("PATH", &self.0)
            .env("LAUNCH_RECORD", self.0.join("launched"))
            .env_remove("DISPLAY")
            .env_remove("WAYLAND_DISPLAY")
            .env_remove("XDG_SESSION_TYPE");
        client
    }
}

impl Drop for LauncherFixture {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

#[test]
fn drive_launches_the_exact_desktop_id_before_opening_a_capture_backend() {
    let fixture = LauncherFixture::new("drive");
    let out = fixture
        .client()
        .args([
            "--mode",
            "drive",
            "--yes",
            "--launch-desktop",
            "example-browser-work-profile.desktop",
            "--text",
            "Find the search field",
        ])
        .output()
        .unwrap();
    let stderr = String::from_utf8_lossy(&out.stderr);
    assert_eq!(
        fs::read_to_string(fixture.0.join("launched")).unwrap_or_default(),
        "--\nexample-browser-work-profile.desktop\n",
        "{stderr}"
    );
    assert!(stderr.contains("no graphical session"), "{stderr}");
    assert!(out.stdout.is_empty(), "{:?}", out.stdout);
}

#[test]
fn dry_run_cannot_launch_a_desktop_entry() {
    let fixture = LauncherFixture::new("dry-run");
    let out = fixture
        .client()
        .args([
            "--launch-desktop",
            "example-browser-work-profile.desktop",
            "--text",
            "Find the search field",
        ])
        .output()
        .unwrap();
    let stderr = String::from_utf8_lossy(&out.stderr);
    assert!(
        stderr.contains("--launch-desktop requires a real Drive task"),
        "{stderr}"
    );
    assert!(!fixture.0.join("launched").exists());
}

#[test]
fn declined_drive_cannot_launch_a_desktop_entry() {
    let fixture = LauncherFixture::new("declined");
    let out = fixture
        .client()
        .args([
            "--mode",
            "drive",
            "--launch-desktop",
            "example-browser-work-profile.desktop",
            "--text",
            "Find the search field",
        ])
        .stdin(std::process::Stdio::null())
        .output()
        .unwrap();
    let stderr = String::from_utf8_lossy(&out.stderr);
    assert!(stderr.contains("drive mode cancelled"), "{stderr}");
    assert!(!fixture.0.join("launched").exists());
}
