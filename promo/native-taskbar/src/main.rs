//! Offline media generator. Creates no window and never touches Explorer.
#![allow(dead_code)]
#[path = "../../../src-tauri/src/taskbar_layout.rs"]
mod taskbar_layout;
#[path = "../../../src-tauri/src/taskbar_render.rs"]
mod taskbar_render;
use serde::Deserialize;
use std::{fs, path::PathBuf};
use windows::Win32::System::Com::{CoInitializeEx, COINIT_APARTMENTTHREADED};

#[derive(Deserialize)]
struct Sample { price: String, change: String, file: String }
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let input = PathBuf::from(std::env::args_os().nth(1).ok_or("missing samples")?);
    let output = PathBuf::from(std::env::args_os().nth(2).ok_or("missing output")?);
    let samples: Vec<Sample> = serde_json::from_slice(&fs::read(input)?)?;
    fs::create_dir_all(&output)?;
    unsafe {
        CoInitializeEx(None, COINIT_APARTMENTTHREADED).ok()?;
        let mut renderer = taskbar_render::Renderer::new()?;
        for sample in &samples {
            if sample.file.contains('/') || sample.file.contains('\\') {
                return Err("invalid asset name".into());
            }
            let frame = taskbar_render::Frame {
                bank: "广发", sell: false, price: &sample.price, change: &sample.change,
                direction: Some(1), compact: true, light: false, fresh: true,
                red_up: true, monitoring: true, unread: 0,
            };
            let width = renderer.compact_width(&frame, 40.)? as u32 * 2;
            let image = renderer.render(&frame, width, 80, 192)?;
            let mut rgba = Vec::with_capacity(image.pixels.len());
            for p in image.pixels.chunks_exact(4) {
                let a = p[3] as u32;
                rgba.extend([
                    (p[2] as u32 + 0x1f * (255 - a) / 255) as u8,
                    (p[1] as u32 + 0x2e * (255 - a) / 255) as u8,
                    (p[0] as u32 + 0x3f * (255 - a) / 255) as u8, 255,
                ]);
            }
            let mut encoder = png::Encoder::new(fs::File::create(output.join(&sample.file))?, width, 80);
            encoder.set_color(png::ColorType::Rgba);
            encoder.set_depth(png::BitDepth::Eight);
            encoder.write_header()?.write_image_data(&rgba)?;
        }
    }
    println!("Generated {} native taskbar quote images", samples.len());
    Ok(())
}
