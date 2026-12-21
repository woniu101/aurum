use super::*;
use ring::digest::{digest, SHA256};
use std::io::{Read, Write};
use std::net::TcpStream;
use std::thread::sleep;

#[derive(Serialize, Debug)]
pub struct Info {
    version: String,
    build: String,
    slot: String,
    rev: String,
    rssi: i32,
    uptime: u64,
    mv: i32,
    percent: i32,
    power: u8,
    quote: u8,
    source: i64,
    mode: u8,
    ready: bool,
    panel: Option<[i64; 17]>,
    #[serde(skip)]
    challenge: String,
}
fn info(ip: &str, id: &str, code: &str) -> Result<Info, String> {
    let data = request(ip, id, code, "INFO2").or_else(|_| request(ip, id, code, "INFO"))?;
    parse_info(&data)
}
fn parse_info(data: &str) -> Result<Info, String> {
    let p: Vec<_> = data.split(' ').collect();
    let err = "设备状态格式不兼容";
    if !matches!(p.len(), 15 | 32)
        || p[0] != "INFO"
        || !is_hex(p[2], 8)
        || !is_hex(p[4], 24)
        || !is_hex(p[14], 24)
        || !matches!(p[3], "ota_0" | "ota_1")
    {
        return Err(err.into());
    }
    let panel = if p.len() == 32 {
        let mut v = [0i64; 17];
        for (i, field) in p[15..].iter().enumerate() {
            v[i] = field.parse().map_err(|_| err)?;
        }
        if v.iter().any(|x| *x < 0)
            || v[0] >= 6
            || v[1] > 1
            || v[3] >= 6
            || v[4] > 1
            || v[5] > 3
            || v[9] > 1
            || v[10] > 4
            || v[11] > 180
            || v[12] > 5
            || v[13] > 3
            || v[15] > 5
        {
            return Err(err.into());
        }
        Some(v)
    } else {
        None
    };
    Ok(Info {
        panel,
        version: p[1].into(),
        build: p[2].into(),
        slot: p[3].into(),
        rev: p[4].into(),
        rssi: p[5].parse().map_err(|_| err)?,
        uptime: p[6].parse().map_err(|_| err)?,
        mv: p[7].parse().map_err(|_| err)?,
        percent: p[8].parse().map_err(|_| err)?,
        power: p[9].parse().map_err(|_| err)?,
        quote: p[10].parse().map_err(|_| err)?,
        source: p[11].parse().map_err(|_| err)?,
        mode: p[12].parse().map_err(|_| err)?,
        ready: p[13] == "1",
        challenge: p[14].into(),
    })
}
#[tauri::command]
pub async fn desk_info(ip: String, id: String) -> Result<Info, String> {
    tauri::async_runtime::spawn_blocking(move || info(&ip, &id, &credential(&id, None)?))
        .await
        .map_err(|_| "读取失败")?
}

