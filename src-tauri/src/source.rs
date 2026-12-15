use crate::market::{self, Bar, Client, Point, Quote};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::time::{Duration, Instant};

#[derive(Clone, Default, Debug, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum Mode {
    #[default]
    Direct,
    Service,
    Auto,
}

#[derive(Clone, Default, Debug, Serialize, Deserialize, PartialEq)]
pub struct Source {
    pub mode: Mode,
    pub url: String,
}
impl Source {
    pub fn parse(v: &Value) -> Result<Self, String> {
        let mut s: Self = serde_json::from_value(v.clone()).map_err(|_| "获取方式无效")?;
        if s.mode == Mode::Direct {
            return Ok(Self::default());
        }
        let url = reqwest::Url::parse(s.url.trim()).map_err(|_| "请输入 HTTPS 服务根地址")?;
        if url.scheme() != "https"
            || !url.has_host()
            || !url.username().is_empty()
            || url.password().is_some()
            || url.path() != "/"
            || url.query().is_some()
            || url.fragment().is_some()
            || s.url.contains('@')
        {
            return Err("仅支持 HTTPS 根地址，请去掉账号、路径和参数".into());
        }
        s.url = url.origin().ascii_serialization();
        Ok(s)
    }
}

#[derive(Clone, Debug)]
pub struct Route {
    pub source: Source,
    pub remote: bool,
    pub epoch: u64,
}
impl Route {
    pub fn new(source: Source, epoch: u64) -> Self {
        Self {
            remote: source.mode == Mode::Service,
            source,
            epoch,
        }
    }
    pub fn endpoint(&self) -> &str {
        if self.remote {
            &self.source.url
        } else {
            ""
        }
    }
}

#[derive(Default)]
pub struct Streak(u8);
impl Streak {
    pub fn reaches(&mut self, matches: bool, count: u8) -> bool {
        self.0 = if matches { self.0.saturating_add(1) } else { 0 };
        self.0 >= count
    }
}
async fn get(http: &Client, base: &str, path: &str) -> Result<Value, String> {
    let mut response = http
        .http
        .get(format!("{base}{path}"))
        .send()
        .await
        .map_err(|_| "无法连接行情服务，请检查地址和网络")?;
    if !response.status().is_success() {
        return Err(format!("行情服务返回 HTTP {}", response.status().as_u16()));
    }
    let mut bytes = Vec::new();
    while let Some(chunk) = response.chunk().await.map_err(|_| "读取行情失败")? {
        if bytes.len() + chunk.len() > 2_000_000 {
            return Err("行情响应过大".into());
        }
        bytes.extend_from_slice(&chunk);
    }
    serde_json::from_slice(&bytes).map_err(|_| "服务未返回有效 JSON".into())
}
fn decode_quote(id: &str, v: &Value, at: i64) -> Option<Quote> {
    let n = |key: &str| v[key].as_f64().filter(|p| *p > 0. && *p <= 1_000_000.);
    let timestamp = v["timestamp"].as_i64()?;
    if v["bankId"] != id || !(1_500_000_000_000..=at + 30_000).contains(&timestamp) {
        return None;
    }
    Some(Quote {
        bank_id: id.into(),
        buy: n("buy")?,
        sell: n("sell")?,
        previous: n("previous")?,
        sell_previous: n("sellPrevious")?,
        timestamp,
        received_at: at,
    })
}
pub async fn batch(http: &Client, base: &str) -> Result<Vec<Quote>, String> {
    let json = get(http, base, "/api/quotes").await?;
    let at = market::now();
    let rows: Vec<_> = market::BANKS
        .iter()
        .filter_map(|(id, _, _)| decode_quote(id, &json["quotes"][id], at))
        .collect();
    if rows.is_empty() {
        return Err("服务没有有效报价".into());
    }
    Ok(rows)
}

