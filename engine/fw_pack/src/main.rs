//! Fire & Wind launcher: one small exe that carries the game (Godot player + game pack) compressed.
//!
//!   fw_pack pack <game.exe> <out.exe>   copy this program to <out.exe> with <game.exe> compressed on its end
//!   <out.exe> [args...]                 unpack the game once to %LOCALAPPDATA%\FireAndWind\engine\, then run it
//!
//! Compression is Windows' own LZMS (cabinet.dll, in every Windows since 8), so there are no dependencies.
//! The packed file ends with: payload, u64 payload length, u64 game length, u64 FNV-1a hash of the game, b"FWPACK01".
#![windows_subsystem = "windows"]

use std::ffi::c_void;
use std::fs;
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::process::{exit, Command};

const MAGIC: &[u8; 8] = b"FWPACK01";
const FOOTER: u64 = 32;
const LZMS: u32 = 5; // COMPRESS_ALGORITHM_LZMS

#[link(name = "cabinet")]
extern "system" {
    fn CreateCompressor(algorithm: u32, alloc: *const c_void, handle: *mut isize) -> i32;
    fn Compress(h: isize, src: *const u8, src_len: usize, dst: *mut u8, dst_len: usize, out_len: *mut usize) -> i32;
    fn CloseCompressor(h: isize) -> i32;
    fn CreateDecompressor(algorithm: u32, alloc: *const c_void, handle: *mut isize) -> i32;
    fn Decompress(h: isize, src: *const u8, src_len: usize, dst: *mut u8, dst_len: usize, out_len: *mut usize) -> i32;
    fn CloseDecompressor(h: isize) -> i32;
}

fn fnv1a(data: &[u8]) -> u64 {
    let mut h: u64 = 0xcbf29ce484222325;
    for &b in data {
        h ^= b as u64;
        h = h.wrapping_mul(0x100000001b3);
    }
    h
}

fn compress(data: &[u8]) -> Vec<u8> {
    unsafe {
        let mut h = 0isize;
        assert!(CreateCompressor(LZMS, std::ptr::null(), &mut h) != 0, "CreateCompressor failed");
        let mut out = vec![0u8; data.len() + data.len() / 8 + 65536];
        let mut n = 0usize;
        let ok = Compress(h, data.as_ptr(), data.len(), out.as_mut_ptr(), out.len(), &mut n);
        CloseCompressor(h);
        assert!(ok != 0, "Compress failed");
        out.truncate(n);
        out
    }
}

fn decompress(data: &[u8], size: usize) -> Option<Vec<u8>> {
    unsafe {
        let mut h = 0isize;
        if CreateDecompressor(LZMS, std::ptr::null(), &mut h) == 0 {
            return None;
        }
        let mut out = vec![0u8; size];
        let mut n = 0usize;
        let ok = Decompress(h, data.as_ptr(), data.len(), out.as_mut_ptr(), out.len(), &mut n);
        CloseDecompressor(h);
        if ok == 0 || n != size {
            return None;
        }
        Some(out)
    }
}

fn u64_at(b: &[u8], at: usize) -> u64 {
    u64::from_le_bytes(b[at..at + 8].try_into().unwrap())
}

/// (payload offset, payload length, game length, hash) if this file carries a game
fn footer(path: &Path) -> Option<(u64, u64, u64, u64)> {
    let mut f = fs::File::open(path).ok()?;
    let len = f.metadata().ok()?.len();
    if len < FOOTER {
        return None;
    }
    f.seek(SeekFrom::Start(len - FOOTER)).ok()?;
    let mut b = [0u8; 32];
    f.read_exact(&mut b).ok()?;
    if &b[24..32] != MAGIC {
        return None;
    }
    let (plen, glen, hash) = (u64_at(&b, 0), u64_at(&b, 8), u64_at(&b, 16));
    Some((len - FOOTER - plen, plen, glen, hash))
}

fn pack(game: &Path, out: &Path) {
    let me = std::env::current_exe().expect("own path");
    let mut stub = fs::read(&me).expect("read self");
    if let Some((start, ..)) = footer(&me) {
        stub.truncate(start as usize); // packing from an already packed copy
    }
    let data = fs::read(game).expect("read game");
    let packed = compress(&data);
    let mut f = fs::File::create(out).expect("create output");
    f.write_all(&stub).unwrap();
    f.write_all(&packed).unwrap();
    for v in [packed.len() as u64, data.len() as u64, fnv1a(&data)] {
        f.write_all(&v.to_le_bytes()).unwrap();
    }
    f.write_all(MAGIC).unwrap();
    let total = stub.len() + packed.len() + FOOTER as usize;
    println!("{}: launcher {} + game {} -> {} bytes ({:.1} MB, from {:.1} MB)", out.display(), stub.len(),
        packed.len(), total, total as f64 / 1e6, data.len() as f64 / 1e6);
}

fn fail(msg: &str) -> ! {
    eprintln!("Fire & Wind could not start: {msg}");
    exit(1)
}

fn run(me: &Path, start: u64, plen: u64, glen: u64, hash: u64) -> ! {
    let base = std::env::var_os("LOCALAPPDATA").map(PathBuf::from).unwrap_or_else(std::env::temp_dir);
    let dir = base.join("FireAndWind").join("engine");
    let name = format!("FireAndWind-{hash:016x}.exe");
    let game = dir.join(&name);
    let ready = fs::metadata(&game).map(|m| m.len() == glen).unwrap_or(false);
    if !ready {
        let mut f = fs::File::open(me).unwrap_or_else(|_| fail("cannot read its own file"));
        let mut packed = vec![0u8; plen as usize];
        f.seek(SeekFrom::Start(start)).and_then(|_| f.read_exact(&mut packed)).unwrap_or_else(|_| fail("cannot read its own file"));
        let data = decompress(&packed, glen as usize).unwrap_or_else(|| fail("the game inside is damaged"));
        if fnv1a(&data) != hash {
            fail("the game inside is damaged");
        }
        fs::create_dir_all(&dir).unwrap_or_else(|_| fail("cannot make its folder"));
        let part = dir.join(format!("{name}.part{}", std::process::id()));
        fs::write(&part, &data).unwrap_or_else(|_| fail("cannot write the game to disk"));
        if fs::rename(&part, &game).is_err() && !game.exists() {
            fail("cannot write the game to disk");
        }
        let _ = fs::remove_file(&part);
        // earlier versions of the game left behind by updates
        if let Ok(old) = fs::read_dir(&dir) {
            for e in old.flatten() {
                let n = e.file_name().to_string_lossy().to_string();
                if n.starts_with("FireAndWind-") && n != name && !n.contains(".part") {
                    let _ = fs::remove_file(e.path());
                }
            }
        }
    }
    let status = Command::new(&game).args(std::env::args_os().skip(1)).status().unwrap_or_else(|_| fail("cannot start the game"));
    exit(status.code().unwrap_or(1))
}

fn main() {
    let me = std::env::current_exe().unwrap_or_else(|_| fail("cannot find its own path"));
    if let Some((start, plen, glen, hash)) = footer(&me) {
        run(&me, start, plen, glen, hash);
    }
    let args: Vec<String> = std::env::args().collect();
    if args.len() == 4 && args[1] == "pack" {
        pack(Path::new(&args[2]), Path::new(&args[3]));
    } else {
        eprintln!("usage: fw_pack pack <game.exe> <out.exe>");
        exit(2);
    }
}