// Check the standard ESP app descriptor before requesting a maintenance window.
// Final validation always uses the device's OTA signing key.
fn inspect(bin: &[u8], board: &str) -> Result<(String, String), String> {
    let err = "请选择与桌摆型号匹配的签名应用 .bin";
    if !(8192..=0x1d0000).contains(&bin.len())
        || bin.len() % 4096 != 0
        || bin[0] != 0xe9
        || bin[12..14] != [5, 0]
        || bin[32..36] != [0x32, 0x54, 0xcd, 0xab]
        || bin[bin.len() - 4096] != 0xe7
    {
        return Err(err.into());
    }
    let field = |i: usize| {
        std::str::from_utf8(bin[i..i + 32].split(|b| *b == 0).next().unwrap_or_default())
            .map_err(|_| err)
    };
    let version = field(48)?;
    if field(80)? != "aurum_desk_c1"
        || board.ends_with("-C1") != version.ends_with("-C1")
        || version
            .trim_end_matches("-C1")
            .strip_prefix('P')
            .and_then(|s| s.parse::<u32>().ok())
            .unwrap_or(0)
            < 9
    {
        return Err(err.into());
    }
    Ok((version.into(), hex(&bin[176..180])))
}
fn connect(ip: Ipv4Addr) -> Result<TcpStream, String> {
    let until = Instant::now() + Duration::from_secs(20);
    while Instant::now() < until {
        if let Ok(stream) =
            TcpStream::connect_timeout(&(ip, 8071).into(), Duration::from_millis(900))
        {
            return Ok(stream);
        }
        sleep(Duration::from_millis(350))
    }
    Err("未连接到升级端口，请等待一分钟后重试".into())
}
fn upgrade(
    ip: &str,
    id: &str,
    code: &str,
    image: &[u8],
    progress: impl Fn(u8),
) -> Result<Info, String> {
    let before = info(ip, id, code)?;
    if !before.ready {
        return Err("请接入 USB 并确认供电模式".into());
    }
    let (version, build) = inspect(image, &before.version)?;
    let cmd = format!(
        "FW {} {}",
        before.challenge,
        hex(digest(&SHA256, image).as_ref())
    );
    let key = hmac::Key::new(hmac::HMAC_SHA256, code.as_bytes());
    let ticket = hex(&hmac::sign(&key, format!("A9 {cmd}").as_bytes()).as_ref()[..16]);
    if request(ip, id, code, &cmd)? != "ARMED" {
        return Err("桌摆暂不能升级，请检查供电或其他客户端".into());
    }
    let mut conn = connect(local(ip)?)?;
    let lost = "连接中断，请等待桌摆重新上线后核对版本";
    conn.set_read_timeout(Some(Duration::from_secs(40)))
        .map_err(|_| lost)?;
    conn.set_write_timeout(Some(Duration::from_secs(30)))
        .map_err(|_| lost)?;
    write!(conn,"POST /firmware HTTP/1.1\r\nHost: {ip}:8071\r\nContent-Type: application/octet-stream\r\nX-Aurum-Ticket: {ticket}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",image.len()).map_err(|_|lost)?;
    let mut sent = 0;
    for chunk in image.chunks(32768) {
        conn.write_all(chunk).map_err(|_| lost)?;
        sent += chunk.len();
        progress((sent * 100 / image.len()) as u8)
    }
    let mut raw = Vec::new();
    let mut block = [0u8; 512];
    while raw.len() < 4096 {
        let n = conn.read(&mut block).map_err(|_| lost)?;
        if n == 0 {
            break;
        }
        raw.extend_from_slice(&block[..n]);
        if raw.ends_with(b"{\"accepted\":true}") || raw.ends_with(b"signature") {
            break;
        }
    }
    let response = String::from_utf8_lossy(&raw);
    if !response.starts_with("HTTP/1.1 200 ") || !response.contains("\"accepted\":true") {
        return Err(if response.contains("signature") {
            "签名校验失败，仍在运行原固件"
        } else {
            "设备未确认安装，请检查文件和供电"
        }
        .into());
    }
    progress(101);
    sleep(Duration::from_secs(10));
    let end = Instant::now() + Duration::from_secs(55);
    while Instant::now() < end {
        if let Ok(after) = info(ip, id, code) {
            if after.slot == before.slot {
                return Err("仍在原分区，升级未生效或已回滚".into());
            }
            if after.build != build || after.version != version {
                return Err("重启后固件信息不符，请重新读取".into());
            }
            return Ok(after);
        }
        sleep(Duration::from_secs(1));
    }
    Err("自检结果未确认，请检查桌摆后重新读取".into())
}
#[tauri::command]
pub async fn desk_upgrade(
    ip: String,
    id: String,
    image: Vec<u8>,
    progress: tauri::ipc::Channel<u8>,
) -> Result<Info, String> {
    tauri::async_runtime::spawn_blocking(move || {
        upgrade(&ip, &id, &credential(&id, None)?, &image, |n| {
            let _ = progress.send(n);
        })
    })
    .await
    .map_err(|_| "升级未确认")?
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn screen_snapshot_compatibility() {
        let base = "INFO P9 b16095f9 ota_1 0123456789abcdef01234567 -55 60 -1 -1 0 5 1797860000000 0 1 0123456789abcdef01234567";
        assert!(parse_info(base).unwrap().panel.is_none());
        let ext = format!("{base} 0 0 78369 0 0 0 78420 78099 1797859999999 0 3 120 0 1 2500 5 5");
        let panel = parse_info(&ext).unwrap().panel.unwrap();
        assert_eq!((panel[2], panel[6], panel[11]), (78369, 78420, 120));
        assert!(parse_info(&ext.replace(" 120 ", " 181 ")).is_err());
        assert!(parse_info(&format!("{base} 0")).is_err());
    }

    #[test]
    #[ignore = "requires one authorized SuperMini in default bench configuration and a management code on stdin"]
    fn hot_settings_roundtrip() -> Result<(), String> {
        let mut key = String::new();
        std::io::stdin().read_line(&mut key).map_err(|_| "stdin")?;
        let key = key.trim();
        let devices = discover("")?;
        if devices.len() != 1 {
            return Err(format!("found {} devices", devices.len()));
        }
        let d = &devices[0];
        let get = || read(&d.ip, &d.id, key);
        let status = || info(&d.ip, &d.id, key);
        let save = |s: &State, values| change(&d.ip, &d.id, key, &s.rev, values);
        let before = get()?;
        let first = status()?;
        println!(
            "initial build={} uptime={} settings={:?}",
            first.build, first.uptime, before.values
        );
        if first.version != "P9"
            || first.panel.is_none()
            || before.values != [0, 0, 0, 5, 0, 0, 300]
        {
            return Err("unexpected device or initial state".into());
        }
        let check = |values: [u16; 7]| -> Result<(), String> {
            if get()?.values != values {
                return Err("readback mismatch".into());
            }
            for _ in 0..35 {
                sleep(Duration::from_secs(1));
                if let Ok(i) = status() {
                    let p = i.panel.ok_or("missing telemetry")?;
                    println!("uptime={} display={:?}", i.uptime, p);
                    if i.uptime < first.uptime || i.build != first.build {
                        return Err("reboot".into());
                    }
                    if p[0] == values[1] as i64
                        && p[1] == values[2] as i64
                        && p[2] > 0
                        && p[3] == p[0]
                        && p[4] == p[1]
                        && p[5] == values[0] as i64
                        && p[6 + p[4] as usize] > 0
                        && p[8] > 0
                        && p[9] == 0
                        && p[10] != 2
                        && p[10] != 4
                        && (p[15] == 5
                            || (p[15] == 4
                                && i.quote == 4
                                && p[8] == i.source
                                && p[6 + p[4] as usize] == p[2]))
                        && p[16] == values[3] as i64
                    {
                        return Ok(());
                    }
                }
            }
            Err("panel did not converge".into())
        };
        let target = [0, 1, 1, 5, 0, 0, 300];
        let result = (|| -> Result<(), String> {
            if save(&before, target)? != "saved" {
                return Err("write failed".into());
            }
            check(target)?;
            if !matches!(save(&before,target),Err(e) if e.contains("已被修改")) {
                return Err("missing conflict".into());
            }
            Ok(())
        })();
        for _ in 0..5 {
            if let Ok(current) = get() {
                if current.values == before.values {
                    break;
                }
                if current.values != target {
                    return Err("settings changed elsewhere".into());
                }
                let _ = save(&current, before.values);
            }
            sleep(Duration::from_secs(1));
        }
        check(before.values)?;
        println!("verified restored settings {:?}", before.values);
        result
    }
    #[test]
    fn reject_truncated_or_wrong_target() {
        assert!(inspect(&[], "P9").is_err());
        let mut bin = vec![0; 8192];
        bin[0] = 0xe9;
        bin[12] = 5;
        bin[32..36].copy_from_slice(&[0x32, 0x54, 0xcd, 0xab]);
        bin[48..50].copy_from_slice(b"P9");
        bin[80..93].copy_from_slice(b"aurum_desk_c1");
        bin[4096] = 0xe7;
        assert!(inspect(&bin, "P9").is_ok());
        assert!(inspect(&bin, "P9-C1").is_err());
        bin[12] = 9;
        assert!(inspect(&bin, "P9").is_err());
    }
    #[test]
    #[ignore = "explicit signed bench image and paired device required"]
    fn bench_upgrade() {
        let ip = std::env::var("AURUM_DESK_TEST_IP").unwrap();
        let code = std::env::var("AURUM_DESK_TEST_CODE").unwrap();
        let dev = discover(&ip).unwrap().remove(0);
        let bin = std::fs::read(std::env::var("AURUM_DESK_TEST_IMAGE").unwrap()).unwrap();
        let seen = info(&ip, &dev.id, &code).unwrap();
        println!(
            "before {} {} {} mV={} pct={}",
            seen.version, seen.build, seen.slot, seen.mv, seen.percent
        );
        let result = upgrade(&ip, &dev.id, &code, &bin, |n| {
            if n >= 100 {
                println!("stage {n}")
            }
        });
        if std::env::var_os("AURUM_DESK_EXPECT_REJECT").is_some() {
            assert!(result.unwrap_err().contains("签名"));
            return;
        }
        let after = result.unwrap();
        println!("after {} {} {}", after.version, after.build, after.slot);
    }
}
