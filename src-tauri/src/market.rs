use chrono::{NaiveDateTime, TimeZone, Utc, FixedOffset};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

pub const BANKS: [(&str, &str, &str); 6] = [
    ("cgb", "广发银行", "2024345112"), ("czb", "浙商银行", "1961543816"),
    ("cib", "兴业银行", "2039007297"), ("cmbc", "民生银行", "21001001000001"),
    ("cncb", "中信银行", "2045976593"), ("icbc", "工商银行", "2005453243"),
];
pub fn now() -> i64 { Utc::now().timestamp_millis() }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Quote {
    pub bank_id: String, pub buy: f64, pub sell: f64, pub previous: f64,
    pub sell_previous: f64, pub timestamp: i64, pub received_at: i64,
}
impl Quote {
    pub fn fresh(&self, time: i64) -> bool { let age = time - self.timestamp; (-30_000..=120_000).contains(&age) }
}
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Point { pub time: String, pub price: f64 }
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Bar { pub date: String, pub open: f64, pub close: f64, pub high: f64, pub low: f64, pub change: f64, pub weekend: bool }
#[derive(Clone)]
pub struct Client { pub(crate) http: reqwest::Client }
impl Client {
    pub fn new() -> Result<Self, String> {
        Ok(Self { http: reqwest::Client::builder().user_agent("Mozilla/5.0 Aurum/1.0").redirect(reqwest::redirect::Policy::none())
            .timeout(std::time::Duration::from_secs(15)).build().map_err(|e| e.to_string())? })
    }
    pub async fn call(&self, method: &str, payload: Value) -> Result<Value, String> {
        let response = self.http.post(format!("https://api.jdjygold.com/gw2/generic/hj/h5/m/{method}?_={}", now()))
            .header("Referer", "https://m.jdjygold.com/").header("Cache-Control", "no-cache")
            .form(&[("reqData", payload.to_string())]).send().await.map_err(|e| {
                if e.is_timeout() || e.is_connect() { "直连网络不可达".to_string() } else { e.to_string() }
            })?
            .error_for_status().map_err(|e| e.to_string())?.json::<Value>().await.map_err(|e| e.to_string())?;
        envelope(response)
    }
    pub async fn quote(&self, id: &str, sku: &str) -> Result<Quote, String> {
        let d = self.call("cfGetLatestPriceInfo", json!({"productSku":sku})).await?;
        if d["productSku"].as_str()!=Some(sku) { return Err("报价商品编号不匹配".into()); }
        let q = Quote { bank_id: id.into(), buy: positive(&d["buyPrice"])? , sell: positive(&d["sellPrice"])? ,
            previous: positive(&d["yesterdayPrice"])? , sell_previous: positive(&d["sellYesterdayPrice"])? ,
            timestamp: d["time"].as_str().and_then(|s| s.parse().ok()).or_else(||d["time"].as_i64()).ok_or("报价缺少时间戳")?, received_at: now() };
        if q.timestamp < 1_500_000_000_000 || q.timestamp > now()+30_000 { return Err("报价时间戳异常".into()) }
        Ok(q)
    }
    pub async fn intraday(&self, sku: &str, side: &str) -> Result<Vec<Point>, String> {
        let d = self.call("cfGetPriceTrendChart", json!({"productSku":sku,"appChannel":"11","beginTime":"","priceType":side})).await?;
        let rows = d["dataList"].as_array().ok_or("缺少分时数据")?;
        let mut points = std::collections::BTreeMap::new();
        for row in rows {
            let time = row["goldPriceTime"].as_str().ok_or("分时时间异常")?;
            parse_time(time).ok_or("分时时间格式异常")?;
            points.insert(time.to_string(), positive(&row["goldPrice"])?);
        }
        Ok(points.into_iter().map(|(time, price)|Point { time, price }).collect())
    }
    pub async fn bars(&self, sku: &str) -> Result<Vec<Bar>, String> {
        // Inclusive pagination. The source ignores barCount on some products.
        let mut all = std::collections::BTreeMap::new();
        let mut from = Utc::now().with_timezone(&FixedOffset::east_opt(28800).unwrap()).format("%Y-%m-%dT%H:%M:%S").to_string();
        for _ in 0..4 {
            let d = self.call("getKlineAndIndicators", json!({"productSku":sku,"barCount":260,"from":from,"kType":"day","indicators":[],"withHistory":true,"source":"gold-chart"})).await?;
            let dots = d["dots"].as_array().ok_or("缺少日 K 数据")?;
            if dots.is_empty() { break }
            let mut earliest = String::new();
            let before = all.len();
            for dot in dots {
                let time = dot["tradeDateTime"].as_str().ok_or("日K日期异常")?;
                let dt = NaiveDateTime::parse_from_str(time,"%Y-%m-%dT%H:%M:%S").map_err(|_|"日K日期格式异常")?;
                if earliest.is_empty() || time < earliest.as_str() { earliest = time.into() }
                let open = positive(&dot["openPrice"])?; let close = positive(&dot["closePrice"])?;
                let high = positive(&dot["highPrice"])?; let low = positive(&dot["lowPrice"])?;
                if low > open.min(close) || high < open.max(close) || low > high { return Err("日K价格范围异常".into()) }
                let pre = positive(&dot["preClose"])?;
                let date = dt.format("%Y-%m-%d").to_string();
                all.insert(date.clone(), Bar { date, open, close, high, low, change:(close/pre-1.)*100., weekend:false });
            }
            if all.len() == before || all.len() >= 370 { break }
            from = earliest;
        }
        Ok(all.into_values().collect())
    }
    pub async fn five_day(&self,id:&str)->Result<Vec<Point>,String>{
        let code=match id{"cgb"=>"CGB-JCJ0","czb"=>"CZB-JCJ","cib"=>"CIB-JCJ0","cmbc"=>"CMBC-JCJ","cncb"=>"CNCB-JCJ","icbc"=>"ICBC-JCJ",_=>return Err("未知银行".into())};
        let v=self.http.post("https://api.jdjygold.com/gw2/generic/quotegate/h5/m/getTimeSharingInfo5Day")
            .header("Referer","https://m.jdjygold.com/").form(&[("reqData",json!({"appChannel":"1","uCode":code}).to_string())])
            .send().await.map_err(|e|e.to_string())?.error_for_status().map_err(|e|e.to_string())?.json::<Value>().await.map_err(|e|e.to_string())?;
        if v["resultData"]["code"]!=1{return Err("五日分时来源暂不可用".into())}
        let days=v["resultData"]["data"]["data"].as_array().ok_or("缺少五日分时")?;
        let mut all=std::collections::BTreeMap::new();
        for day in days{
            let date=day["date"].as_str().ok_or("五日日期异常")?;
            let date=chrono::NaiveDate::parse_from_str(date,"%Y%m%d").map_err(|_|"五日日期异常")?.format("%Y-%m-%d").to_string();
            for row in day["data"].as_array().ok_or("五日数据异常")?{
                let hm=row[0].as_str().ok_or("五日时间异常")?;
                if hm.len()!=4||!hm.is_ascii(){return Err("五日时间异常".into())}
                let time=format!("{date} {}:{}:00",&hm[..2],&hm[2..]);parse_time(&time).ok_or("五日时间异常")?;
                all.insert(time,positive(&row[1])?);
            }
        }Ok(all.into_iter().map(|(time,price)|Point{time,price}).collect())
    }
}
pub fn envelope(v: Value) -> Result<Value, String> {
    if v["resultCode"] != 0 || v["success"] != true { return Err(format!("京东接口错误: {}",v["resultMsg"])) }
    let d = &v["resultData"];
    if d["code"] != "00000000" { return Err(format!("京东行情错误: {} {}",d["code"],d["message"])) }
    Ok(d["data"].clone())
}
pub fn positive(v: &Value) -> Result<f64, String> {
    let n = v.as_f64().or_else(||v.as_str().and_then(|s|s.parse().ok())).ok_or("价格格式异常")?;
    if !n.is_finite() || n<=0. || n>1_000_000. { return Err("价格超出有效范围".into()) } Ok(n)
}
pub fn parse_time(s: &str) -> Option<i64> {
    let d = NaiveDateTime::parse_from_str(s,"%Y-%m-%d %H:%M:%S").ok()?;
    FixedOffset::east_opt(28800)?.from_local_datetime(&d).single().map(|t|t.timestamp_millis())
}

#[cfg(test)] mod tests {
    use super::*;
    #[test] fn reject_failed_envelope_and_invalid_prices() {
        assert!(envelope(json!({"resultCode":0,"success":true,"resultData":{"code":"500","data":{"buyPrice":100}}})).is_err());
        for v in [json!(null),json!(0),json!(-1),json!("NaN"),json!("inf")] { assert!(positive(&v).is_err()); }
    }
    #[test] fn shanghai_time() { assert_eq!(parse_time("2026-12-01 09:00:00"),Some(1796086800000)); }
}
