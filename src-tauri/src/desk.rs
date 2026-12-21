//! Aurum Desk v1. UDP datagrams carry only display preferences and a MAC.
//! Credentials never enter discovery results, logs, or app preferences.
pub mod firmware;
use ring::{
    hmac,
    rand::{SecureRandom, SystemRandom},
};
use serde::Serialize;
use std::{
    net::{Ipv4Addr, SocketAddr, UdpSocket},
    time::{Duration, Instant},
};

const PORT: u16 = 8072;
const TIMEOUT: &str = "未收到有效回应，请检查管理码、网络和桌摆供电";
fn hex(data: &[u8]) -> String {
    data.iter().map(|b| format!("{b:02x}")).collect()
}
fn is_hex(s: &str, n: usize) -> bool {
    s.len() == n && s.bytes().all(|c| c.is_ascii_hexdigit())
}
fn local(s: &str) -> Result<Ipv4Addr, String> {
    s.parse::<Ipv4Addr>()
        .ok()
        .filter(|ip| ip.is_private() && ip.octets()[3] != 255)
        .ok_or("请输入局域网 IPv4 地址".into())
}
fn socket() -> Result<UdpSocket, String> {
    let s = UdpSocket::bind("0.0.0.0:0").map_err(|_| "无法使用局域网")?;
    s.set_read_timeout(Some(Duration::from_millis(220)))
        .map_err(|_| "无法设置超时")?;
    Ok(s)
}
#[derive(Serialize, Clone, Debug)]
pub struct Device {
    id: String,
    ip: String,
}
#[cfg(windows)]
fn subnet_broadcasts() -> Vec<Ipv4Addr> {
    use windows_sys::Win32::NetworkManagement::IpHelper::*;
    // On a multi-homed PC the limited broadcast may go only to a VPN.
    // GetIpAddrTable returns an aligned DWORD count followed by IPv4 rows.
    let mut size = 0;
    unsafe {
        GetIpAddrTable(std::ptr::null_mut(), &mut size, 0);
    }
    if size < std::mem::size_of::<MIB_IPADDRTABLE>() as u32 || size > 1024 * 1024 {
        return vec![];
    }
    let mut buf = vec![0u32; (size as usize).div_ceil(4)];
    if unsafe { GetIpAddrTable(buf.as_mut_ptr().cast(), &mut size, 0) } != 0 {
        return vec![];
    }
    let stride = std::mem::size_of::<MIB_IPADDRROW_XP>() / 4;
    buf[1..]
        .chunks_exact(stride)
        .take(buf[0] as usize)
        .filter_map(|row| {
            let addr = Ipv4Addr::from(row[0].to_ne_bytes());
            let mask = u32::from_be(row[2]);
            (addr.is_private() && (8..=29).contains(&mask.count_ones()))
                .then(|| Ipv4Addr::from(u32::from(addr) | !mask))
        })
        .collect()
}
fn discover(target: &str) -> Result<Vec<Device>, String> {
    let sock = socket()?;
    sock.set_broadcast(true).map_err(|_| "系统禁止广播")?;
    let dest = if target.is_empty() {
        Ipv4Addr::BROADCAST
    } else {
        local(target)?
    };
    let mut targets = vec![dest];
    #[cfg(windows)]
    if target.is_empty() {
        targets.extend(subnet_broadcasts());
    }
    let mut devices = Vec::new();
    let mut buf = [0; 64];
    for _ in 0..3 {
        let mut sent = false;
        for addr in &targets {
            sent |= sock.send_to(b"A8?", (*addr, PORT)).is_ok();
        }
        if !sent {
            return Err("发送失败，请检查本地网络".into());
        }
        let end = Instant::now() + Duration::from_millis(380);
        while Instant::now() < end && devices.len() < 32 {
            if let Ok((16, SocketAddr::V4(peer))) = sock.recv_from(&mut buf) {
                if peer.port() != PORT
                    || !peer.ip().is_private()
                    || (dest != Ipv4Addr::BROADCAST && peer.ip() != &dest)
                    || &buf[..4] != b"A8! "
                {
                    continue;
                }
                let id = String::from_utf8_lossy(&buf[4..16]).to_string();
                if is_hex(&id, 12) && !devices.iter().any(|d: &Device| d.id == id) {
                    devices.push(Device {
                        id,
                        ip: peer.ip().to_string(),
                    });
                }
            }
        }
        if !devices.is_empty() && dest != Ipv4Addr::BROADCAST {
            break;
        }
    }
    Ok(devices)
}

