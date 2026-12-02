mod market;
#[tokio::main(flavor="current_thread")]
async fn main(){
    let client=market::Client::new().unwrap();let mut failed=false;
    for(id,name,sku) in market::BANKS {
        let q=client.quote(id,sku).await;let buy=client.intraday(sku,"buy").await;let sell=client.intraday(sku,"sell").await;let bars=client.bars(sku).await;
        let ok=q.is_ok()&&buy.as_ref().is_ok_and(|r|!r.is_empty())&&sell.as_ref().is_ok_and(|r|!r.is_empty())&&bars.as_ref().is_ok_and(|r|!r.is_empty());failed|=!ok;
        println!("{}",serde_json::json!({"bank":id,"name":name,"ok":ok,"quote":q,"buyPoints":buy.map(|r|r.len()),"sellPoints":sell.map(|r|r.len()),"bars":bars.map(|r|(r.len(),r.first().map(|b|b.date.clone()),r.last().map(|b|b.date.clone())))}));
    }
    if failed {std::process::exit(1)}
}
