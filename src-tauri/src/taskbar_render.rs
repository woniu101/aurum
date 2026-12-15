//! Premultiplied-alpha Direct2D/DirectWrite renderer. Never recolor glyph masks by X/Y.
use serde::Deserialize;
use std::collections::HashMap;
use windows::core::Interface;
use windows::{
    core::{w, Result},
    Win32::{
        Graphics::{
            Direct2D::{Common::*, *},
            DirectWrite::*,
            Dxgi::Common::DXGI_FORMAT_B8G8R8A8_UNORM,
            Imaging::*,
        },
        System::Com::*,
    },
};
use windows_numerics::{Matrix3x2, Vector2};

#[derive(Deserialize)]
struct CurvePath {
    start: [f32; 2],
    curves: Vec<[f32; 6]>,
    closed: bool,
}
#[derive(Deserialize)]
struct Bell {
    body: CurvePath,
    clapper: CurvePath,
}
pub struct Frame<'a> {
    pub bank: &'a str,
    pub sell: bool,
    pub price: &'a str,
    pub change: &'a str,
    pub direction: Option<i32>,
    pub compact: bool,
    pub light: bool,
    pub fresh: bool,
    pub red_up: bool,
    pub monitoring: bool,
    pub unread: u64,
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn transparent_renderer_scales_and_keeps_valid_antialiased_alpha() {
        unsafe {
            CoInitializeEx(None, COINIT_APARTMENTTHREADED).ok().unwrap();
            let mut renderer = Renderer::new().unwrap();
            let mut empty_coverage = 0;
            let mut unread_coverage = 0;
            for dpi in [96_u32, 120, 144, 192] {
                for light in [false, true] {
                    for unread in [0_u64, 1, 12, 100] {
                        let height = 40 * dpi / 96;
                        let frame = Frame {
                            bank: "广发",
                            sell: false,
                            price: "781.19",
                            change: if unread == 12 { "-0.99%" } else { "+0.99%" },
                            direction: Some(if unread == 12 { -1 } else { 1 }),
                            compact: true,
                            light,
                            fresh: true,
                            red_up: true,
                            monitoring: true,
                            unread,
                        };
                        let columns = renderer.compact_positions(&frame, 40.).unwrap();
                        assert!((columns.middle_left - columns.bank_right - 5.).abs() < 0.01);
                        assert!(
                            (columns.bell_origin.unwrap() + columns.bell_left
                                - columns.middle_right
                                - 5.)
                                .abs()
                                < 0.01
                        );
                        let width = (columns.width as f64 * dpi as f64 / 96.).ceil() as u32;
                        if dpi == 96 && !light && unread == 1 {
                            eprintln!("Measured B layout: {:?}", columns);
                        }
                        let image = renderer.render(&frame, width, height, dpi).unwrap();
                        assert_eq!(image.pixels.len(), (width * height * 4) as usize);
                        assert!(image
                            .pixels
                            .chunks_exact(4)
                            .all(|p| p[0] <= p[3] && p[1] <= p[3] && p[2] <= p[3]));
                        assert!(
                            image.pixels.chunks_exact(4).any(|p| p[3] > 1 && p[3] < 254),
                            "curves and type must be antialiased"
                        );
                        assert_eq!(
                            image.pixels[3], 1,
                            "the background must stay effectively transparent"
                        );
                        let coverage = image.pixels.chunks_exact(4).filter(|p| p[3] > 128).count();
                        if dpi == 96 && !light {
                            if unread == 0 {
                                empty_coverage = coverage
                            }
                            if unread == 1 {
                                unread_coverage = coverage
                            }
                        }
                        if let Some(dir) = std::env::var_os("AURUM_TASKBAR_PREVIEW_DIR") {
                            let dir = std::path::PathBuf::from(dir);
                            std::fs::create_dir_all(&dir).unwrap();
                            let file = std::fs::File::create(dir.join(format!(
                                "taskbar-{}-{dpi}-{unread}.png",
                                if light { "light" } else { "dark" }
                            )))
                            .unwrap();
                            let bg = if light {
                                [0xe6, 0xed, 0xf4]
                            } else {
                                [0x1f, 0x2e, 0x3f]
                            };
                            let mut rgba = Vec::with_capacity(image.pixels.len());
                            for p in image.pixels.chunks_exact(4) {
                                let a = p[3] as u32;
                                rgba.extend([
                                    (p[2] as u32 + bg[0] * (255 - a) / 255) as u8,
                                    (p[1] as u32 + bg[1] * (255 - a) / 255) as u8,
                                    (p[0] as u32 + bg[2] * (255 - a) / 255) as u8,
                                    255,
                                ]);
                            }
                            let mut encoder = png::Encoder::new(file, width, height);
                            encoder.set_color(png::ColorType::Rgba);
                            encoder.set_depth(png::BitDepth::Eight);
                            encoder
                                .write_header()
                                .unwrap()
                                .write_image_data(&rgba)
                                .unwrap();
                        }
                    }
                }
            }
            assert!(
                unread_coverage > empty_coverage,
                "unread adds a filled silhouette and a count badge"
            );
            let wide = Frame {
                bank: "工行",
                sell: true,
                price: "1000.19",
                change: "-0.99%",
                direction: Some(-1),
                compact: false,
                light: false,
                fresh: true,
                red_up: true,
                monitoring: false,
                unread: 100,
            };
            assert!(renderer
                .render(
                    &wide,
                    crate::taskbar_layout::standard_width(224, 7, 100) as u32,
                    40,
                    96
                )
                .is_ok());
            drop(renderer);
            CoUninitialize();
        }
    }
}
#[derive(Debug)]
struct CompactPositions {
    bank_right: f32,
    middle_left: f32,
    middle_right: f32,
    price_origin: f32,
    change_origin: f32,
    bell_origin: Option<f32>,
    bell_left: f32,
    width: i32,
}
pub struct Bitmap {
    pub pixels: Vec<u8>,
    pub width: u32,
    pub height: u32,
}
struct Surface {
    bitmap: IWICBitmap,
    target: ID2D1RenderTarget,
    width: u32,
    height: u32,
    dpi: u32,
}
pub struct Renderer {
    d2d: ID2D1Factory,
    write: IDWriteFactory,
    wic: IWICImagingFactory,
    body: ID2D1PathGeometry,
    clapper: ID2D1PathGeometry,
    stroke: ID2D1StrokeStyle,
    formats: HashMap<(bool, u32, bool, bool), IDWriteTextFormat>,
    surface: Option<Surface>,
}
fn color(rgb: u32) -> D2D1_COLOR_F {
    D2D1_COLOR_F {
        r: ((rgb >> 16) & 255) as f32 / 255.,
        g: ((rgb >> 8) & 255) as f32 / 255.,
        b: (rgb & 255) as f32 / 255.,
        a: 1.,
    }
}
fn rect(left: f32, top: f32, right: f32, bottom: f32) -> D2D_RECT_F {
    D2D_RECT_F {
        left,
        top,
        right,
        bottom,
    }
}
fn point(x: f32, y: f32) -> Vector2 {
    Vector2 { X: x, Y: y }
}