#[derive(Serialize, Debug)]
pub struct State {
    rev: String,
    values: [u16; 7],
    build: String,
    slot: String,
}
fn verify<'a>(key: &hmac::Key, packet: &'a [u8], prefix: &str) -> Option<&'a str> {
    let (body, tag) = std::str::from_utf8(packet).ok()?.rsplit_once(' ')?;
    if !is_hex(tag, 64) {
        return None;
    }
    let mut raw = [0; 32];
    for (i, b) in raw.iter_mut().enumerate() {
        *b = u8::from_str_radix(&tag[i * 2..i * 2 + 2], 16).ok()?;
    }
    hmac::verify(key, body.as_bytes(), &raw).ok()?;
    body.strip_prefix(prefix)
}
fn request(ip: &str, id: &str, code: &str, cmd: &str) -> Result<String, String> {
    if !is_hex(id, 12) || !is_hex(code, 24) {
        return Err("请输入桌摆的 24 位管理码".into());
    }
    let sock = socket()?;
    sock.connect((local(ip)?, PORT))
        .map_err(|_| "无法连接桌摆")?;
    let mut nonce = [0; 12];
    SystemRandom::new()
        .fill(&mut nonce)
        .map_err(|_| "无法生成请求标识")?;
    let key = hmac::Key::new(hmac::HMAC_SHA256, code.as_bytes());
    let prefix = format!("A8 {id} {} ", hex(&nonce));
    let body = format!("{prefix}{cmd}");
    let packet = format!("{body} {}", hex(hmac::sign(&key, body.as_bytes()).as_ref()));
    let mut buf = [0; 512];
    let query = matches!(cmd, "GET" | "INFO");
    for _ in 0..if query { 4 } else { 1 } {
        sock.send(packet.as_bytes()).map_err(|_| TIMEOUT)?;
        let end = Instant::now()
            + Duration::from_millis(if cmd == "INFO2" {
                300
            } else if query {
                430
            } else {
                1900
            });
        while Instant::now() < end {
            if let Ok(n) = sock.recv(&mut buf) {
                if let Some(answer) = verify(&key, &buf[..n], &prefix) {
                    return Ok(answer.into());
                }
            }
        }
    }
    Err(TIMEOUT.into())
}
fn read(ip: &str, id: &str, code: &str) -> Result<State, String> {
    let answer = request(ip, id, code, "GET")?;
    let p: Vec<_> = answer.split(' ').collect();
    if p.len() != 11
        || p[0] != "STATE"
        || !is_hex(p[1], 24)
        || !is_hex(p[9], 8)
        || !matches!(p[10], "ota_0" | "ota_1")
    {
        return Err("设备协议不兼容".into());
    }
    let mut values = [0; 7];
    for (i, s) in p[2..9].iter().enumerate() {
        values[i] = s.parse().map_err(|_| "无效参数")?;
    }
    Ok(State {
        rev: p[1].into(),
        values,
        build: p[9].into(),
        slot: p[10].into(),
    })
}
fn change(ip: &str, id: &str, code: &str, rev: &str, values: [u16; 7]) -> Result<String, String> {
    if !is_hex(rev, 24) {
        return Err("请先读取桌摆".into());
    }
    let data = values.map(|n| n.to_string()).join(" ");
    match request(ip, id, code, &format!("SET {rev} {data}"))?.as_str() {
        "SAVED" => Ok("saved".into()),
        "SAME" => Ok("same".into()),
        "CONFLICT" => Err("桌摆已被修改，请重新读取后再编辑".into()),
        _ => Err("未保存，请重新读取并核对参数".into()),
    }
}