#[tauri::command]
pub async fn test_source(source: Value) -> Result<String, String> {
    let src = Source::parse(&source)?;
    let http = Client::new()?;
    let start = Instant::now();
    let label = if src.mode == Mode::Direct {
        let (id, _, sku) = market::BANKS[0];
        http.quote(id, sku)
            .await
            .map_err(|_| "直连未取得有效报价")?;
        "本机直连可用".to_string()
    } else {
        if get(&http, &src.url, "/health").await?["ok"] != true {
            return Err("健康检查未通过".into());
        }
        format!("服务可用 · {} 家银行", batch(&http, &src.url).await?.len())
    };
    Ok(format!("{label} · {} ms", start.elapsed().as_millis()))
}

impl Route {
    pub async fn points(
        &self,
        http: &Client,
        id: &str,
        sku: &str,
        side: &str,
    ) -> Result<Vec<Point>, String> {
        if !self.remote {
            return if side == "five" {
                http.five_day(id).await
            } else {
                http.intraday(sku, side).await
            };
        }
        let path = if side == "five" {
            format!("/api/five?bank={id}")
        } else {
            format!("/api/trend?bank={id}&side={side}")
        };
        let mut data = get(http, self.endpoint(), &path).await?;
        let rows: Vec<Point> =
            serde_json::from_value(data["points"].take()).map_err(|_| "分时响应无效")?;
        if rows
            .iter()
            .any(|p| market::parse_time(&p.time).is_none() || p.price <= 0. || p.price > 1_000_000.)
            || rows.windows(2).any(|p| p[0].time >= p[1].time)
        {
            return Err("分时时间或价格异常".into());
        }
        Ok(rows)
    }
    pub async fn bars(&self, http: &Client, id: &str, sku: &str) -> Result<Vec<Bar>, String> {
        if !self.remote {
            return http.bars(sku).await;
        }
        let mut data = get(http, self.endpoint(), &format!("/api/history?bank={id}")).await?;
        let rows: Vec<Bar> =
            serde_json::from_value(data["bars"].take()).map_err(|_| "历史响应无效")?;
        if rows.is_empty()
            || rows.iter().any(|b| {
                chrono::NaiveDate::parse_from_str(&b.date, "%Y-%m-%d").is_err()
                    || b.low <= 0.
                    || b.high > 1_000_000.
                    || b.low > b.open.min(b.close)
                    || b.high < b.open.max(b.close)
            })
            || rows.windows(2).any(|p| p[0].date >= p[1].date)
        {
            return Err("历史价格或日期异常".into());
        }
        Ok(rows)
    }
    pub async fn probe(&self, http: &Client, id: &str, sku: &str) -> bool {
        matches!(
            tokio::time::timeout(Duration::from_secs(5), http.quote(id, sku)).await,
            Ok(Ok(_))
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    #[test]
    fn validate_origins() {
        for url in [
            "http://a.com",
            "https://a.com/api",
            "https://a@host",
            "https://host?q",
            "https://host#x",
        ] {
            assert!(Source::parse(&json!({"mode":"auto","url":url})).is_err());
        }
        assert_eq!(
            Source::parse(&json!({"mode":"service","url":"https://EXAMPLE.org/"}))
                .unwrap()
                .url,
            "https://example.org"
        );
    }
    #[test]
    fn validate_sample() {
        let at = 1800000000000;
        let mut v = json!({"bankId":"cgb","buy":789,"sell":785,"previous":788,"sellPrevious":784,"timestamp":at});
        assert!(decode_quote("cgb", &v, at).is_some());
        assert!(decode_quote("cib", &v, at).is_none());
        assert!(decode_quote("cgb", &v, at - 30001).is_none());
        v["sell"] = json!(0);
        assert!(decode_quote("cgb", &v, at).is_none());
    }
    #[test]
    fn switch_after_consecutive_samples() {
        let mut s = Streak::default();
        for x in [true, true, false, true, true] {
            assert!(!s.reaches(x, 3))
        }
        assert!(s.reaches(true, 3));
    }
}
