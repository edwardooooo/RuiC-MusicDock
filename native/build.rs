#[cfg(target_os = "macos")]
fn main() {
    use std::{env, path::PathBuf, process::Command};
    println!("cargo:rerun-if-changed=macos.m");
    let file = PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("macos.o");
    assert!(
        Command::new("xcrun")
            .args([
                "clang",
                "-fobjc-arc",
                "-Oz",
                "-mmacosx-version-min=14.0",
                "-c",
                "macos.m",
                "-o"
            ])
            .arg(&file)
            .status()
            .unwrap()
            .success()
    );
    println!("cargo:rustc-link-arg={}", file.display());
    for framework in ["AppKit", "WebKit", "Foundation"] {
        println!("cargo:rustc-link-lib=framework={framework}");
    }
    println!("cargo:rustc-link-lib=objc");
}

// Windows 版把应用图标与版本信息编译成资源库并链接进 MusicDock.exe，
// 资源管理器、任务栏和窗口标题栏才能显示正确图标。
#[cfg(target_os = "windows")]
fn main() {
    use std::path::{Path, PathBuf};
    use std::{env, fs, process::Command};

    fn in_dir(dir: &Path, arch: &str) -> Option<PathBuf> {
        let candidate = dir.join(arch).join("rc.exe");
        candidate.is_file().then_some(candidate)
    }

    fn find_rc() -> Option<PathBuf> {
        let arch = match env::var("CARGO_CFG_TARGET_ARCH").as_deref() {
            Ok("x86") => "x86",
            Ok("aarch64") => "arm64",
            _ => "x64",
        };
        if let Some(dir) = env::var_os("WindowsSdkVerBinPath") {
            if let Some(rc) = in_dir(Path::new(&dir), arch) {
                return Some(rc);
            }
        }
        let mut roots: Vec<PathBuf> = Vec::new();
        if let Some(dir) = env::var_os("WindowsSdkDir") {
            roots.push(PathBuf::from(dir).join("bin"));
        }
        for key in ["ProgramFiles(x86)", "ProgramFiles"] {
            if let Some(dir) = env::var_os(key) {
                roots.push(PathBuf::from(dir).join("Windows Kits").join("10").join("bin"));
            }
        }
        roots.push(PathBuf::from(r"C:\Program Files (x86)\Windows Kits\10\bin"));
        for root in roots {
            let Ok(entries) = fs::read_dir(&root) else {
                continue;
            };
            let mut versions: Vec<PathBuf> = entries
                .filter_map(|entry| entry.ok())
                .map(|entry| entry.path())
                .filter(|path| path.is_dir())
                .collect();
            versions.sort();
            for dir in versions.iter().rev() {
                if let Some(rc) = in_dir(dir, arch) {
                    return Some(rc);
                }
            }
        }
        None
    }

    println!("cargo:rerun-if-changed=../packaging/musicdock.ico");
    let manifest = PathBuf::from(env::var("CARGO_MANIFEST_DIR").unwrap());
    let out = PathBuf::from(env::var("OUT_DIR").unwrap());
    let icon = manifest.parent().unwrap().join("packaging").join("musicdock.ico");
    assert!(icon.is_file(), "找不到图标文件：{}", icon.display());
    let rc = match find_rc() {
        Some(rc) => rc,
        None => panic!("找不到 Windows SDK 的 rc.exe，无法把图标嵌入可执行文件"),
    };
    let version = env::var("CARGO_PKG_VERSION").unwrap_or_else(|_| "0.0.0".into());
    let mut parts: Vec<u16> = version
        .split('.')
        .filter_map(|part| part.parse().ok())
        .collect();
    parts.resize(4, 0);
    let numeric = format!("{},{},{},{}", parts[0], parts[1], parts[2], parts[3]);
    let icon_text = icon.display().to_string().replace('\\', "\\\\");
    let resource = format!(
        r#"1 ICON "{icon_text}"
1 VERSIONINFO
FILEVERSION {numeric}
PRODUCTVERSION {numeric}
FILEOS 0x40004L
FILETYPE 0x1L
BEGIN
  BLOCK "StringFileInfo"
  BEGIN
    BLOCK "040904b0"
    BEGIN
      VALUE "CompanyName", "RuiC"
      VALUE "FileDescription", "MusicDock"
      VALUE "FileVersion", "{version}"
      VALUE "InternalName", "MusicDock"
      VALUE "OriginalFilename", "MusicDock.exe"
      VALUE "ProductName", "MusicDock"
      VALUE "ProductVersion", "{version}"
    END
  END
  BLOCK "VarFileInfo"
  BEGIN
    VALUE "Translation", 0x409, 1200
  END
END
"#
    );
    let rc_file = out.join("musicdock.rc");
    let lib_file = out.join("resource.lib");
    fs::write(&rc_file, resource).unwrap();
    let output = Command::new(&rc)
        .arg("/nologo")
        .arg(format!("/fo{}", lib_file.display()))
        .arg(&rc_file)
        .output()
        .unwrap_or_else(|error| panic!("无法运行 {}：{error}", rc.display()));
    if !output.status.success() {
        panic!(
            "rc.exe 编译资源失败：\n{}\n{}",
            String::from_utf8_lossy(&output.stdout),
            String::from_utf8_lossy(&output.stderr)
        );
    }
    println!("cargo:rustc-link-search=native={}", out.display());
    println!("cargo:rustc-link-lib=dylib=resource");
}

// Linux 版由桌面入口文件提供图标，不需要编译资源。
#[cfg(not(any(target_os = "macos", target_os = "windows")))]
fn main() {}