impl Renderer {
    pub unsafe fn new() -> Result<Self> {
        let d2d: ID2D1Factory = D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED, None)?;
        let write: IDWriteFactory = DWriteCreateFactory(DWRITE_FACTORY_TYPE_SHARED)?;
        let wic: IWICImagingFactory =
            CoCreateInstance(&CLSID_WICImagingFactory, None, CLSCTX_INPROC_SERVER)?;
        let bell: Bell = serde_json::from_str(include_str!("../../src/assets/reminderBell.json"))
            .expect("bundled bell geometry");
        let body = Self::geometry(&d2d, &bell.body)?;
        let clapper = Self::geometry(&d2d, &bell.clapper)?;
        let stroke = d2d.CreateStrokeStyle(
            &D2D1_STROKE_STYLE_PROPERTIES {
                startCap: D2D1_CAP_STYLE_ROUND,
                endCap: D2D1_CAP_STYLE_ROUND,
                dashCap: D2D1_CAP_STYLE_ROUND,
                lineJoin: D2D1_LINE_JOIN_ROUND,
                miterLimit: 10.,
                dashStyle: D2D1_DASH_STYLE_SOLID,
                dashOffset: 0.,
            },
            None,
        )?;
        Ok(Self {
            d2d,
            write,
            wic,
            body,
            clapper,
            stroke,
            formats: HashMap::new(),
            surface: None,
        })
    }
    unsafe fn geometry(factory: &ID2D1Factory, path: &CurvePath) -> Result<ID2D1PathGeometry> {
        let geometry = factory.CreatePathGeometry()?;
        let sink = geometry.Open()?;
        sink.BeginFigure(
            point(path.start[0], path.start[1]),
            if path.closed {
                D2D1_FIGURE_BEGIN_FILLED
            } else {
                D2D1_FIGURE_BEGIN_HOLLOW
            },
        );
        for c in &path.curves {
            sink.AddBezier(&D2D1_BEZIER_SEGMENT {
                point1: point(c[0], c[1]),
                point2: point(c[2], c[3]),
                point3: point(c[4], c[5]),
            });
        }
        sink.EndFigure(if path.closed {
            D2D1_FIGURE_END_CLOSED
        } else {
            D2D1_FIGURE_END_OPEN
        });
        sink.Close()?;
        Ok(geometry)
    }
    unsafe fn surface(&mut self, width: u32, height: u32, dpi: u32) -> Result<()> {
        if self
            .surface
            .as_ref()
            .is_some_and(|s| s.width == width && s.height == height && s.dpi == dpi)
        {
            return Ok(());
        }
        let bitmap = self.wic.CreateBitmap(
            width,
            height,
            &GUID_WICPixelFormat32bppPBGRA,
            WICBitmapCacheOnLoad,
        )?;
        let target = self.d2d.CreateWicBitmapRenderTarget(
            &bitmap,
            &D2D1_RENDER_TARGET_PROPERTIES {
                r#type: D2D1_RENDER_TARGET_TYPE_SOFTWARE,
                pixelFormat: D2D1_PIXEL_FORMAT {
                    format: DXGI_FORMAT_B8G8R8A8_UNORM,
                    alphaMode: D2D1_ALPHA_MODE_PREMULTIPLIED,
                },
                dpiX: dpi as f32,
                dpiY: dpi as f32,
                usage: D2D1_RENDER_TARGET_USAGE_NONE,
                minLevel: D2D1_FEATURE_LEVEL_DEFAULT,
            },
        )?;
        target.SetAntialiasMode(D2D1_ANTIALIAS_MODE_PER_PRIMITIVE);
        target.SetTextAntialiasMode(D2D1_TEXT_ANTIALIAS_MODE_GRAYSCALE);
        self.surface = Some(Surface {
            bitmap,
            target,
            width,
            height,
            dpi,
        });
        Ok(())
    }
    unsafe fn format(
        &mut self,
        size: f32,
        bold: bool,
        chinese: bool,
        center: bool,
    ) -> Result<IDWriteTextFormat> {
        let key = (chinese, size.to_bits(), bold, center);
        if !self.formats.contains_key(&key) {
            let format = self.write.CreateTextFormat(
                if chinese {
                    w!("Microsoft YaHei UI")
                } else {
                    w!("Segoe UI")
                },
                None,
                if bold {
                    DWRITE_FONT_WEIGHT_SEMI_BOLD
                } else {
                    DWRITE_FONT_WEIGHT_NORMAL
                },
                DWRITE_FONT_STYLE_NORMAL,
                DWRITE_FONT_STRETCH_NORMAL,
                size,
                w!("zh-CN"),
            )?;
            format.SetWordWrapping(DWRITE_WORD_WRAPPING_NO_WRAP)?;
            format.SetParagraphAlignment(DWRITE_PARAGRAPH_ALIGNMENT_CENTER)?;
            format.SetTextAlignment(if center {
                DWRITE_TEXT_ALIGNMENT_CENTER
            } else {
                DWRITE_TEXT_ALIGNMENT_LEADING
            })?;
            self.formats.insert(key, format);
        }
        Ok(self.formats[&key].clone())
    }
    unsafe fn ink(
        &mut self,
        value: &str,
        width: f32,
        size: f32,
        bold: bool,
        chinese: bool,
        center: bool,
    ) -> Result<(f32, f32)> {
        let format = self.format(size, bold, chinese, center)?;
        let layout = self.write.CreateTextLayout(
            &value.encode_utf16().collect::<Vec<_>>(),
            &format,
            width,
            100.,
        )?;
        let ink = layout.GetOverhangMetrics()?;
        Ok((-ink.left, width + ink.right))
    }
    unsafe fn compact_positions(
        &mut self,
        frame: &Frame<'_>,
        height: f32,
    ) -> Result<CompactPositions> {
        let bank_size = 13_f32.min((height - 4.) / 2.);
        let name = self.ink(frame.bank, 28., bank_size, false, true, true)?;
        let side = self.ink(
            if frame.sell { "卖出" } else { "买入" },
            28.,
            bank_size,
            false,
            true,
            true,
        )?;
        let bank_right = 4. + name.1.max(side.1);
        let price = self.ink(
            frame.price,
            512.,
            22_f32.min(height * 0.55),
            true,
            false,
            false,
        )?;
        let change = self.ink(
            frame.change,
            512.,
            11_f32.min(height * 0.3),
            true,
            false,
            false,
        )?;
        let middle_left = bank_right + crate::taskbar_layout::CONTENT_GAP;
        let prefix = if frame.direction.is_some() { 14. } else { 0. };
        let middle_right = middle_left + (price.1 - price.0).max(prefix + change.1 - change.0);
        let bounds = self.body.GetWidenedBounds(1.75, &self.stroke, None, 0.01)?;
        let bell_left = bounds.left * 20. / 24.;
        let show = frame.monitoring || frame.unread > 0;
        let bell_origin = if show {
            Some(middle_right + crate::taskbar_layout::CONTENT_GAP - bell_left)
        } else {
            None
        };
        let bell_right = if frame.unread > 99 {
            32.
        } else if frame.unread > 9 {
            28.
        } else {
            24.
        };
        let width =
            (bell_origin.map(|x| x + bell_right).unwrap_or(middle_right) + 4.).ceil() as i32;
        Ok(CompactPositions {
            bank_right,
            middle_left,
            middle_right,
            price_origin: middle_left - price.0,
            change_origin: middle_left + prefix - change.0,
            bell_origin,
            bell_left,
            width,
        })
    }
    pub unsafe fn compact_width(&mut self, frame: &Frame<'_>, height: f32) -> Result<i32> {
        let columns = self.compact_positions(frame, height)?;
        debug_assert!(
            (columns.middle_left - columns.bank_right - crate::taskbar_layout::CONTENT_GAP).abs()
                < 0.01
        );
        if let Some(origin) = columns.bell_origin {
            debug_assert!(
                (origin + columns.bell_left
                    - columns.middle_right
                    - crate::taskbar_layout::CONTENT_GAP)
                    .abs()
                    < 0.01
            );
        }
        Ok(columns.width)
    }
    unsafe fn text(
        &mut self,
        target: &ID2D1RenderTarget,
        value: &str,
        bounds: D2D_RECT_F,
        size: f32,
        bold: bool,
        chinese: bool,
        center: bool,
        rgb: u32,
    ) -> Result<()> {
        let format = self.format(size, bold, chinese, center)?;
        let brush = target.CreateSolidColorBrush(&color(rgb), None)?;
        target.DrawText(
            &value.encode_utf16().collect::<Vec<_>>(),
            &format,
            &bounds,
            &brush,
            D2D1_DRAW_TEXT_OPTIONS_CLIP,
            DWRITE_MEASURING_MODE_NATURAL,
        );
        Ok(())
    }
    unsafe fn arrow(
        &self,
        target: &ID2D1RenderTarget,
        x: f32,
        y: f32,
        direction: i32,
        rgb: u32,
    ) -> Result<()> {
        let brush = target.CreateSolidColorBrush(&color(rgb), None)?;
        let points = if direction > 0 {
            [(2., 10.), (10., 2.), (2., 2.), (10., 2.), (10., 10.)]
        } else if direction < 0 {
            [(10., 2.), (2., 10.), (2., 2.), (2., 10.), (10., 10.)]
        } else {
            [(2., 6.), (10., 6.), (7., 3.), (10., 6.), (7., 9.)]
        };
        for (a, b) in [(0, 1), (2, 3), (3, 4)] {
            target.DrawLine(
                point(x + points[a].0, y + points[a].1),
                point(x + points[b].0, y + points[b].1),
                &brush,
                1.4,
                &self.stroke,
            );
        }
        Ok(())
    }
    unsafe fn bell(
        &mut self,
        target: &ID2D1RenderTarget,
        left: f32,
        top: f32,
        unread: u64,
        light: bool,
        gold: u32,
        muted: u32,
    ) -> Result<()> {
        let brush =
            target.CreateSolidColorBrush(&color(if unread > 0 { gold } else { muted }), None)?;
        let badge_width = if unread > 99 {
            20.
        } else if unread > 9 {
            16.
        } else {
            12.
        };
        let mask = if unread > 0 {
            let outer = self.d2d.CreateRectangleGeometry(&rect(
                left - 2.,
                top - 2.,
                left + 36.,
                top + 34.,
            ))?;
            let hole = self
                .d2d
                .CreateRoundedRectangleGeometry(&D2D1_ROUNDED_RECT {
                    rect: rect(
                        left + 10.5,
                        top - 1.5,
                        left + 13.5 + badge_width,
                        top + 13.5,
                    ),
                    radiusX: 7.5,
                    radiusY: 7.5,
                })?;
            let difference = self.d2d.CreatePathGeometry()?;
            let sink = difference.Open()?;
            outer.CombineWithGeometry(&hole, D2D1_COMBINE_MODE_EXCLUDE, None, 0.05, &sink)?;
            sink.Close()?;
            Some(difference.cast::<ID2D1Geometry>()?)
        } else {
            None
        };
        let mut layer = D2D1_LAYER_PARAMETERS {
            contentBounds: rect(left - 2., top - 2., left + 36., top + 34.),
            geometricMask: std::mem::ManuallyDrop::new(mask),
            maskAntialiasMode: D2D1_ANTIALIAS_MODE_PER_PRIMITIVE,
            maskTransform: Matrix3x2::identity(),
            opacity: 1.,
            opacityBrush: std::mem::ManuallyDrop::new(None),
            layerOptions: D2D1_LAYER_OPTIONS_NONE,
        };
        if unread > 0 {
            target.PushLayer(&layer, None);
        }
        target.SetTransform(&Matrix3x2 {
            M11: 20. / 24.,
            M22: 20. / 24.,
            M31: left,
            M32: top + 6.,
            ..Matrix3x2::identity()
        });
        if unread > 0 {
            target.FillGeometry(&self.body, &brush, None)
        }
        target.DrawGeometry(&self.body, &brush, 1.75, &self.stroke);
        target.DrawGeometry(&self.clapper, &brush, 1.75, &self.stroke);
        target.SetTransform(&Matrix3x2::identity());
        if unread > 0 {
            target.PopLayer();
        }
        std::mem::ManuallyDrop::drop(&mut layer.geometricMask);
        if unread > 0 {
            let label = if unread > 99 {
                "99+".to_string()
            } else {
                unread.to_string()
            };
            let width = if unread > 99 {
                20.
            } else if unread > 9 {
                16.
            } else {
                12.
            };
            let bounds = rect(left + 12., top, left + 12. + width, top + 12.);
            let badge = target
                .CreateSolidColorBrush(&color(if light { 0xb48a43 } else { 0xdec18b }), None)?;
            target.FillRoundedRectangle(
                &D2D1_ROUNDED_RECT {
                    rect: bounds,
                    radiusX: 6.,
                    radiusY: 6.,
                },
                &badge,
            );
            self.text(
                target,
                &label,
                bounds,
                9.,
                true,
                false,
                true,
                if light { 0xffffff } else { 0x231c11 },
            )?;
        }
        Ok(())
    }
    pub unsafe fn render(
        &mut self,
        frame: &Frame<'_>,
        width: u32,
        height: u32,
        dpi: u32,
    ) -> Result<Bitmap> {
        self.surface(width, height, dpi)?;
        let target = self.surface.as_ref().unwrap().target.clone();
        let w = width as f32 * 96. / dpi as f32;
        let h = height as f32 * 96. / dpi as f32;
        let fg = if frame.light { 0x222d3c } else { 0xeff1f5 };
        let muted = if frame.light { 0x718099 } else { 0x99a3b4 };
        let gold = if frame.light { 0xa27328 } else { 0xdec18b };
        let change = if !frame.fresh {
            gold
        } else if matches!(frame.direction, None | Some(0)) {
            muted
        } else if (frame.direction.unwrap_or(0) > 0) == frame.red_up {
            if frame.light {
                0xc74453
            } else {
                0xf18e99
            }
        } else if frame.light {
            0x25876c
        } else {
            0x65bca4
        };
        let columns = if frame.compact {
            Some(self.compact_positions(frame, h)?)
        } else {
            None
        };
        let show_bell = frame.monitoring || frame.unread > 0;
        let alarm = if show_bell {
            crate::taskbar_layout::alarm_width(frame.unread) as f32
        } else {
            0.
        };
        target.BeginDraw();
        target.Clear(Some(&D2D1_COLOR_F {
            r: 0.,
            g: 0.,
            b: 0.,
            a: 0.,
        }));
        let result = (|| {
            if frame.compact {
                let middle = h / 2.;
                let size = 13_f32.min((h - 4.) / 2.);
                self.text(
                    &target,
                    frame.bank,
                    rect(4., middle - 17., 32., middle),
                    size,
                    false,
                    true,
                    true,
                    gold,
                )?;
                self.text(
                    &target,
                    if frame.sell { "卖出" } else { "买入" },
                    rect(4., middle, 32., middle + 17.),
                    size,
                    false,
                    true,
                    true,
                    muted,
                )?;
                let columns = columns.as_ref().unwrap();
                let right = columns.middle_right + 2.;
                let split = (h * 0.34).clamp(10., 18.);
                if let Some(direction) = frame.direction {
                    self.arrow(
                        &target,
                        columns.middle_left - 1.3,
                        (split - 12.) / 2.,
                        direction,
                        change,
                    )?;
                }
                self.text(
                    &target,
                    frame.change,
                    rect(columns.change_origin, 0., right, split + 1.),
                    11_f32.min(h * 0.3),
                    true,
                    false,
                    false,
                    change,
                )?;
                self.text(
                    &target,
                    frame.price,
                    rect(columns.price_origin, split, right, h),
                    22_f32.min(h * 0.55),
                    true,
                    false,
                    false,
                    if frame.fresh { fg } else { gold },
                )?;
            } else {
                self.text(
                    &target,
                    &format!(
                        "{} {}",
                        frame.bank,
                        if frame.sell { "卖出" } else { "买入" }
                    ),
                    rect(3., 0., 57., h),
                    12.,
                    false,
                    true,
                    false,
                    gold,
                )?;
                let price_end = 59. + crate::taskbar_layout::price_width(frame.price.len()) as f32;
                self.text(
                    &target,
                    frame.price,
                    rect(59., 0., price_end, h),
                    20.,
                    true,
                    false,
                    false,
                    if frame.fresh { fg } else { gold },
                )?;
                if let Some(direction) = frame.direction {
                    self.arrow(&target, price_end + 5., (h - 12.) / 2., direction, change)?;
                }
                self.text(
                    &target,
                    frame.change,
                    rect(
                        price_end + if frame.direction.is_some() { 19. } else { 5. },
                        0.,
                        w - 4. - if show_bell { alarm + 5. } else { 0. },
                        h,
                    ),
                    11.,
                    true,
                    false,
                    false,
                    change,
                )?;
            }
            if show_bell {
                self.bell(
                    &target,
                    columns
                        .as_ref()
                        .and_then(|c| c.bell_origin)
                        .unwrap_or(w - 4. - alarm),
                    (h - 30.) / 2.,
                    frame.unread,
                    frame.light,
                    gold,
                    muted,
                )?;
            }
            Ok(())
        })();
        let ended = target.EndDraw(None, None);
        if let Err(error) = result.and(ended) {
            self.surface = None;
            return Err(error);
        }
        let lock = self
            .surface
            .as_ref()
            .unwrap()
            .bitmap
            .Lock(std::ptr::null(), WICBitmapLockRead.0 as u32)?;
        let stride = lock.GetStride()? as usize;
        let mut len = 0;
        let mut raw = std::ptr::null_mut();
        lock.GetDataPointer(&mut len, &mut raw)?;
        let source = std::slice::from_raw_parts(raw, len as usize);
        let mut pixels = vec![0u8; (width * height * 4) as usize];
        for y in 0..height as usize {
            pixels[y * width as usize * 4..(y + 1) * width as usize * 4]
                .copy_from_slice(&source[y * stride..y * stride + width as usize * 4]);
        }
        // Alpha 1 keeps the gaps clickable without a visible hover/focus rectangle.
        for pixel in pixels.chunks_exact_mut(4) {
            if pixel[3] == 0 {
                pixel[3] = 1;
            }
        }
        Ok(Bitmap {
            pixels,
            width,
            height,
        })
    }
}