#[cfg(windows)]
fn credential(id: &str, replace: Option<&str>) -> Result<String, String> {
    use windows_sys::Win32::Security::Credentials::*;
    if !is_hex(id, 12) {
        return Err("设备标识无效".into());
    }
    let mut target: Vec<u16> = format!("AurumDesk/{id}\0").encode_utf16().collect();
    // Only native code handles credentials. CredReadW buffers belong to CredFree.
    unsafe {
        if let Some(code) = replace {
            if code.is_empty() {
                CredDeleteW(target.as_ptr(), CRED_TYPE_GENERIC, 0);
                return Ok(String::new());
            }
            let mut data = code.as_bytes().to_vec();
            let mut c: CREDENTIALW = std::mem::zeroed();
            c.Type = CRED_TYPE_GENERIC;
            c.TargetName = target.as_mut_ptr();
            c.CredentialBlobSize = data.len() as u32;
            c.CredentialBlob = data.as_mut_ptr();
            c.Persist = CRED_PERSIST_LOCAL_MACHINE;
            if CredWriteW(&c, 0) == 0 {
                return Err("Windows 凭据管理器无法保存管理码".into());
            }
            return Ok(String::new());
        }
        let mut p = std::ptr::null_mut();
        if CredReadW(target.as_ptr(), CRED_TYPE_GENERIC, 0, &mut p) == 0 {
            return Err("请先输入管理码".into());
        }
        let result = if (*p).CredentialBlobSize == 24 && !(*p).CredentialBlob.is_null() {
            String::from_utf8(std::slice::from_raw_parts((*p).CredentialBlob, 24).to_vec()).ok()
        } else {
            None
        };
        CredFree(p.cast());
        result.ok_or("请重新输入管理码".into())
    }
}
#[cfg(not(windows))]
fn credential(_: &str, _: Option<&str>) -> Result<String, String> {
    Err("仅支持 Windows".into())
}

#[tauri::command]
pub async fn desk_discover(target: String) -> Result<Vec<Device>, String> {
    tauri::async_runtime::spawn_blocking(move || discover(&target))
        .await
        .map_err(|_| "搜索失败")?
}
#[tauri::command]
pub async fn desk_read(ip: String, id: String, code: String) -> Result<State, String> {
    tauri::async_runtime::spawn_blocking(move || {
        if code.is_empty() {
            return read(&ip, &id, &credential(&id, None)?);
        }
        let state = read(&ip, &id, &code)?;
        credential(&id, Some(&code))?;
        Ok(state)
    })
    .await
    .map_err(|_| "读取失败")?
}
#[tauri::command]
pub async fn desk_write(
    ip: String,
    id: String,
    rev: String,
    values: [u16; 7],
) -> Result<String, String> {
    tauri::async_runtime::spawn_blocking(move || {
        change(&ip, &id, &credential(&id, None)?, &rev, values)
    })
    .await
    .map_err(|_| "写入失败")?
}
#[tauri::command]
pub fn desk_forget(id: String) -> Result<(), String> {
    credential(&id, Some("")).map(|_| ())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn response_is_bound_to_request() {
        let key = hmac::Key::new(hmac::HMAC_SHA256, b"test");
        let msg = "A8 device nonce SAME";
        let packet = format!("{msg} {}", hex(hmac::sign(&key, msg.as_bytes()).as_ref()));
        assert_eq!(
            verify(&key, packet.as_bytes(), "A8 device nonce "),
            Some("SAME")
        );
        assert_eq!(verify(&key, packet.as_bytes(), "A8 device other "), None);
        assert_eq!(
            verify(
                &key,
                packet.replace("SAME", "SAVED").as_bytes(),
                "A8 device nonce "
            ),
            None
        );
        assert!(local("8.8.8.8").is_err());
    }
    #[test]
    #[ignore = "requires a paired desk on a trusted LAN"]
    fn paired_device() {
        let ip = std::env::var("AURUM_DESK_TEST_IP").unwrap();
        let d = discover(&ip).unwrap().remove(0);
        assert!(discover("").unwrap().iter().any(|unit| unit.id == d.id));
        let code = std::env::var("AURUM_DESK_TEST_CODE").unwrap();
        let s = read(&ip, &d.id, &code).unwrap();
        assert_eq!(change(&ip, &d.id, &code, &s.rev, s.values).unwrap(), "same");
        // Opt-in integration check after setting large digits on the mobile bench.
        // Never change other fields or send a second write on timeout.
        if std::env::var("AURUM_DESK_TEST_RESTORE_OVERVIEW").as_deref() == Ok("1") {
            assert_eq!(s.values[0], 1);
            let mut values = s.values;
            values[0] = 0;
            assert_eq!(change(&ip, &d.id, &code, &s.rev, values).unwrap(), "saved");
            std::thread::sleep(Duration::from_secs(10));
            assert_eq!(read(&ip, &d.id, &code).unwrap().values, values);
        }
        println!(
            "Desk connected, build {}, slot {}, settings {:?}",
            s.build, s.slot, s.values
        );
    }
}
